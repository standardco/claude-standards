<!--
  Template for a project-level CLAUDE.md.
  1. Copy this file to your project root as CLAUDE.md.
  2. Replace all <PLACEHOLDERS>.
  3. Remove sections that don't apply.
  4. Add project-specific rules below the import.
-->

@./claude-standards/CLAUDE.md

# <Project Name> — Project-specific rules

## What this project is

<One paragraph: what the service does, what stack it uses, who it serves.>

## Repo structure

```
<PROJECT_ROOT>/
├── src/
├── tests/
├── docker/
└── ...
```

Key files:
- `<PATH>` — <what it does>
- `<PATH>` — <what it does>

## Stack

- Language: `<LANGUAGE_AND_VERSION>`
- Framework: `<FRAMEWORK>`
- Database: `<DATABASE>`
- Test runner: `<TEST_RUNNER>`
- Package manager: `<PACKAGE_MANAGER>`

## Commands

```bash
# Bootstrap
<BOOTSTRAP_COMMAND>

# Run tests
<TEST_COMMAND>

# Run locally
<DEV_COMMAND>

# Lint
<LINT_COMMAND>
```

## De-identification

<!-- Required. Describe how real data is stripped before entering any Claude workflow. -->

**Fields removed before data touches Claude:**
- `<FIELD_NAME>` — reason
- `<FIELD_NAME>` — reason

**Fields transformed:**
- `date_of_birth` → age bucket (decade)
- `zip_code` → state/region
- `<FIELD>` → `<TRANSFORMATION>`

**De-identification script:** `<PATH_TO_SCRIPT>`

**Synthetic test data:** Generated with `<TOOL>`. Seed datasets at `<PATH>`.

## Skill Configuration

<!-- Provide project-specific context for shared skills from claude-standards. -->
<!-- Skills check this section for defaults before prompting the user. -->
<!-- Only include skills your project uses — remove the rest. -->

### sprint-recap
- **Sprint board:** <NOTION_SPRINT_BOARD_URL>
- **Recap page:** <NOTION_RECAP_PAGE_URL>
- **Staging branch:** `staging`
- **Production branch:** `main`
- **Staging URL:** <STAGING_URL>
- **Task ID prefix:** `<PREFIX>-`

### release-notes
- **Production deploy trigger:** <merge to `main` | push of a `v*` tag | `<DEPLOY_COMMAND>`> — every one gets a GitHub Release
- **Release branch:** `main`
- **Tag scheme:** `v<MAJOR>.<MINOR>.<PATCH>` | `<YYYY>.<MM>.<N>`
- **Sprint board:** <NOTION_SPRINT_BOARD_URL> (optional — falls back to GitHub issues/PRs)
- **Task ID prefix:** `<PREFIX>-`

### user-docs
- **Output path:** `docs/user-guide.md`
- **Audience:** <TARGET_AUDIENCE>
- **Notion page:** <NOTION_DOCS_PAGE_URL>

### end-of-day
- **Handoff note path:** `~/Documents/<PROJECT>-handoff-<date>.md`
- **Baseline command:** `<TEST_COMMAND>` — known good: `<N examples, M failures>`
- **Ephemeral resources:** <e.g. local test database on port NNNN, background worker>
- **Commit authorisation:** ask before committing (default) | pre-approved

### handoff
- **Paired project:** `<OTHER_PROJECT>` — this project is the <producer | consumer>
- **Deployment URLs:** production `<PROD_URL>`, staging `<STAGING_URL>`
- **Clipboard command:** `pbcopy` (macOS default) | `xclip -selection clipboard` | `wl-copy`

### build-mcp-server
<!-- Only if this project *is* an MCP server. Remove otherwise. -->
- **Upstream project:** `<REPO_OR_PATH>` — read its routes/controllers for the capability survey
- **Upstream API:** <BASE_URL> — credential in <1Password item | SSM path>, never the value
- **Endpoints in scope:** <PATH>, <PATH>
- **Read-only:** yes (default) — changing this is a decision, not a commit
- **Live API access:** permitted with <CREDENTIAL_SOURCE> | not permitted
- **Known upstream gaps:** <e.g. no server-side filter on PATH, no total count — filtered locally>
- **Reference implementation:** <PATH_TO_EXISTING_SERVER> (optional)

### 1password
- **Account:** `<TEAM>.1password.com` — passed as `OP_ACCOUNT`; required when more than one account is signed in
- **Vault:** `<VAULT>`
- **Reference file:** `.env.1password` — gitignored; `op://` references only, never values

### signature-dataviz
- **Palette and typefaces:** <BRAND COLOURS AND FONTS, or "follow the design system">
- **Default direction:** <e.g. Editorial, or "none">
- **Small-number threshold:** <e.g. counts under 10 are suppressed>

### year-in-review
- **Product and domain:** <PRODUCT NAME>, <PUBLIC DOMAIN or "none">
- **Audience:** <internal (who) | public> — decides what can go on the page
- **Production screenshots:** <omit for demo data only, or "allowed — reason: <why demo data can't show it>; scope: staff users' names and work emails, never data about people served; approved by <role>, <date>" — a documented exception to the base data-privacy rule, internal audience only>
- **Logo, colours and typefaces:** <PATH or URL to the product logo; brand colours and fonts, or "follow the design system">
- **Key figures source:** <e.g. the usage-report skill, a dashboard URL, or "app records" (aggregate counts through a read-only credential)>
- **Sibling repos:** <PATHS or owner/name of other repos that belong on the page, or "none">
- **Tracker:** <SPRINT BOARD or ROADMAP URL> (optional — falls back to the release-notes or sprint-recap board)
- **Previous pages:** <YEAR> → <LINK or FOLDER> (one line per year; next year's run checks its roadmap)
- **Small-number threshold:** <e.g. counts under 10 are not shown>

## Conventions

<!-- Add project-specific rules the style-enforcer should know about. -->

- Design system: <PATH to tokens, component library or DESIGN.md, or "none — the base design baseline applies">
- <Convention 1>
- <Convention 2>

## Requirements vs. implementation choices

<!-- Optional, but add it as soon as this project has one value that came from a spec. -->
<!-- Only list what you've confirmed. An unverified row here is worse than no row. -->

**Confirmed requirements** — do not change without asking. Each is also marked at its
definition site with a `SPEC REQUIREMENT` comment.

| Value | Defined in | Source | What it means |
|---|---|---|---|
| `<VALUE>` | `<PATH>` | <spec / stakeholder / ticket ID> | <the constraint, in one line> |

**Provenance unknown** — might be a requirement, might be a default someone picked. Treat as
a requirement until someone establishes otherwise, then move the row up or delete it.

| Value | Defined in | Who or what would know |
|---|---|---|
| `<VALUE>` | `<PATH>` | <person, ticket, or doc to check> |

## Prohibited patterns

<!-- Things Claude must not do in this project. -->

- Do not use `<BANNED_LIBRARY>` — we use `<PREFERRED_LIBRARY>` instead.
- Do not modify `<SENSITIVE_FILE>` without a second review.
- Do not change any value listed above under **Requirements vs. implementation choices**, or any value carrying a `SPEC REQUIREMENT` comment. Propose the change instead.

## Known gotchas

<!-- Surprising things about this codebase that would trip someone up. -->

- <Gotcha 1>
- <Gotcha 2>
