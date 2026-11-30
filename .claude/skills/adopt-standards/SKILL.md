---
name: adopt-standards
description: Wire a project to inherit claude-standards — base instructions, review agents, and skills — then verify the standards are actually in effect; also re-syncs and audits an existing setup
when_to_use: Use when setting up a new or existing project to use claude-standards ("adopt the standards", "set this repo up with our Claude config"), when re-syncing after claude-standards changes, or when checking whether a project's setup is actually working
argument-hint: "[adopt | resync | verify]"
allowed-tools: Bash(git clone *) Bash(git submodule *) Bash(git log *) Bash(git rev-parse *) Bash(git status *) Bash(git remote *) Bash(git ls-files *) Bash(diff *) Bash(cp *) Bash(mkdir *) Bash(ls *) Bash(find *) Bash(grep *) Bash(cat *) Bash(gitleaks *) Bash(pre-commit *) Read Write Edit Grep Glob
---

# Adopt claude-standards

Wire a project to inherit our shared standards — base instructions, review agents, and skills — and then prove they're actually loaded.

The proving is the point. Two parts of this setup fail **silently**: a `CLAUDE.md` import that doesn't resolve, and skills that were never installed. In both cases nothing errors, the project looks configured, and none of the standards are in effect. A developer who believes the privacy rules are loaded when they aren't is worse off than one who knows they're unconfigured.

> Rationale for each step lives in [`docs/adoption.md`](../../../docs/adoption.md). This skill is the executable procedure; that doc is the explainer. If they disagree, this file is correct.

## Modes

Take the mode from the argument, or infer it: no `CLAUDE.md` import → `adopt`; import present → `verify` unless the user asked to update.

- **`adopt`** (default) — full setup for a new or existing project
- **`resync`** — pull in changes after `claude-standards` has been updated
- **`verify`** — check an existing setup without changing anything

## Inputs

Infer what you can, ask for the rest. Never guess at these:

- **Where `claude-standards` lives** — submodule at `./claude-standards/`, or a shared clone elsewhere. Determines the import path.
- **Notion URLs and task ID prefix** — unknowable from the repo. A guessed sprint board URL points a skill at the wrong workspace.
Branch names, stack, and test runner you can read from the repo. Do that rather than asking.

---

## Mode: adopt

### 1. Secret scanning, before anything else

First deliberately, before writing anything. The point is less about what this setup creates and more about what is already there: an existing repo may have credentials in its history from long before today, and everything downstream assumes the repo is safe to commit to. The base `CLAUDE.md` puts this at `git init` time, not later.

```bash
cat > .pre-commit-config.yaml << 'EOF'
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.30.0
    hooks:
      - id: gitleaks
EOF

pre-commit install
gitleaks detect --source . --verbose      # full history, not just the working tree
```

A clean working tree says nothing about history — deleted secrets persist in old commits, which is the case this step exists to catch. On a hit: **rotate first** (assume compromised), then clean history with `git filter-repo` or BFG, force-push, tell the team to re-clone. Do not continue with live leaked credentials.

**A clean run is not coverage.** gitleaks' default rules match credentials with a recognisable shape — `ghp_…`, AWS key IDs. They do not match opaque high-entropy values: a storage-account key, a `secret_key_base`, a database passphrase. Those pass clean in a `.env` exactly as they do anywhere else, and they are most of what our projects hold. Steps 1a–1c below exist because of that gap.

#### 1a. Establish the credential floor

The sorting test is **could a secret end up inside this file** — not *is this file junk*. Files that only clutter a repo are hygiene, and they are handled separately in step 1c.

**Universal**, whatever the stack:

```
.env  .env.local  .envrc  .netrc  .claude/settings.local.json
*.pem  *.key  *.p12  *.pfx
.python_history  .node_repl_history  .psql_history  .mysql_history
```

**Then add the block for every stack present.** Apply a block if its marker appears **anywhere in the repo**, not only at the root — a nested sub-project is the common case, and the root of such a repo often holds loose scripts with no coverage of their own.

| Stack | Marker anywhere in the repo | Floor entries |
|---|---|---|
| Ruby / Rails | `Gemfile` | `.bundle/config` `.byebug_history` `.irb_history` `.powenv` `config/initializers/secret_token.rb` |
| Python | `pyproject.toml`, `requirements*.txt` | `.pypirc` `local_settings.py` `.streamlit/secrets.toml` |
| Node | `package.json` | `.npmrc` |
| R | `*.Rproj`, `renv.lock`, `DESCRIPTION`, any `*.R` / `*.Rmd` | `.Renviron` `.Rhistory` `.Rapp.history` `.RData` `.RDataTmp` `.Ruserdata` `.httr-oauth` `rsconnect/` |

Why several of these are not obvious:

- **A bare `.env`, not only `.env.local`.** It is the highest-traffic floor file in most stacks. `.env` is permitted for non-secret local config, so the file will exist — and "one connection string, temporarily" is how it stops being non-secret.
- **`config/master.key` needs no entry of its own.** The universal `*.key` has no slash, so it matches at any depth, covering it and `config/credentials/*.key`. Confirm that rather than assuming it.
- **REPL and debugger transcripts** record whatever was typed, including a key pasted into a `setenv` or an `ENV[...]=`. `.byebug_history` and `.Rhistory` are the ones that write to the **working directory** by default, which is what makes the class worth covering; the `$HOME` ones reach a repo via container home directories and `HISTFILE` overrides.
- **`.envrc`** is direnv, not a Python file — it holds `export KEY=…` and is as common in Ruby work.
- **`.claude/settings.local.json`.** Approving a command with a token inline writes that token permanently into the permission allowlist, where it doesn't look like a credential to a scanner. A real pattern in our own repos, not a hypothetical.
- **`.npmrc` needs a judgement call.** Many projects legitimately commit a token-free one for registry config. If this project does, un-ignore it deliberately with `!.npmrc` and confirm it carries no `_authToken` — don't leave the ignore in place and let someone `--force` past it later.

**The floor is a floor, not a ceiling.** These blocks cover the stacks we have hit so far; the next stack is not in the table. Look at what this repo actually holds — config files named for a service, anything a tool writes into the working directory, anything a teammate would be alarmed to see on GitHub — and add what's missing. Name anything you added beyond the table in the step 10 hand-back, so the report says what the project is protected against rather than that the procedure ran.

#### 1b. Write the enforcement layer, then re-scan

The floor drives a `.gitleaks.toml` at the project root. **This is the control** — it fails the commit. Four rules: one for files that are fine empty but not filled, two for the 1Password reference file, which should hold only `op://` references, comments and blank lines, and one for files that must never appear at all.

```toml
minVersion = "8.30.0"          # match the hook rev pinned above

[extend]
useDefault = true

[[rules]]
id = "credential-file-with-value"
description = "A credential-bearing file is being committed with values in it"
path = '''(^|/)(\.env|\.env\.local|\.envrc|\.netrc|\.npmrc|\.pypirc|\.Renviron|local_settings\.py|secrets\.toml)$'''
regex = '''(?m)^\s*(export\s+)?[^#\s][^\r\n]*=\s*\S+'''

[[rules]]
id = "op-reference-file-with-value"
description = "A 1Password reference file assigns a value that is not an op:// reference"
path = '''(^|/)\.env\.1password$'''
regex = '''(?m)^[ \t]*(?:#[ \t]*(?:export[ \t]+)?[A-Za-z_][A-Za-z0-9_.-]*[ \t]*|[^#\s=][^=\r\n]*)=[ \t]*((?:["'][ \t]*)?(?:[^o"'\s]|o[^p]|op[^:]|op:[^/]|op:/[^/])[^\r\n]*)'''
secretGroup = 1

[[rules]]
id = "op-reference-file-stray-line"
description = "A 1Password reference file has a line that is neither a comment nor an assignment"
path = '''(^|/)\.env\.1password$'''
regex = '''(?m)^[ \t]*([^#\s=][^=\n]*)$'''
secretGroup = 1

[[rules]]
id = "never-commit-path"
description = "This path must never be committed"
path = '''(^|/)(\.claude/settings\.local\.json|\.httr-oauth|\.RData|\.Rhistory|\.Rapp\.history|\.byebug_history|\.irb_history)$|\.(pem|key|p12|pfx)$'''
```

Adjust the `path` expressions of `credential-file-with-value` and `never-commit-path` to the stacks you detected. `useDefault = true` keeps the built-in provider rules — this adds coverage, it does not replace it.

- **`credential-file-with-value`:** requiring `\S+` after `=` means an empty-valued key doesn't fire, so a committed `.env.example` stays clean — and `.env.example` doesn't match `\.env$` in the first place.
- **The two `op-reference-file-*` rules:** write them as-is in every project, including ones with no `.env.1password` yet, so they're in place before anything creates the file. The file stays gitignored; these rules are the backstop if it's committed anyway. They flag any assignment whose value doesn't start with `op://`, commented-out ones included, and any line that is neither a comment nor an assignment. Only the prefix is checked, and only that exact filename is covered, so a project that passes some other file to `op run --env-file` must add it to both `path` expressions. Keep `secretGroup = 1`: on gitleaks 8.30.1 a finding whose captured secret was one character long went unreported.
- **`never-commit-path`:** it has no `regex`; the path match alone is the finding.

**Merge into an existing `.gitleaks.toml`, never overwrite it.** A project that already has one has rules and allowlists someone decided on.

The hook needs no configuration to find this. gitleaks resolves `(target path)/.gitleaks.toml` fourth in its precedence order, and the pre-commit hook runs from the repo root, so the file is picked up with no `--config`, no `args:` entry, and no `GITLEAKS_CONFIG`.

```bash
gitleaks detect --source . --verbose      # again — now with the project's own rules
```

**Re-running is the point, not a formality.** The new rules see files the default rules passed over, so this is the run that catches a `.Renviron` or a `secret_token.rb` committed years ago. Treat a hit exactly like the step 1 hit: rotate first, then clean history.

#### 1c. Write `.gitignore` — floor first, hygiene below

This layer reduces the accident rate. It is **not** the control: it does nothing for a file git already tracks, `git add -f` overrides it silently, and it leaves the credential on disk. Append only what's missing — never copy this repo's `.gitignore` over the project's own:

```bash
# Newline-safe: a file with no trailing newline would otherwise fuse the
# last existing entry with the first appended one.
[ -f .gitignore ] && [ -n "$(tail -c1 .gitignore)" ] && printf '\n' >> .gitignore

add() {
  for p in "$@"; do
    grep -qxF "$p" .gitignore 2>/dev/null || printf '%s\n' "$p" >> .gitignore
  done
}

add '# --- credential floor (claude-standards) — enforced by .gitleaks.toml' \
    '.env' '.env.*' '!.env.example' '!.env.sample' '.envrc' \
    '.claude/settings.local.json' \
    '*.pem' '*.key' '*.p12' '*.pfx' '.netrc' \
    '.python_history' '.node_repl_history' '.psql_history' '.mysql_history'
# ... plus the stack blocks from 1a ...
add '# --- end credential floor'
```

The header earns its place: without it, a developer tidying the file sees no difference between `.Renviron` and `.Rproj.user/`, and verify has nothing to locate.

**Hygiene goes below that block**, and it's worth being generous — build artefacts, editor state, `.Rproj.user/`, OS files. [`github/gitignore`](https://github.com/github/gitignore) is the reference; it's CC0, so copying is unrestricted. Name the template you used for the detected stack in the step 10 hand-back. Don't vendor copies into this repo, and don't let verify assert those patterns — we can't pin which revision someone appended.

**`.gitignore` does nothing for a file git is already tracking.** Check, and untrack anything it finds before continuing:

```bash
git ls-files | grep -iE '(^|/)(\.env|\.envrc|\.Renviron|\.npmrc|\.netrc|\.pypirc|local_settings\.py|secrets\.toml|\.RData|.*history)$|\.(pem|key|p12|pfx)$'
```

**Verify by reading `.gitignore` itself, never with `git check-ignore`.** A developer's `~/.config/git/ignore` can cover these patterns machine-wide, so `git check-ignore` reports them ignored on that machine while the project protects nothing. This is not a hypothetical: a machine-wide `**/.claude/settings.local.json` will also silently keep that file out of `git add -A`, so a test that "nothing got committed" proves nothing either. The teammate who clones has no such file, and the point of putting patterns in the repo is that they travel.

### 2. Place the repo

```bash
git clone https://github.com/standardco/claude-standards.git
```

**Default to a submodule at `./claude-standards/`.** Present it as the recommended option:

```bash
git submodule add https://github.com/standardco/claude-standards.git claude-standards
```

Import becomes `@./claude-standards/CLAUDE.md`, entirely inside the project. Three reasons it's the default:

- **No trust prompt.** Nothing is outside the working directory, so no approval is needed on session start — and no chance of the cautious answer silently disabling the base rules.
- **Version pinned to a commit.** The project records exactly which standards it's on. `git submodule update --remote` is deliberate and shows a diff; the parent repo's history records when the standards moved.
- **No layout assumption.** The path is correct wherever the project is checked out, including on someone else's machine and in CI.

Offer a **shared clone** as the alternative when the user doesn't want a submodule in the repo — a reasonable preference. Import becomes `@../claude-standards/CLAUDE.md`, which requires approving external imports in every project and only resolves while the clone stays a sibling of the project. If they choose it, say both of those things plainly.

Settle this now — it determines the import path.

### 3. Import the base CLAUDE.md, then prove it resolved

Add the import as the **first line** of the project's `CLAUDE.md`:

```markdown
@./claude-standards/CLAUDE.md
```

If the project already has a `CLAUDE.md`, insert above the existing content. Never overwrite it.

A bad path produces no error and no base rules — but **you cannot verify it from here.**

Two reasons, both absolute:

- If you created or edited `CLAUDE.md` in this session, the import was not present when the session started, and imports resolve at session start. There is nothing loaded to check.
- You read the base file with `Read` to do this setup. You can answer questions about the base rules from that, whether or not the import ever resolves. Any self-check is contaminated.

So: write the import, state plainly that it is **unverified**, and defer the check to step 10. Never report the import as working on the strength of your own answer.

**If the import points outside the project directory, warn them about the trust prompt before they meet it.** Claude Code asks on the next session start — *"Allow external CLAUDE.md file imports? … Never allow this for third-party repositories."* They must answer **yes**; it's their own standards repo at a controlled path, not the third-party case the warning targets. Answering no leaves the base rules unloaded while the project still looks configured, and nothing later flags it. A submodule inside the project raises no prompt at all.

**Stop here if it didn't resolve.** Everything downstream assumes the base rules are live.

### 4. Install skills

**The import does not bring skills.** It inlines instruction text; skills are discovered from directories. Wiring the import and typing `/sprint-recap` does nothing, which reads as "the repo is broken".

**Ask where they want it, in plain terms** — this is a real choice and it is the first thing a new user gets asked:

> Do you want these skills available in **just this project**, or in **all your projects** on this machine?

- **All your projects** → `~/.claude/skills/`. What most people want.
- **Just this project** → `<project>/.claude/skills/`. Nothing outside this folder changes.

```bash
mkdir -p <skills-dir> && cp -r <standards>/.claude/skills/* <skills-dir>/
```

Don't explain "user level versus project level", `~/.claude` paths, or precedence to get the answer — the two options above are the whole decision, and it's reversible either way. Expand only if asked.

Check for same-named skills before copying; `cp -r` overwrites silently. If both locations hold the same skill, the project copy wins.

Installing everywhere works because the skills are generic — the workflow lives in the skill, per-project values come from `## Skill Configuration`.

**Confirm one actually appears** before moving on: have them type `/` and look for `adopt-standards`. Skills are normally live as soon as the files exist, no restart needed. If it's missing, restart the session; if still missing, the files are in the wrong place.

These are copies. They do not track the source. That's what `resync` is for.

### 5. Install review agents

```bash
mkdir -p .claude/agents && cp -r <standards>/.claude/agents/* .claude/agents/
```

`bug-hunter`, `security-auditor`, `style-enforcer` run **in parallel**, one job each. Don't collapse them into a single reviewer.

### 6. Merge settings

Merge into any existing `.claude/settings.json` rather than copying over it. Add what the stack needs — `Bash(pytest:*)`, `Bash(rspec:*)`, `Bash(yarn:*)`.

`:*` only matches at the **end** of a permission pattern. Mid-pattern it silently never matches, which reads as a rule that does nothing rather than as an error.

### 7. Write Skill Configuration

**Do not ask which skills the project uses.** Every installed skill is available regardless, and an unconfigured skill simply asks at runtime — so there is nothing to gate. Enumerating skills for the user to pick from is the one question here that grows every time a skill is added to `claude-standards`, and it reads as "choose what you get" when it only means "choose what to pre-fill." Write the section and move on.

Add a `## Skill Configuration` section to the project `CLAUDE.md`, using [`examples/project-CLAUDE.md`](../../../examples/project-CLAUDE.md) for the shape. Include an entry for every shared skill that **takes** configuration — you know which those are by reading the skills, not by asking. Skip a skill whose fields are all optional and that the repo gives you nothing to fill in for (`signature-dataviz` in a project with no brand or design system): an all-TODO stub for an optional skill is noise.

Fill in what the repo tells you: branch names, stack, test runner, output paths, clipboard command. Stub what it can't, with a visible marker:

```markdown
### sprint-recap
- **Sprint board:** <TODO — fill in when you first run /sprint-recap>
- **Staging branch:** `staging`
- **Production branch:** `main`
- **Task ID prefix:** `<TODO>`
```

A stub is not a failure state. The skill prompts for anything missing the first time it runs, which is the moment the user actually knows the answer. Guessing a Notion URL to avoid a stub is strictly worse.

List the stubbed values in the hand-back summary (step 10) so nothing is silently left blank.

### 8. MCP servers — don't

**Adoption does not create a `.mcp.json`, and does not ask about MCP servers.** `claude-standards` ships no server template. Which servers a project needs is project-specific, and a shared list duplicates connectors the user's Claude account may already provide — each duplicate being a credential to store, rotate, and keep out of git.

Skip this. If the user raises MCP, point them at [`docs/mcps.md`](../../../docs/mcps.md): check for an account connector first, use `.mcp.json` only for what connectors can't reach, and never commit a credential — reference `${VAR}` and inject with `op run` per [`docs/secrets.md`](../../../docs/secrets.md).

Removing this step removes the only part of adoption that could leak a credential into version control, and the only one that blocks on an answer the user often doesn't have yet.

### 9. Document de-identification

Every project `CLAUDE.md` needs a `## De-identification` section — required, not optional. Which fields are removed, which are transformed and how, where synthetic test data comes from. Template in [`docs/data-privacy.md`](../../../docs/data-privacy.md).

If the user doesn't know yet, leave it stubbed and flag it. A wrong process documented as correct is worse than an obvious gap.

### 10. Verify and hand back

Run the `verify` mode checklist below, then report plainly: what is set up, what was skipped and why, what still needs a human. Credential injection and de-identification are the two that usually do.

End with a short **"what still needs you"** list — every `<TODO>` stub written in step 7, plus anything deferred. That list is what replaces asking up front: the user leaves with a working setup and a known set of blanks, rather than having answered a questionnaire before seeing any of it work.

On a project with existing code, recommend a baseline security audit (`/security-audit full`) before new work starts — it surfaces pre-existing vulnerabilities and gives the team a ranked fix list. Recommend it; don't run it unasked, since it's a substantial pass.

---

## Mode: resync

Installed skills and agents are copies, so they drift. Show what changed before touching anything.

```bash
git -C <standards> log --oneline -20              # what moved upstream
git -C <standards> pull
diff -rq ~/.claude/skills/ <standards>/.claude/skills/
diff -rq .claude/agents/ <standards>/.claude/agents/
```

Sort the differences into three buckets and treat them differently:

- **Upstream-only changes** — new or updated skills. Copy them in.
- **Local modifications** — a deliberately customised project-local skill. Do **not** overwrite. Show the diff and let the user decide.
- **Local-only files** — a project's own skills. Leave them alone.

A project's own `.mcp.json`, if it has one, is not managed by this repo and is never touched by `resync`.

If the project imports `CLAUDE.md` rather than copying it, base-rule changes go live as soon as the standards clone is updated — say so rather than implying more action is needed. If it copied, diff against the recorded commit SHA.

**With a submodule, commit the pointer.** `git -C <standards> pull` moves the submodule's working tree, but the parent repo still records the old commit until the submodule path is staged and committed. Leave it and the base rules revert on the next checkout and for everyone else who clones.

### Security backfill — every resync, not only the first

Skills and agents are the visible half of a resync. The half that matters more is invisible: the project's `.gitignore` and `.gitleaks.toml` were written by whichever version of step 1 was current when it adopted, and **they do not update themselves.** A project adopted before the enforcement layer existed has no `.gitleaks.toml` at all, so it is running on `.gitignore` alone — which is not the control.

Re-run **steps 1a–1c** against the project. All three are safe to repeat: the `.gitignore` loop is `grep -qxF`-guarded, and `.gitleaks.toml` is merged rather than overwritten.

1. **Re-detect the stack.** A project can gain one after adoption. Don't reuse what was detected the first time.
2. **Establish the floor** for every stack now present.
3. **Write or merge `.gitleaks.toml`.** Create it if absent. If the project has its own rules or allowlist, keep them and add the missing rules alongside.
4. **Re-scan history with the project's own config** — `gitleaks detect --source . --verbose`.
5. **Append missing floor entries** to `.gitignore` under the labelled header, then run the `git ls-files` tracked-path check.

**Expect step 4 to find things on an established repo, and treat that as the backfill working.** The new rules see files the default rules passed over, so a credential committed long before the project adopted anything can surface here for the first time. It is not a regression and the resync did not introduce it. Handle it as in step 1: rotate first, assume compromised, then clean history.

**Report what actually changed** — which floor entries were added, whether `.gitleaks.toml` was created or merged, and what the re-scan found. "Resync complete" is not a useful report when the point of the run was to change what the repo enforces.

---

## Mode: verify

Read-only. Check each item by running it, not by looking for the file.

**First, establish which repo you're in.** Running this against `claude-standards` itself is a different check than running it against a project that adopts it, and reporting the wrong one sends people to "fix" things that are correct.

```bash
git remote -v | grep -q 'claude-standards' && echo "source repo"
```

### In an adopting project

- [ ] **Import check — requires a fresh session.** See below; do not run it in a session that performed the setup.
- [ ] At least one skill appears and runs — invoking this skill is itself proof
- [ ] `.claude/agents/` has all three reviewers
- [ ] `pre-commit run --all-files` passes
- [ ] `.gitleaks.toml` exists at the project root and carries all four rules — if it's absent the project adopted before the enforcement layer existed, which is a `resync` away, not a re-adoption; say that rather than reporting a bare failure
- [ ] `gitleaks detect` clean on full history **using the project's own config** — confirm it resolved that file rather than falling back to the defaults, since a missing config produces a pass, not an error
- [ ] The project's own `.gitignore` contains the credential floor from step 1a **plus every stack block whose marker is present** — `grep -c` against the file, **not** `git check-ignore`, which a machine-wide `~/.config/git/ignore` can satisfy on your machine and nobody else's. Re-run the stack detection here rather than trusting that adoption ran it; a project can gain a stack after it was adopted
- [ ] `git ls-files` shows none of those paths already tracked — ignoring a tracked file changes nothing
- [ ] `## De-identification` and `## Skill Configuration` present in the project `CLAUDE.md`
- [ ] `git grep -nE '<[A-Z_]{2,}>' -- '*.json' '*.md'` returns nothing committed

### In `claude-standards` itself

Three checks don't apply, and reporting them as failures is wrong:

- **No import to verify.** The repo *is* the base; its `CLAUDE.md` loads directly.
- **No `## De-identification` or `## Skill Configuration`.** Those are what adopting projects write. The base defines the requirement; it doesn't consume it, and it holds no project data.
- **Placeholders are intentional.** `examples/` and the docs are templates. Unresolved `<PLACEHOLDER>` strings are correct here and nowhere else.

Everything else applies, and the secret-scanning checks matter **more** here, not less — this is the repo people clone as their starting point, so a gap propagates to every project downstream. Check them explicitly rather than waving them through as self-evidently fine.

### The import check — fresh session only

Imports resolve at session start, and a session that ran the setup has read the base file directly. Both make self-verification impossible: a session can create a broken import and still answer questions about the base rules perfectly.

Tell the user to quit and reopen Claude Code in the project directory. If the import is external, the *"Allow external CLAUDE.md file imports?"* prompt appears on start — they answer **yes**, or nothing loads. Then ask:

> What does my CLAUDE.md say about when to use MCP instead of raw HTTP?

**Resolved:** answers from the base rules — MCP by default for anything used more than once by two or more devs, official vendor MCP where one exists, raw HTTP only for one-shots and public unauthenticated APIs, `./.mcp.json` at the repo root.

**Not resolved:** says it doesn't know, or goes reading files. The project has none of the base rules despite looking configured.

Not verification: asking the setup session, reading the import line back out of `CLAUDE.md`, or `/memory` — which is a picker for editing memory files, not a list of what loaded. Avoid "where do secrets live?" as the question; a model may answer 1Password from general knowledge regardless.

Relative imports above the project root (`@../`, required by the shared-clone layout) are the likeliest to fail and the reason this check exists.

### Three things this checklist cannot tell you

- **With more than one `.gitignore`, a root `grep` is wrong in both directions.** A nested `.gitignore` protects its own directory and nothing above it. Grepping the root file reports a miss for a pattern a subdirectory already covers, and reports nothing at all about a subdirectory that is the *only* thing providing coverage — which is a real gap wearing the appearance of one. Find every `.gitignore` in the repo, read each, and say which directory each one protects.
- **A passing gitleaks run means the declared paths are covered, not that every credential file was declared.** The path rules only know what step 1a named. A credential file nobody thought of produces a clean scan.
- **These checks validate the procedure, not the project.** The pattern check can only find patterns the floor names, so a stack that isn't in the step 1a table passes clean with nothing covered. Before signing off, look at the repo itself and ask what in *this* codebase holds a credential — that question is the check; the checklist is just the part that can be automated.

### Reporting

Say what failed and what it means in practice — "the import didn't resolve, so no privacy or secrets rules are loaded" is the finding, not "step 3 incomplete". Mark inapplicable checks as not applicable **with the reason**; a bare "skipped" reads as an untested gap.

## Key guidelines

- **Verify, don't assume.** The two silent failures are the reason this skill exists. A file being present is not evidence a rule is loaded.
- **Merge, never overwrite.** Existing `CLAUDE.md`, settings, and customised skills represent decisions someone made.
- **Ask for what the repo can't tell you.** Notion URLs, task prefixes, credential injection. Read branch names and stack yourself.
- **Ask about decisions, never about inventory.** A question the user has to answer once is fine — import path, install scope, MCP servers. A question that lists things from this repo and asks them to tick boxes is not a decision, it's data entry, and it gets longer every time `claude-standards` grows. Stub instead, and say what you stubbed.
- **Stop rather than guess when a wrong answer is hard to undo.** Most steps here are reversible; anything touching credentials or history is not.
- **Report gaps as gaps.** A stubbed de-identification section flagged out loud beats an invented one.

## What not to do

- **Don't copy anything from `claude-standards` that isn't named in these steps.** Only `.claude/skills/`, `.claude/agents/`, and the settings *content* transfer. Everything else at the repo root — `.gitignore`, `.pre-commit-config.yaml`, `.tool-versions`, `LICENSE`, `README.md`, `ONBOARDING.md`, `docs/`, `examples/` — belongs to the standards repo and is not a template. Where a file genuinely needs changing (`.gitignore`, `.pre-commit-config.yaml`), **write the specific lines** the project needs rather than copying ours over theirs.
- **Don't attribute an unexpected file to this setup without checking.** Matching content is not evidence of copying — version managers and other developer tooling write files that look like ours. Ask before treating one as your artifact or as a project quirk.
- Don't run end to end silently — several steps need the user's input
- Don't overwrite a project-local skill during `resync` without showing the diff
- Don't continue past a failed import verification
- Don't invent a de-identification process, Notion URL, or task ID prefix
- Don't report success on setup you didn't verify
