# CI scenarios: a documented fix and a blocked pull request

Nothing in this folder has been pushed or run on GitHub Actions yet. The patches were created and **verified locally** with the same commands the workflow runs (results in `local_verification.txt`). Whoever executes them on GitHub must record the real run URLs in the table at the end; do not claim a pipeline ran before it did.

Workflow: `.github/workflows/pr-quality-gate.yml` (jobs `unit-coverage`, `sonarqube`, `mutation`, `team-suites`, `merge-gate`, `deploy`).

## 0. One-time GitHub setup (repository owner)

1. Push `main` (with this workflow) to the public GitHub repository.
2. Settings -> Branches -> Add branch protection rule (or a ruleset) for `main`:
   * Require a pull request before merging (1 approval optional for a solo project; leave 0 if you work alone, the status check still blocks).
   * **Require status checks to pass before merging**: add `merge-gate` (appears after the first run). Tick "Require branches to be up to date before merging".
   * Do not allow bypassing the above settings (untick "Allow administrators to bypass" / enable "Include administrators").
   * Block force pushes and deletions.
3. Settings -> Environments -> New environment `production`; Deployment branches: `main` only. The `deploy` job `needs: merge-gate`, so a red gate also blocks deployment.
4. Settings -> Actions -> General: allow GitHub Actions; workflow permissions "Read repository contents".

`merge-gate` is the single required check. It `needs` every other job and fails unless every result is `success` (a failed, cancelled or skipped job blocks).

## 1. Documented fix through a PR (fails before, passes after): DEF-A1-001

Defect: `docs/team/defects/DEF-A1-001.md` (PATCH with `is_converted=false` as text converts the lead).

Patches (`git format-patch` of local branch `ci-scenario/fix-def-a1-001`):
* `fix_pr/0001-test-unit-DEF-A1-001-expected-behaviour-as-normal-te.patch`: removes the two `xfail` markers and adds the text forms of true/false a form PATCH can carry, so the expected behaviour is asserted (red on the unfixed code).
* `fix_pr/0002-fix-leads-is_converted-sent-as-text-false-no-longer-.patch`: the fix in `backend/leads/updates.py` (`converts()` parses text booleans) and custom operator CM-15 updated to the changed line.

Steps:
```bash
git checkout main && git pull
git checkout -b fix/def-a1-001
git am docs/team/ci_scenarios/fix_pr/0001-*.patch
git push -u origin fix/def-a1-001
gh pr create --base main --title "Fix DEF-A1-001: is_converted='false' converts a lead" \
  --body "Step 1: regression tests only (expected RED). Defect: docs/team/defects/DEF-A1-001.md"
# wait: unit-coverage FAILS (7 tests), merge-gate FAILS -> merge button blocked. Screenshot + run URL.
git am docs/team/ci_scenarios/fix_pr/0002-*.patch
git push
# wait: all jobs GREEN, merge-gate passes -> merge. Screenshot + run URL.
```
Expected (verified locally 2026-11-25, `local_verification.txt`): after 0001 `7 failed, 248 passed, 2 xfailed`, exit 1; after 0002 `255 passed, 2 xfailed`, coverage 100 % (243 statements, 102 branches), exit 0; mutation gate on the fixed head: mutmut 600/609 = 98.52 % (>= 98), custom operators 17/17, `MUTATION GATE: PASS` (raw: `fix_pr/mutation_evidence/`). The Sonar job was not run on this branch locally. Then update DEF-A1-001 status to Closed with the PR link.

## 2. Pull request blocked by the gate

Patch: `blocked_pr/0001-feat-leads-any-member-may-delete-sample-leads-no-tes.patch`: a plausible feature ("anyone may delete sample leads") added to `leads/access.py::may_delete_lead` **without tests**. It changes BR-02 / FR-13 behaviour.

```bash
git checkout main && git checkout -b feat/sample-leads-deletable
git am docs/team/ci_scenarios/blocked_pr/0001-*.patch
git push -u origin feat/sample-leads-deletable
gh pr create --base main --title "Let any member delete sample leads" --body "Expected to be BLOCKED by the quality gate."
```
Expected: `unit-coverage` fails at `--cov-fail-under=100` (the new `if lead.is_sample:` line and branch are not covered: `access.py` drops below 100 %), so `sonarqube` and `mutation` are skipped (they need it) and `merge-gate` fails -> merge blocked, `deploy` never runs. Leave the PR open (or close it unmerged) as the evidence of a blocked PR. Verified locally: coverage 99.42 % (`access.py` 92.31 %, line 42 and its branch missed), "FAIL Required test coverage of 100% not reached", exit 1; see `local_verification.txt`.

## 3. Record of real runs (fill in after executing on GitHub)

| Scenario | Commit | Run URL | Result | Screenshot |
|---|---|---|---|---|
| Fix PR, step 1 (tests only) | | | | |
| Fix PR, step 2 (fix) | | | | |
| Blocked PR | | | | |

## 4. `team-suites` job: stack start fixed and dry-run locally (2026-11-25)

Before: `scripts/team/ci_api.sh` assumed a running stack, but the job never started one, and its health loop fell through on timeout, so the first PR run would have failed in `seed_team_data.sh` (pending step H2 of `docs/team/mgmt/08_test_completion_report.md`).

Fix (commit "ci(team-suites): ..."): `ci_api.sh` now (1) starts `db redis backend` with `--build` under its own compose project `sqe-ci` (base file + `docker-compose.override.yml`), (2) waits for `/healthz/` and **exits 1 after 600 s** (prints `compose ps` and the backend log tail first), (3) validates the spec, (4) seeds the empty database with `seed_team_data.sh` (which now honours `TEAM_COMPOSE` / `A2_API` and also fails after 180 s), (5) regenerates the EP/BVA data + generator unit tests, (6) runs the **full** API suite, (7) writes the report. The job gets `actions/setup-python` (3.12) and uploads the junit/report as the `team-suites-results` artifact. No `continue-on-error`, no `|| true` (the trap that prints diagnostics uses `set +e` only after the failure and re-exits with the original code).

Full suite rather than a subset: the brief requires all tests on every PR; the job runs in parallel with `sonarqube` and `mutation`, and the measured time (below) fits the 60-minute job timeout. A subset would leave the generated EP/BVA cases unguarded, which are exactly the cases a changed spec breaks in the live task.

Checks:

| Check | Result | Evidence |
|---|---|---|
| actionlint 1.7.12 on the workflow | 0 errors | `docs/team/results/area1_raw/actionlint_after_ci_fix.txt` |
| shellcheck 0.11.0 `-S warning` on `ci_api.sh`, `seed_team_data.sh`, `run_team_ci_suites.sh` | clean | same file |
| `fix_pr/0001`, `0002` (after 0001) and `blocked_pr/0001` still apply (`git apply --check`) | yes | (the CI change touches no file the patches touch) |
| **Local dry run of `ci_api.sh` from a clean checkout** (git worktree of `9c0ac49`, compose project `sqe-ci-dry`, no host ports except the API on 18100, `CI_TEARDOWN=1`; the developer stack was not touched) | image built, backend healthy after 259 s on a fresh database, seed OK, spec valid, 56 generator tests passed, **863 API tests: 836 passed, 27 xfailed, 0 failed in 539.6 s**, exit 0, project torn down | `ci_api_dryrun_log.txt`, `ci_api_dryrun_junit.xml`, `ci_api_dryrun_report.md` |

Dry-run command (Git Bash, from a worktree; `ci-dryrun.override.yml` only remapped ports with `ports: !reset []` / `!override ["18100:8000"]` and was not committed):

```bash
CI_PROJECT=sqe-ci-dry CI_COMPOSE_FILES="docker-compose.yml docker-compose.override.yml ci-dryrun.override.yml"   A2_API=http://localhost:18100 CI_TEARDOWN=1 bash scripts/team/ci_api.sh
```

Limits of this evidence: it ran on Windows + Docker Desktop with host Python 3.14.7, not on an `ubuntu-24.04` runner with Python 3.12; the health timeout was raised from 420 s to 600 s after the dry run (the fresh-database start took 259 s here). **The job has not run on GitHub yet (PENDING, H3).**
