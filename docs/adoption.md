# Adopting claude-standards in a project

This is the **explainer**: what the pieces are, how they fit together, and which decisions you have to make. It is not a step-by-step procedure.

The procedure is the [`/adopt-standards`](../.claude/skills/adopt-standards/SKILL.md) skill:

```
/adopt-standards adopt      # full setup for a new or existing project
/adopt-standards resync     # pull in changes after this repo is updated
/adopt-standards verify     # read-only check that a setup still works
```

If you don't have the skill yet, [`ONBOARDING.md`](../ONBOARDING.md) at the repo root bootstraps you to the point of having it, then hands off. It's also what you share with a new developer — see `ShareOnboardingGuide`.

Keeping the steps in one place is deliberate. A procedure duplicated across a doc and a skill drifts, and the copy that drifts is always the one someone follows.

---

## The mental model

Adoption moves three different kinds of thing into your project, and they behave differently. Most confusion about this repo comes from treating them the same.

| What | How it arrives | Updates when this repo changes? |
|------|----------------|---------------------------------|
| Base instructions (`CLAUDE.md`) | **Imported** via `@path` | Yes, automatically — the import resolves at load time |
| Skills (`.claude/skills/`) | **Copied** to `~/.claude/skills/` or the project | No — copies drift, use `resync` |
| Review agents (`.claude/agents/`) | **Copied** to the project | No — copies drift, use `resync` |

The consequence people trip on: **the `@import` does not bring skills.** It inlines instruction text. Skills are discovered from directories. Wiring the import and then typing `/sprint-recap` does nothing, and the natural conclusion is that the repo is broken.

## Two failures that are silent

Both leave a project looking correctly configured with none of the standards in effect. That is worse than an obviously unconfigured project, because nobody goes looking.

**A `CLAUDE.md` import that doesn't resolve.** `@./claude-standards/CLAUDE.md` assumes the repo is at exactly that path. Point it somewhere else and you get no error, no warning, and no base rules — including the privacy and secrets policies.

There is no file or command that reports what loaded. `/memory` is a picker for *editing* memory files, not a list of active instructions, and seeing the import line in `CLAUDE.md` only proves the line exists. **The check has to be behavioural, and it has to run in a fresh session** — ask something only the base rules can answer:

> What does my CLAUDE.md say about when to use MCP instead of raw HTTP?

Fresh session matters for two reasons. Imports resolve at session start, so a session that just *created* `CLAUDE.md` has nothing loaded to check. And a session that performed the setup has read the base file directly, so it can answer correctly whether or not the import works. A setup session can produce a completely broken import and still pass its own test.

If a fresh session can't answer without going and reading files, the import didn't resolve. Relative imports pointing above the project root (`@../`) are the likeliest to fail.

**Skills that were never installed.** Covered above. Confirm a skill actually appears and runs.

`/adopt-standards verify` checks both, plus the rest, by running them rather than looking for files.

## Decisions you have to make

### Where this repo lives

- **Submodule at `./claude-standards/` — the default.** Import is `@./claude-standards/CLAUDE.md`, entirely inside the project. No trust prompt, pinned to a specific commit, and the path is correct wherever the repo is checked out — including on a teammate's machine and in CI. Updated deliberately with `git submodule update --remote`, which produces a reviewable diff and records in the parent repo's history when the standards moved.
- **One shared clone** outside your projects — import is `@../claude-standards/CLAUDE.md`. One place to pull updates and no submodule in the repo, which some teams prefer. Costs below.

**The shared clone carries a cost that isn't obvious.** Because the import points outside the working directory, Claude Code asks for approval on session start:

> **Allow external CLAUDE.md file imports?**
> This project's CLAUDE.md imports files outside the current working directory. Never allow this for third-party repositories.

Answer yes and it works — verified. Answer no and the base rules never load, silently, while the project still looks configured. Every project adopting this way hits the prompt, and the cautious answer is the wrong one.

The shared clone also assumes a directory layout: `@../claude-standards/` only resolves if the clone is a sibling of the project. Move either one and every import breaks.

And it pins nothing — a shared clone is silently whatever commit it happens to be sitting at, so two projects on the same machine can never be on different versions, and nothing records when the standards changed under them.

A submodule has none of these problems. Its cost is carrying a submodule in each repo and remembering `git submodule update --remote`. Prefer it unless your team has a specific objection to submodules.

This determines your import path, so settle it before writing the import.

### How much you override

| Mode | When to use |
|------|-------------|
| **Base + custom overrides** | Most projects — inherit everything, add project-specific rules below the import |
| **Base + API-specific rules** | Services with complex schemas or endpoint contracts |
| **Base as-is** | Internal tooling with no project-specific Claude rules |

### Import or copy the base rules

Importing is strongly preferred — updates land automatically. If you must copy `CLAUDE.md` instead, record where it came from so a future re-sync has a baseline to diff against:

```markdown
<!-- Inherited from claude-standards @ <commit-sha>. Re-sync when base changes. -->
```

### Where skills live

Setup asks this as a plain question — *just this project, or all your projects on this machine?* — because that's the whole decision from a user's point of view. The mechanics behind it:

- **All your projects** → `~/.claude/skills/`. The default answer for most people. Works because the skills are generic: the workflow lives in the skill, per-project values come from a `## Skill Configuration` section in each project's `CLAUDE.md`, so one copy serves every repo.
- **Just this project** → `<project>/.claude/skills/`. The right answer when a project needs to **modify a skill's behaviour** rather than just its inputs, or when someone is trying the standards out before committing to them everywhere.

If both exist, the project copy takes precedence. Either way it's a file copy, so switching later costs nothing — don't present it as a decision that needs getting right first time.

## Things worth knowing before you start

**Secret scanning comes first, not last.** Chiefly to find what's already there: an existing repo may carry credentials in its history from long before it adopted anything, and every later step assumes the repo is safe to commit to. Audit history, not just the working tree — deleted secrets persist in old commits, and a clean checkout says nothing about that. The base `CLAUDE.md` puts this at `git init` time.

**`.gitignore` is not the credential control, and adoption stops treating it as one.** It's a decluttering tool: it does nothing for a file git already tracks, `git add -f` overrides it silently, and the credential stays on disk regardless. What it does is lower the accident rate, which is worth having — just not worth mistaking for a boundary.

The boundary is a `.gitleaks.toml` at the project root declaring the credential-bearing paths, which fails the commit. It exists because the default scanner rules match credentials with a recognisable shape and miss opaque ones — a storage key or a `secret_key_base` passes clean in a plain `.env`. Recognising the secret isn't solvable; recognising the declared file is. Full ordering of the layers in [`secrets.md`](secrets.md).

**Which paths are credential-bearing is stack-specific, and the list is a floor.** These files are named by the ecosystem, not by a universal convention — R's `.Renviron` does the job of `.env`, `.byebug_history` is a Ruby console transcript, and nothing generic matches either. Adoption writes a universal set plus a block per stack it detects, but a checklist can only find what it already names: passing it means the known paths are covered, not that the project is. Look at what the repo actually holds before you call the step done.

**Adoption sets up no MCP servers.** This repo ships no `.mcp.json` template — which servers a project needs is project-specific, and a shared list duplicates connectors your Claude account may already provide, each duplicate being a credential to store and rotate. Add servers per project when you need them; see [`mcps.md`](mcps.md) for the decision rules and [`secrets.md`](secrets.md) for injecting credentials without committing them.

**De-identification is required, not optional.** Every project `CLAUDE.md` needs a `## De-identification` section covering which fields are removed, which are transformed and how, and where synthetic test data comes from. Template in [`docs/data-privacy.md`](data-privacy.md). If you don't know the answer yet, stub it and flag it — a wrong process documented as correct is worse than an obvious gap.

**`style-enforcer` reads your `CLAUDE.md`.** The agent needs no changes to work; it picks up project conventions from the file. Edit `.claude/agents/style-enforcer.md` directly only when you want review rules that don't belong in `CLAUDE.md`.

**Permission patterns:** `:*` only matches at the **end** of a pattern. `Bash(git:*)` works; mid-pattern it silently never matches, which reads as a rule that does nothing rather than as an error.

**Skill Configuration is optional, and stubs are fine.** Every installed skill works whether or not it has an entry — an unconfigured skill just asks at runtime, which is usually the moment you actually know the answer. Setup writes the section with `<TODO>` markers rather than interviewing you about skills you may never run. Fill them in as you go.

**Resolve every placeholder before committing.** Check with `git grep -nE '<[A-Z_]{2,}>' -- '*.json' '*.md' '*.yml' '*.yaml'`. The exception is this repo itself — `examples/` and the docs here are templates, so unresolved placeholders are correct in `claude-standards` and nowhere else.

## After adoption

Run a baseline security audit on any project with existing code:

```
/security-audit full
```

This surfaces pre-existing vulnerabilities and gives the team a prioritized fix list before new work starts. See [`.claude/skills/security-audit/SKILL.md`](../.claude/skills/security-audit/SKILL.md).

## Keeping in sync

`/adopt-standards resync` handles this. What it's working around:

- **Imported `CLAUDE.md`** — current as soon as the standards clone is updated. With a submodule, commit the pointer afterwards or it reverts on the next checkout.
- **Submodule** — `git submodule update --remote`.
- **Copied files** — skills and agents are snapshots. `resync` diffs them against upstream and separates genuine upstream changes from your deliberate local modifications, so a customised skill doesn't get silently clobbered.
- **The project's own security files** — `.gitignore` and `.gitleaks.toml` live in the project and were written by whichever version of step 1 was current when it adopted. They don't update themselves, so `resync` re-runs the credential floor, creates or merges `.gitleaks.toml`, and re-scans history with the project's own rules. Expect that scan to surface things on an older repo: the new rules see files the defaults passed over, including credentials committed long before the project adopted anything.
- **A project's own `.mcp.json`** — not managed by this repo, and never touched by `resync`.
