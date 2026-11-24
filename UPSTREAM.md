# Upstream reference
- Project: BottleCRM / Django-CRM — https://github.com/Django-CRM/Django-CRM
- Licence: MIT
- Baseline commit: f63fe8cf22bd818cea45427b48ef59da24206ff1 (2026-10-31, "Merge pull request #886 from Django-CRM/dev")
- Only change vs. upstream in the baseline commit: the `mobile/` (Flutter) folder was removed (out of scope, size). This file was added.

## Deviations from upstream made by the team

- 2026-11-25 (review fix F5 v): the upstream GitHub Actions workflows `tests.yml`, `codeql-analysis.yml`, `publish.yml` and `tag-release.yml` were moved (`git mv`, unmodified) from `.github/workflows/` to `.github/workflows-upstream-disabled/`, which disables them. Reason: `tests.yml` contains `|| true` escape hatches and pushes from CI; the team pipeline must have no escape hatches and consists only of `.github/workflows/pr-quality-gate.yml`. Details: `.github/workflows-upstream-disabled/README.md`.
- Environment-only additions (no product change) are listed in `docs/team/README_TEAM.md` (Environment deviations from upstream).
