# .claude/skills/

Reusable task templates. Skills are longer-form prompts for multi-step workflows that appear too often to re-type but are too complex for a simple slash command.

## Convention: generic skills, project-specific context

Skills in this repo are **generic** — they define the workflow steps, output format, and guidelines without hardcoding project-specific values (URLs, branch names, Notion page IDs, task ID prefixes, etc.).

Each project provides its own context in its `CLAUDE.md` under a `## Skill Configuration` section. Skills check that section first before asking the user for inputs. This keeps skills reusable across projects while still working out of the box for any given project.

See [`docs/adoption.md`](../../docs/adoption.md) for how to set up the `## Skill Configuration` section in a project's `CLAUDE.md`, and [`examples/project-CLAUDE.md`](../../examples/project-CLAUDE.md) for a template.

## Adding a skill

1. Create a `<skill-name>/SKILL.md` file here. Supporting files can sit beside it (`references/`, `scripts/`, `templates/`, `assets/`, `evals/`); adoption copies the whole folder.
2. Write a structured prompt with clear inputs, steps, and expected outputs.
3. Keep it generic — no project-specific URLs, IDs, or branch names. Use the project's `CLAUDE.md` for that.
4. Document it in this README.

## Current skills

| Skill | Trigger | What it does |
|-------|---------|-------------|
| `/adopt-standards` | "set this repo up with our Claude config" | Wires a project to inherit claude-standards, verifies the rules are actually loaded, re-syncs after upstream changes |
| `/sprint-recap` | "generate a sprint recap" | Cross-references Notion sprint board with git history, writes recap to Notion, creates a GitHub PR with release notes |
| `/release-notes` | "write release notes for v2.4.0" | Reconciles a tag range against merged PRs, linked issues, and sprint cards; creates a draft GitHub Release |
| `/user-docs` | "create user documentation" | Reads views, controllers, and routes to generate end-user feature guides with screenshot placeholders |
| `/security-audit` | "run a security audit" | Runs `security-auditor` in five parallel scoped passes, consolidates findings into a ranked report with proposed fixes |
| `/end-of-day` | "clocking out", "wrapping up for the day" | Sweeps for uncommitted and ephemeral state, writes a durable handoff note outside the repo, names tomorrow's first action |
| `/handoff` | "notes for the other session" | Summarizes this session's work as a briefing for a coupled project's Claude session and copies it to the clipboard |
| `/build-mcp-server` | "wrap this API in an MCP", "audit this MCP server" | Builds a read-only MCP server over an existing project's API, and audits one against the failure taxonomy that produces confidently wrong answers |
| `/1password` | "use the token from 1Password", a task that needs a credential | Finds items by metadata, writes `op://` references, runs commands under `op run`, so secret values never enter Claude's context |
| `/signature-dataviz` | Opt-in only: typed as `/signature-dataviz` | Art-directs a report, data story or standalone dashboard: finds the story, picks a visual direction, labels and annotates directly, critiques its own screenshot |
| `/year-wrapped` | Opt-in only: typed as `/year-wrapped` | Turns a year of Claude Code prompt history and project memory into a one-page mixtape recap: stats, wins by impact, lessons, what to drop, a 30-day plan |
| `/year-in-review` | Opt-in only: typed as `/year-in-review`, usually in December | Celebrates a project's year: drafts highlights from its releases and merged PRs, then builds a branded year-in-review web page with demo screenshots, with Standard Co in the footer |

### sprint-recap

Gathers task cards from a Notion sprint board, correlates with git branches and commits, determines deployment status, writes a structured recap to a Notion page, and creates a GitHub PR from staging to production with the recap as release notes.

**Usage:** `/sprint-recap [sprint-board-url] [recap-page-url]`

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- Sprint board Notion URL
- Recap page Notion URL or ID
- Staging and production branch names
- Staging environment URL
- Task ID prefix (e.g. `PROJ-`, `EDU-`)

### adopt-standards

Sets up a project to inherit this repo — base instructions, review agents, and skills — and then **proves the standards are loaded** rather than assuming the files landed. Two parts of the setup fail silently: a `CLAUDE.md` import pointing at the wrong path, and skills that were never installed because the import doesn't carry them. Both leave a project looking configured with none of the rules in effect, which is worse than an obviously unconfigured one.

Runs secret scanning *first*, before any step writes files. Merges rather than overwrites, since an existing `CLAUDE.md` or customised skill represents someone's decision. Creates no `.mcp.json` and asks nothing about MCP servers — that step was the only one that could leak a credential into version control, and the only one that blocked on an answer the user often didn't have.

Three modes: `adopt` (full setup), `resync` (pull upstream changes, showing local modifications rather than clobbering them), `verify` (read-only check that a setup still works).

[`ONBOARDING.md`](../../ONBOARDING.md) at the repo root is the bootstrap for developers who don't have the skill yet — it covers the four steps up to installing skills, then hands off to `/adopt-standards`. Share it with `ShareOnboardingGuide`. The procedure is maintained here; the bootstrap deliberately stops short of duplicating it.

**Usage:** `/adopt-standards [adopt | resync | verify]` — defaults to `adopt`.

**Project context needed:** none. This skill is what creates it.

### release-notes

Turns a range of shipped commits into technical release notes and creates a **draft** GitHub Release. Git history defines the scope; merged PRs, linked issues, and Notion sprint cards supply the reasoning; the diff verifies anything stated as fact.

Entries are grouped by what the reader must do — breaking changes first, internal work collapsed to one line — and every entry cites a PR number or SHA so it stays checkable later. Reads the actual diff before calling anything breaking, since a missed breaking change is the one error in release notes that becomes someone else's incident. Scrubs client names, PII, internal hostnames, and contributor emails out of card titles and PR bodies before anything reaches GitHub, because a release is public the moment it's published.

Distinct from `/sprint-recap`: that one is time-boxed, pre-merge, and written for reviewers as a PR body with a test plan. This one is version-boxed, post-merge, and written for whoever reads the Releases page later.

Run it after every production deploy, hotfixes included — the base rules require a release for each one, tagged at the deployed commit.

**Usage:** `/release-notes [v2.4.0 | v2.3.0..v2.4.0]` — omit the range to cover the last published release through the deployed commit (or `HEAD` outside a deploy).

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- What triggers a production deploy
- Release branch and tag scheme
- Notion sprint board URL and task ID prefix (optional — falls back to GitHub issues and PRs)

### security-audit

Runs the `security-auditor` agent five times in parallel, each pass scoped to one domain (SQL injection, auth/access control, XSS/CSRF, input processing, config/secrets), then consolidates and deduplicates findings into a severity-ranked report. Read-only by default; creates a branch with fixes and a PR only when asked.

The domain list lives here; the vulnerability checklist lives in [`.claude/agents/security-auditor.md`](../agents/security-auditor.md). Add new patterns to the agent, not to this skill.

**Usage:** `/security-audit [full | changed-files-only]`

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- Framework (auto-detected if not specified)
- Excluded paths (optional)

### user-docs

Reads the actual codebase to produce accurate user documentation — every field name, button label, and column header comes from the view templates. Outputs markdown with `[SCREENSHOT: ...]` placeholders suitable for GitHub, SharePoint wiki, or Notion.

**Usage:** `/user-docs [feature name or 'all new features']`

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- Output path (defaults to `docs/user-guide.md`)
- Target audience (admin users, end users, API consumers)
- Notion page URL (optional, for writing docs directly to Notion)

### end-of-day

Closes out a working session so tomorrow starts from a known state. Handles the three things that get lost overnight: uncommitted work in the repo, ephemeral state outside it (temp directories, hand-started services, exported env vars), and the reasoning behind non-obvious decisions.

Separates intentional changes from incidental churn — lockfile platform lines, test-runner state files, regenerated schema dumps — so nothing pollutes a diff. **Proposes commits rather than making them**; housekeeping is the worst moment for an unreviewed commit. Writes the handoff note outside the repo so it can't be swept into a `git add -A`, and prefers making fragile setup durable over documenting how to rebuild it.

**Usage:** `/end-of-day [optional extra context]`

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- Handoff note path (defaults to `~/Documents/<project>-handoff-<date>.md`)
- Baseline verification command and its known-good result
- Known ephemeral resources (local database, queue, background workers)
- Whether committing/pushing is pre-authorised (defaults to no — it asks)

### handoff

Bridges two tightly coupled projects running in separate Claude Code sessions — a service and the app that calls it. Summarizes what the current session built, changed, fixed, or found, and copies it to the clipboard for pasting into the other session.

Written **for the other Claude session, not for a human**: exact endpoint paths, parameter names and types, response bodies, and error strings, so the reader can act without follow-up questions it has no way to ask. Verifies status against git and `gh` rather than recollection, because describing local work as deployed is the failure mode that costs the other project a debugging session. Filters to what's actionable, and scrubs PII, credentials, and internal hostnames before anything reaches the clipboard.

Distinct from `/end-of-day`: that one writes a durable note for tomorrow's human in *this* project; this one writes a transient briefing for *another* project's session, now.

**Usage:** `/handoff [target project]` — the target is optional when the context makes it obvious.

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- Paired projects and their direction (producer or consumer)
- Deployment URLs per environment
- Clipboard command if not macOS `pbcopy`

### build-mcp-server

The build-side counterpart to [`docs/mcps.md`](../../docs/mcps.md), which covers only when to *reach for* an MCP. Scoped to read-only servers over an existing API, which is the shape we keep building.

Organised around one failure mode: the server returns a plausible `200` for a request it didn't actually perform — a filter accepted and silently dropped, an entitlement filter answering `[]` rather than `403`, a result capped without saying so. Nothing errors, so review doesn't catch it and the author's own fixtures confirm it. The output is a wrong answer in someone's analysis, attributed to the system of record. Every item in the audit taxonomy is a defect we actually shipped.

`create` starts where the work actually starts: **surveying what the upstream API can do**, from the upstream project's own source rather than its docs. Which filters exist, what paginates, whether any total is returned. That table is the design document — every gap in it becomes work on our side, because an endpoint that can't filter server-side forces local filtering, which is what drags in row caps, page-walking and completeness reporting. Tools are then designed as *questions*, not one-per-endpoint. Shapes get confirmed with a live call, never from the source, because the two disagree in ways that fail silently.

`audit` is the same taxonomy applied backwards, and an **upstream API change is its trigger** — most of these describe a server that was correct when written and stopped being correct when something upstream moved, with no line of our code changing.

Carries no file tree, no SDK code, and no package names. Those date, and a stale sample in a standards repo gets copied rather than questioned. Ships no server list and names no API, in keeping with e593551.

**Usage:** `/build-mcp-server [create | audit]` — inferred from whether a server exists yet.

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- The upstream project and where its source is
- Upstream API base URL and where its credential lives
- Endpoints in scope
- Whether anything other than read-only is permitted (defaults to no)
- Whether it may be run against the live API, and with which credential

### 1password

The procedure behind the base rule that credentials are injected at runtime with the 1Password CLI. Its one rule is that **Claude handles references, never values**. It lists items and field labels, writes `op://` references to a gitignored `.env.1password`, and launches commands under `op run`, which passes values only to the child process and masks them in its output. Checks use lengths, counts and equality tests, never the value.

It's a skill and not an MCP server deliberately. A tool call returns its result into the model's context, so a 1Password MCP would deliver exactly what the rule forbids. `allowed-tools` pre-approves only the metadata commands. The skill doesn't pre-approve `op item get`, `op read` or `op run`, so those prompt unless a project allows them. Pre-approving `op item get` would also pre-approve `--reveal`. The skill tells the human never to answer "don't ask again" for them.

It encodes what tripped up its first real use. Multiple signed-in accounts make every command fail until `--account` is passed on each one. A Secure Note's body comes back from a plain `op item get` without `--reveal`, so every JSON lookup is treated as a value read. A reader that only looks for concealed fields silently misses a note. And an item named in a handoff may not exist, in which case the skill stops and asks rather than trying near-matches.

The base [`settings.json`](../settings.json) denies `op read`, and any `op` command carrying `--reveal` or `--no-masking`. These are prefix and glob matches, so they catch a careless approval or a wrong step, not a determined bypass: `op --account x read …` slips past the first. A PreToolUse hook that parses the command properly stays deferred until a value actually leaks.

**Usage:** `/1password [what the credential is for, or the item title]`

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`):
- 1Password account URL (set as `OP_ACCOUNT`; required when more than one account is signed in)
- Vault
- Reference file (defaults to `.env.1password`)

### signature-dataviz

**Author:** Alex Pavluck ([@alexpavluck](https://github.com/alexpavluck)).

The art-direction layer for data visualizations and dashboards that should look designed rather than like Excel output or a stock admin template. It finds the story and writes titles that state it, commits to one visual direction, uses a 60-30-10 palette and chart forms beyond bar, line and pie, labels and annotates directly in the Tufte style, composes the page around one hero, and checks the rendered page from a screenshot. Pairs with a `dataviz` skill for chart correctness and accessibility if one is installed (Anthropic ships one); it works without.

**Opt-in.** `disable-model-invocation` is set, so it runs only when someone types `/signature-dataviz`. A plain "make a dashboard" gets the base Design baseline, not this. Making it automatic is a one-line change, deferred until it has been used on real work.

On a standalone page it runs the full workflow. Inside an existing app, the project's design system wins: the skill keeps the story, chart forms and labelling, and skips choosing a direction, palette and typefaces. Counts small enough to identify someone are suppressed everywhere in the output, including tooltips and the page's embedded data, and one-mark-per-item forms plot aggregated units, never individuals. This matters for public health and education data.

It doesn't prescribe colours: the caller sets them in the request or the project's configuration, and the skill decides how they're used (one accent on the finding, everything else muted). `references/taste.md` is the team's default taste. Change it by PR, not from a session, since installed skills are copies. `evals/` holds four test prompts with graders, one of them for the small-number rule, for checking changes to the skill.

**Usage:** `/signature-dataviz [what to build]`

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`, all optional):
- Brand palette and typefaces, or the design system to follow
- Default visual direction
- Small-number suppression threshold (defaults to 10)

### year-wrapped

A year-end recap, run each December. It acts as the user's editor and data analyst, and builds one page from a year of Claude Code use: top stats and rhythm, the year's 5–10 biggest wins ranked by impact, lessons tied to dated incidents, what to drop, and a week-by-week plan for the first 30 days of the new year, built from the projects' open items. The design is a cassette mixtape, kept in `templates/mixtape.html` so it stays the same every year.

The numbers come from `scripts/wrapped_stats.py` (stdlib Python), which reads `~/.claude/history.jsonl`. That file holds one line per prompt across every project, and it is the only local record that isn't pruned. The skill never reads the history files itself. People paste credentials and customer data into prompts, so the script reads the files and emits only counts, dated leads, and the location of each credential it finds, never the value. Redacted prompt excerpts are opt-in (`--samples`), because names and other personal details can't be caught by a pattern. Those findings go to the user first, as rotation items. Wins and lessons come from each project's memory, `CLAUDE.md` and git history, not from prompt volume, because the busiest thread is rarely the most important one. The page refers to people by role.

**Opt-in.** `disable-model-invocation` is set, because the skill reads history from every project on the machine. claude.ai web and mobile chats aren't stored locally, so the "Life" side of the page depends on what the user adds.

**Usage:** `/year-wrapped [year]`, which defaults to the current year.

**Project context needed:** none. It's personal and reads `~/.claude` directly.

### year-in-review

**Author:** Alex Pavluck ([@alexpavluck](https://github.com/alexpavluck)).

Run from whatever project you're working on, usually in December, to celebrate the year's progress. The result is one static web page for the team, partners, funders or users: a headline, the year in numbers, a short intro, one story per highlight with a screenshot, an "also new" section, a "looking ahead" roadmap marked by how firm each item is, and the product's logo and colours with Standard Co credited in the footer. The output is a folder (`index.html`, `img/`, and a `README.md` for the developer who adds it to the production site), plus a shareable link when an artifact tool is available; the skill reports its sharing state and narrows it if it's wider than the audience. It's a web page on purpose: email and PDF versions looked much worse when we tried them, so the skill suggests an email that links to the page instead.

**Where the year comes from.** It drafts the highlights from the project itself, reading GitHub Releases, merged PRs and commits every time, because plenty of work ships without a release, plus any sibling repos that belong on the page. It groups the work into themes ranked by what changed for users, not a changelog. The team adds anything the repo doesn't show, and cuts and reorders, before anything is written. It also reads the project's tracker (Notion, Linear, Jira) for cards completed in the year and the roadmap, counting a Done card as shipped only if the repo or the person backs it. If a mail tool is connected and the person agrees, it lists mail they sent that year about the product, and opens only the messages they pick. Received mail stays out, because it's mostly other people's personal data. Nothing below a quote marker is used, and nothing from an email is quoted or names anyone.

**Last year's promises.** Each page carries its "looking ahead" roadmap as a JSON block (`yir-ahead`, which `check_page.sh` validates). From the second year on, the run reads it from the page listed under `Previous pages`, marks each item shipped, partly shipped or not yet against the repo and tracker, and puts a "What we said we'd do" table on the new page. Slipped items are stated plainly rather than dropped. Nothing is marked shipped without evidence.

**Key figures** come from a configured source, then from analytics confirmed to be live (a retired product can sit in a layout recording nothing), then from the app's own records as aggregate counts. For those it uses the project's API or a read-only MCP server where one exposes the figure. Otherwise, with the person's yes, it runs aggregate counts against the database, which `docs/data-privacy.md` allows for analysis only as aggregated results. `references/production-counts.md` sets the rules: a narrowly scoped role through `/1password`, each query shown as it runs. Only counts and numeric sums are allowed, grouped only by dimensions that identify no one, and counts of people under the threshold are suppressed inside the query. It offers about ten candidate figures and lets the person pick five, one to lead and four beside it (or four in a strip when none leads), plus any secondary figures for the panel below.

**Audience comes first**, because it decides what may go on the page: internal (our team and the organisation that commissioned the product: names, engineering detail, with a go-ahead) or public (roles instead of names, nothing internal). The person sets it each run, the most public signal wins, and an unattended run assumes public. Pages travel, so an internal page carries an audience line, and its production screenshots are replaced before any wider sharing.

**Screenshots** depend on who the data in them is about. Opening a screenshot puts its data into the Claude workflow whoever reads the page, so data about the people a product serves (patients, learners, grades) is demo-only at every audience. Production screenshots of staff users (the people who operate the product) are allowed only for an internal audience, and only where the project's committed `CLAUDE.md` records that exception with its reason, scope and approver, which is how the base rules let a project override one. The person says what each file is before Claude opens it. Redactions are confirmed by the person before anything is published. Real PII turning up anyway is treated as a privacy incident under `docs/data-privacy.md`, not a file to swap. Everything else is demo data. Viewing each image is a backstop for what remains (browser bars, a signed-in email, an API key, an unexplained failure count), not the de-identification step. Survey results and emails are asked for de-identified too, and small counts of people stay off the page.

**Scripts.** `crop.sh` crops and redacts with ffmpeg, because macOS `sips --cropOffset` ignores its offset, and refuses translucent redaction colours. `placeholder.sh` makes labelled SVG placeholders, so the page can be built and reviewed as a private draft before screenshots arrive. `check_page.sh` fails on leftover placeholders, missing images, stray files in `img/` (where an uncropped original would be published), broken contents links and a bad roadmap block, then captures the page at desktop and 500px width with headless Chrome; `--draft` accepts placeholder images. `contrast.py` checks the token colour pairs the page uses, in both modes. `artifact_copy.sh` generates the copy the Artifact tool publishes (no document skeleton), staged in the scratchpad, so the published page is never edited by hand. `crop.sh` and `check_page.sh` need ffmpeg. A GitHub repo for the page is created only when asked, and private.

Facts stay to what the sources support: no invented quotes or figures, planned work in the future tense, external sources credited with their own caveats, and people named only with the go-ahead. It never reads Claude Code prompt history.

Distinct from `/year-wrapped`: that one is a personal recap of a year of Claude Code use. This one is about a project's year, for its team and the people it serves.

**Opt-in, deliberately.** `disable-model-invocation` is set, so it runs only when someone types `/year-in-review`; a plain "make a newsletter" doesn't run it. It's used about once a year, with a decision about audience up front, so typing the command is the right trigger. It stays opt-in.

**Usage:** `/year-in-review [year]`, which defaults to the current year.

**Project context needed** (in `CLAUDE.md` → `## Skill Configuration`, all optional):
- Product name and public domain
- Audience: internal or public
- Production screenshots exception, if any (internal audience only)
- Product logo path, and brand colours and typefaces or the design system to follow
- Where the key figures come from (an analytics report skill, a dashboard, or app records)
- Sprint board or tracker (falls back to the `release-notes` or `sprint-recap` one)
- Sibling repos that belong on the page
- Previous pages, by year (the skill offers to add each new one)
- Small-number threshold (defaults to 10)
