# Upstream workflows, disabled for the team pipeline

The four files in this folder are **upstream Django-CRM / BottleCRM workflows** from the baseline commit `f63fe8cf` (`UPSTREAM.md`). They are not ours and are kept unmodified, for reference only. GitHub Actions only runs workflows in `.github/workflows/`, so moving them here (with `git mv`, history preserved) disables them. The only workflow of the team pipeline is `.github/workflows/pr-quality-gate.yml`.

| File | Upstream purpose | Why disabled for the team pipeline |
|---|---|---|
| `tests.yml` | upstream test suite on every push / PR, coverage badge commit | contains escape hatches (`git add coverage-badge.svg \|\| true`, `git push \|\| true`): the brief requires a gate with **no escape hatches**; it would also push commits from CI and run upstream tests that are not part of our test basis (upstream tests earn no marks) |
| `codeql-analysis.yml` | CodeQL scan on push | static analysis for this project is SonarQube (Area 1, `tools/sonar/`); a second, non-gating scanner on every push would add a red/green signal that the merge gate does not evaluate |
| `publish.yml` | publish releases / packages from tags | needs upstream's registry credentials; a team fork must not publish upstream artefacts |
| `tag-release.yml` | tag a release on pushes to `master` | our default branch is `main`; releases are not part of the assignment; deployment is the gated `deploy` job of `pr-quality-gate.yml` |

Recorded as a deviation from upstream in `UPSTREAM.md` (review fix F5 v, 2026-11-25).
