#!/usr/bin/env python3
"""Year-in-review numbers from Claude Code's prompt history.

Reads ~/.claude/history.jsonl (one JSON object per user prompt, across all
projects) and prints JSON: totals, rhythm, threads, projects, themes, a secret
scan, and dated leads for the narrative.

Credential values never leave this script. Findings report where a credential
is (date, project, field, kind, length) and never the value or a fragment of
it. Prompt text is emitted only with --samples, from `display` only (never
pasted content), with credentials, long strings, URL queries, numbers and
email addresses replaced. Names and other PII can't be caught by pattern, so
samples stay opt-in.

Stdlib only. Tolerates missing keys and malformed lines, and counts both.

    python3 wrapped_stats.py --year 2026 [--history PATH] [--samples] [--theme NAME=REGEX ...]
"""

import argparse
import collections
import datetime as dt
import json
import math
import os
import re
import sys

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Keyword hits on lowercased prompt text. Rough by design; the page says so.
DEFAULT_THEMES = {
    "deploy": r"\bdeploy",
    "staging": r"\bstaging\b",
    "prod": r"\bprod(uction)?\b",
    "tests & specs": r"\b(tests?|specs?)\b",
    "commit": r"\bcommit",
    "pr & review": r"\b(pr|pull request|review)\b",
    "bug & fix": r"\b(bug|fix(ed|es)?)\b",
    "mcp": r"\bmcp\b",
    "memory": r"\b(memory|remember)\b",
    "email": r"\be-?mail\b",
    "slides & decks": r"\b(slides?|deck)\b",
    "docs": r"\b(docs?|documentation|readme)\b",
    "\"i'm back\"": r"\bi'?m back\b",
}
PRAISE = r"\b(perfect|great|awesome|amazing|nice|love it|beautiful)\b"
WIN = r"\b(worked|works now|merged|in prod|deployed|shipped|live now|awesome|nailed)\b"
PAIN = r"(still getting|still failing|not working|doesn'?t work|broken|crash|\b500\b|outage|error|stuck|wrong)"
FEEDBACK = r"\b(please (stop|don'?t)|use what we have|too much|over-?engineer|i said|not what i asked|just do)\b"

# Token shapes, most specific first. A match is reported, never echoed.
SHAPED = [
    ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"),
    ("aws access key id", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("github token", r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    ("anthropic or openai key", r"\bsk-(ant-)?[A-Za-z0-9_\-]{20,}"),
    ("slack token", r"\bxox[abposr]-[A-Za-z0-9\-]{10,}"),
    ("stripe key", r"\b[rs]k_(live|test)_[A-Za-z0-9]{16,}"),
    ("google api key", r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ("jwt", r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    ("url with password", r"\b[a-z][a-z0-9+.\-]*://[^\s/:@]+:\S{3,}@"),
    ("bearer token", r"(?i)\bbearer\s+[A-Za-z0-9_\-.=/+]{16,}"),
]
SHAPED_RES = [(kind, re.compile(p)) for kind, p in SHAPED]
# A credential-ish name, then its value: `api_key=…`, `password: …`, "with token …".
# Only the value group is reported and redacted, and only if it looks like one.
NAMED_RE = re.compile(
    r"(?i)\b[\w.\-]*(api[_-]?key|apikey|secret|token|passw(?:or)?d|pwd|access[_-]?key|credentials?)[\w.\-]*"
    r"[\"'`]?(?:\s*[:=]\s*|\s+is\s+|\s+)[\"'`]?([^\s\"'`<>,;&)]{8,})")
# Opaque strings with no recognisable prefix.
OPAQUE_RE = re.compile(r"[A-Za-z0-9_\-]{24,}")
EMAIL_RE = re.compile(r"\b[\w.+\-]+@[\w\-]+\.[\w.\-]+\b")
PASTE_RE = re.compile(r"\[Pasted text #\d+[^\]]*\]")


def entropy(s):
    counts = collections.Counter(s)
    return -sum(c / len(s) * math.log2(c / len(s)) for c in counts.values())


def looks_like_value(v):
    """A named credential's value, not a word, identifier, env var name or placeholder."""
    if len(v) < 8 or "://" in v or v[0] in "$/~.{:([" or v.startswith("op:"):
        return False
    if re.fullmatch(r"[a-z_\-]+|[A-Z_\-]+|[a-z]+(?:[A-Z][a-z]+)+", v):  # words, ENV_NAMES, camelCase
        return False
    if re.search(r"(?i)x{3,}|\*{3,}|example|placeholder|redacted|changeme|your", v):
        return False
    return entropy(v) >= 2.8


def looks_opaque(s):
    """Random-looking: case-mixed with digits, or long and high-entropy. Not camelCase."""
    letters = [c for c in s if c.isalpha()]
    upper = sum(c.isupper() for c in letters) / max(len(letters), 1)
    mixed = 0.2 <= upper <= 0.8 and any(c.isdigit() for c in s) and entropy(s) >= 4.0
    return mixed or (len(s) >= 32 and 0.2 <= upper <= 0.8 and entropy(s) >= 4.3)


def in_url_or_path(text, start, end):
    """True when the match sits inside a URL, file path or file name."""
    a = text.rfind(" ", 0, start) + 1
    b = text.find(" ", end)
    chunk = text[a:] if b == -1 else text[a:b]
    return bool(re.search(r"://|[/\\]|%2F|@|\.[A-Za-z]{2,4}\b", chunk))


def find_secrets(text):
    """Yield (kind, start, end) for each credential-shaped span."""
    taken = []

    def free(s, e):
        return not any(s < te and ts < e for ts, te in taken)

    for kind, rx in SHAPED_RES:
        for m in rx.finditer(text):
            if free(m.start(), m.end()):
                taken.append((m.start(), m.end()))
                yield kind, m.start(), m.end()
    for m in NAMED_RE.finditer(text):
        s, e = m.span(2)
        if looks_like_value(m.group(2)) and free(s, e):
            taken.append((s, e))
            yield f"value of a {m.group(1).lower()}", s, e
    for m in OPAQUE_RE.finditer(text):
        s, e = m.span()
        if looks_opaque(m.group()) and free(s, e) and not in_url_or_path(text, s, e):
            taken.append((s, e))
            yield "opaque high-entropy string", s, e


# Samples are redacted far more aggressively than findings are reported: a
# false positive here only costs a word of context, a miss leaks a value.
QUERY_RE = re.compile(r"(://[^\s?#]+)[?#]\S*")
LONG_RUN_RE = re.compile(r"[A-Za-z0-9+/=_\-]{20,}")
PHONE_RE = re.compile(r"\+?\d[\d\s().\-]{7,}\d")


def redact(text):
    # Merge overlapping matches into their union, so no tail of a value survives.
    merged = []
    for kind, s, e in sorted(find_secrets(text), key=lambda t: t[1]):
        if merged and s <= merged[-1][2]:
            merged[-1][2] = max(merged[-1][2], e)
        else:
            merged.append([kind, s, e])
    for kind, s, e in reversed(merged):
        text = text[:s] + f"[REDACTED {kind}]" + text[e:]
    text = QUERY_RE.sub(r"\1?[query]", text)
    text = LONG_RUN_RE.sub(lambda m: m.group() if re.fullmatch(r"[A-Za-z_\-]+", m.group()) and len(m.group()) < 32
                           else "[long string]", text)
    text = PHONE_RE.sub("[number]", text)
    return EMAIL_RE.sub("[email]", text)


def sample(text, limit=220):
    text = redact(" ".join(text.split()))
    return text if len(text) <= limit else text[: limit - 1] + "…"


def paste_texts(entry, cache_dir):
    """Yield (where, text) per pasted text block; text is None when it can't be read.

    Small pastes are inline as `content`. Larger ones carry only a
    `contentHash`, with the text in paste-cache/<hash>.txt, which is pruned.
    """
    pasted = entry.get("pastedContents") or {}
    items = pasted.values() if isinstance(pasted, dict) else pasted if isinstance(pasted, list) else []
    for p in items:
        if isinstance(p, str):
            yield "history", p
        elif isinstance(p, dict) and p.get("type", "text") == "text":  # images are base64: all "entropy"
            if "content" in p:
                yield "history", str(p["content"] or "")
            elif p.get("contentHash"):
                path = os.path.join(cache_dir, f"{p['contentHash']}.txt")
                try:
                    with open(path, encoding="utf-8", errors="replace") as f:
                        yield "paste-cache", f.read()
                except OSError:
                    yield "paste-cache", None


def project_slug(path):
    """Claude Code's per-project directory name under ~/.claude/projects."""
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def longest_streak(days):
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best = max(best, run)
        prev = d
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--history", default=os.path.expanduser("~/.claude/history.jsonl"))
    ap.add_argument("--samples", action="store_true",
                    help="include redacted prompt text in the per-project samples (off: dates only)")
    ap.add_argument("--theme", action="append", default=[], metavar="NAME=REGEX",
                    help="add or override a theme keyword (repeatable)")
    args = ap.parse_args()

    themes = dict(DEFAULT_THEMES)
    for t in args.theme:
        name, _, rx = t.partition("=")
        if not rx:
            ap.error(f"--theme needs NAME=REGEX, got {t!r}")
        themes[name] = rx
    theme_res = {k: re.compile(v) for k, v in themes.items()}
    praise_re, win_re, pain_re, fb_re = (re.compile(p) for p in (PRAISE, WIN, PAIN, FEEDBACK))

    if not os.path.exists(args.history):
        sys.exit(f"No history file at {args.history}")

    skipped = collections.Counter()
    rows = []
    with open(args.history, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                skipped["malformed line"] += 1
                continue
            if not isinstance(e, dict):
                skipped["not an object"] += 1
                continue
            ts = e.get("timestamp")
            try:
                when = dt.datetime.fromtimestamp(ts / 1000)  # local time
            except (TypeError, ValueError, OverflowError, OSError):
                skipped["no usable timestamp"] += 1
                continue
            if when.year != args.year:
                continue
            rows.append((when, e))
    rows.sort(key=lambda r: r[0])
    if not rows:
        sys.exit(f"No prompts dated {args.year} in {args.history}")

    by_month = [0] * 12
    by_hour = [0] * 24
    by_weekday = [0] * 7
    by_day = collections.Counter()
    sessions = collections.defaultdict(list)
    projects = collections.defaultdict(lambda: {"prompts": 0, "sessions": set(), "first": None,
                                                "last": None, "opening": [], "wins": [], "pains": []})
    month_projects = collections.defaultdict(collections.Counter)
    theme_counts = collections.Counter()
    praise = 0
    feedback = []
    findings = []
    pastes = pastes_unreadable = no_session = 0
    cache_dir = os.path.join(os.path.dirname(args.history), "paste-cache")

    for when, e in rows:
        text = str(e.get("display") or "")
        low = text.lower()
        path = str(e.get("project") or "(unknown)")
        name = path.rstrip("/").split("/")[-1] or path
        sid = e.get("sessionId")

        by_month[when.month - 1] += 1
        by_hour[when.hour] += 1
        by_weekday[when.weekday()] += 1
        by_day[when.date()] += 1
        if sid:
            sessions[sid].append((when, name))
        else:  # still counted everywhere else; just not attributable to a thread
            no_session += 1
        month_projects[when.month][name] += 1

        p = projects[path]
        p["prompts"] += 1
        if sid:
            p["sessions"].add(sid)
        p["first"] = p["first"] or when
        p["last"] = when
        clean = PASTE_RE.sub("", text).strip()
        day = when.date().isoformat()

        def lead(kind):
            out = {"date": day, "matched": kind}
            if args.samples:
                out["text"] = sample(clean)
            return out

        if clean and len(p["opening"]) < 2 and args.samples:
            p["opening"].append(sample(clean))
        if win_re.search(low):
            p["wins"] = (p["wins"] + [lead("win")])[-5:]
        if pain_re.search(low) and len(p["pains"]) < 4:
            p["pains"].append(lead("pain"))
        if fb_re.search(low) and len(feedback) < 12:
            feedback.append(dict(lead("feedback"), project=name))

        for k, rx in theme_res.items():
            if rx.search(low):
                theme_counts[k] += 1
        if praise_re.search(low):
            praise += 1

        fields = [("display", "history", text)]
        for i, (where, pt) in enumerate(paste_texts(e, cache_dir)):
            pastes += 1
            if pt is None:
                pastes_unreadable += 1
            else:
                fields.append((f"paste {i + 1}", where, pt))
        for field, where, body in fields:
            for kind, s, end in find_secrets(body):
                findings.append({"date": when.date().isoformat(), "time": when.strftime("%H:%M"),
                                 "project": name, "session": str(sid)[:8], "field": field,
                                 "stored_in": where, "kind": kind, "length": end - s})

    first, last = rows[0][0], rows[-1][0]
    today = dt.date.today()
    in_progress_month = today.month if today.year == args.year else None
    thread_id, thread = max(sessions.items(), key=lambda kv: len(kv[1]), default=("", []))
    thread_projects = collections.Counter(n for _, n in thread)

    out = {
        "year": args.year,
        "source": args.history,
        "range": {"first": first.date().isoformat(), "last": last.date().isoformat(),
                  "year_complete": today.year > args.year},
        "skipped": dict(skipped),
        "totals": {
            "prompts": len(rows),
            "sessions": len(sessions),
            "projects": len(projects),
            "active_days": len(by_day),
            "longest_streak_days": longest_streak(by_day),
            "prompts_per_active_day": round(len(rows) / len(by_day), 1),
            "prompts_with_pastes": sum(1 for _, e in rows if e.get("pastedContents")),
            "pasted_text_blocks": pastes,
            "pasted_blocks_not_scanned": pastes_unreadable,
            "prompts_without_session_id": no_session,
        },
        "charts": {
            "months": MONTHS,
            "by_month": by_month,
            "in_progress_month_index": in_progress_month - 1 if in_progress_month else None,
            "by_hour": by_hour,
            "by_weekday": dict(zip(WEEKDAYS, by_weekday)),
        },
        "busiest": {
            "month": MONTHS[by_month.index(max(by_month))],
            "month_prompts": max(by_month),
            "hour": by_hour.index(max(by_hour)),
            "hour_prompts": max(by_hour),
            "evening_prompts_from_19h": sum(by_hour[19:]),
            "top_days": [{"date": d.isoformat(), "weekday": WEEKDAYS[d.weekday()], "prompts": n}
                         for d, n in by_day.most_common(5)],
        },
        "longest_thread": {
            "session": str(thread_id)[:8],
            "prompts": len(thread),
            "first": thread[0][0].date().isoformat(),
            "last": thread[-1][0].date().isoformat(),
            "project": thread_projects.most_common(1)[0][0],
        } if thread else None,
        "themes": dict(theme_counts.most_common()),
        "theme_patterns": themes,
        "samples_included": args.samples,
        "praise_prompts": praise,
        "projects": [
            {
                "name": path.rstrip("/").split("/")[-1] or path,
                "path": path,
                "prompts": p["prompts"],
                "sessions": len(p["sessions"]),
                "first": p["first"].date().isoformat(),
                "last": p["last"].date().isoformat(),
                "claude_md": os.path.join(path, "CLAUDE.md") if os.path.isfile(os.path.join(path, "CLAUDE.md")) else None,
                "memory_dir": next((d for d in [os.path.expanduser(f"~/.claude/projects/{project_slug(path)}/memory")]
                                    if os.path.isdir(d)), None),
                "opening_prompts": p["opening"],
                "win_samples": p["wins"],
                "pain_samples": p["pains"],
            }
            for path, p in sorted(projects.items(), key=lambda kv: -kv[1]["prompts"])
        ],
        "top_projects_by_month": {MONTHS[m - 1]: [{"name": n, "prompts": c} for n, c in cnt.most_common(3)]
                                  for m, cnt in sorted(month_projects.items())},
        "feedback_to_claude": feedback,
        "secret_findings": findings,
    }
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
