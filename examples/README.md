# examples/

Starter templates for project-level configuration.

| File | Use |
|------|-----|
| `project-CLAUDE.md` | Copy to a new project's root as `CLAUDE.md`. Fill in placeholders, remove inapplicable sections. |
| `deploy-release-step.yml` | Add its `release` job to a project's production deploy workflow. Calls [`draft-release.yml`](../.github/workflows/draft-release.yml) to open a draft GitHub Release for every deploy, so none goes unrecorded when Claude isn't involved. A deliberate skip takes a reason, kept in the run summary. |

See [`docs/adoption.md`](../docs/adoption.md) for the full adoption walkthrough.
