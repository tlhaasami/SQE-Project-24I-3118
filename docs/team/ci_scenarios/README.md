# CI scenarios: a documented fix and a blocked pull request

Nothing in this folder has been pushed or run on GitHub Actions yet. The patches were created and **verified locally** with the same commands the workflow runs (results in `local_verification.txt`). Whoever executes them on GitHub must record the real run URLs in the table at the end; do not claim a pipeline ran before it did.

Workflow: `.github/workflows/pr-quality-gate.yml` (jobs `unit-coverage`, `sonarqube`, `mutation`, `team-suites` (matrix: api, e2e, security, recovery), `merge-gate`, `deploy`). The upstream workflows are disabled (`.github/workflows-upstream-disabled/README.md`). **Re-verified after the teacher-review fixes on 2026-11-25** (section 5; raw `local_verification_review.txt`); the numbers of sections 1-2 below are updated, the original ones are kept in `local_verification.txt` (before review fixes).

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
Expected (re-verified after the review fixes, 2026-11-25, `local_verification_review.txt`, both patches still apply unchanged on the new HEAD): after 0001 `7 failed, 440 passed, 3 xfailed`, exit 1 (coverage itself is 100 %: the red comes from the 7 regression tests); after 0002 `447 passed, 3 xfailed`, coverage 100 % (493 statements, 204 branches), exit 0. Before review fixes (`local_verification.txt`): after 0001 `7 failed, 248 passed, 2 xfailed`; after 0002 `255 passed, 2 xfailed`, 243 statements / 102 branches; mutation gate on the fixed head (before review fixes, old scope): mutmut 600/609 = 98.52 % (>= 98), targeted mutants 17/17, `MUTATION GATE: PASS` (raw: `fix_pr/mutation_evidence/`); not re-run on the new scope (the fix changes 4 statements of `converts()`; the parametric operators adapt to the changed line automatically, the targeted mutant CM-15 is updated by patch 0002). The Sonar job was not run on this branch locally. Then update DEF-A1-001 status to Closed with the PR link.

## 2. Pull request blocked by the gate

Patch: `blocked_pr/0001-feat-leads-any-member-may-delete-sample-leads-no-tes.patch`: a plausible feature ("anyone may delete sample leads") added to `leads/access.py::may_delete_lead` **without tests**. It changes BR-02 / FR-13 behaviour.

```bash
git checkout main && git checkout -b feat/sample-leads-deletable
git am docs/team/ci_scenarios/blocked_pr/0001-*.patch
git push -u origin feat/sample-leads-deletable
gh pr create --base main --title "Let any member delete sample leads" --body "Expected to be BLOCKED by the quality gate."
```
Expected: `unit-coverage` fails at `--cov-fail-under=100` (the new `if lead.is_sample:` line and branch are not covered: `access.py` drops below 100 %), so `sonarqube` and `mutation` are skipped (they need it) and `merge-gate` fails -> merge blocked, `deploy` never runs. Leave the PR open (or close it unmerged) as the evidence of a blocked PR. Re-verified after the review fixes (larger scope): coverage **99.71 %** (`access.py` 92.31 %, line 42 and its branch missed; 491 statements, 204 branches), "FAIL Required test coverage of 100% not reached", `433 passed, 7 xfailed`, exit 1 (`local_verification_review.txt`). Before review fixes: 99.42 % (`local_verification.txt`). The patch did not need regenerating: an untested rule still trips `--cov-fail-under=100`.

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

## 5. Review fixes (2026-11-25): all test families on each PR

* `team-suites` is a **matrix** over `api`, `e2e`, `security`, `recovery` (`scripts/team/ci_<suite>.sh`), each on its own runner with its own compose project, in parallel with `sonarqube` and `mutation`; `run_team_ci_suites.sh <suite>` first checks the explicit REQUIRED list and fails if a script is missing, an unknown suite is named or nothing ran (negative checks: `review_dryrun/run_team_ci_suites_negative.txt`).
* Local dry runs from a clean worktree under distinct projects `sqe-ci-*-dry` (ports remapped by an uncommitted override, `CI_TEARDOWN=1`, developer stack untouched): recovery exit 0 in 36 s; security 14 passed, exit 0 in 534 s; e2e 23 passed, exit 0 in 1 039 s (logs in `review_dryrun/`). Two script defects found by the first security attempts and fixed (native curl and `-o /dev/null` under `MSYS_NO_PATHCONV`; teardown run from the wrong directory) - details in `docs/team/results/area1_review_fixes.md` (F5).
* Sonar: images pinned by digest, `check_scope_metrics.py` as explicit metric gate (coverage floor 76 from the 76.4 % measured after the scope extension).
* Measured local durations for job sizing: unit job ~2 min of tests; mutation ~11.5 min mutmut + ~7 min operators + ~5 min targeted (mutation job timeout raised to 120 min for the slower 4-core runner); e2e and security dominated by image build + fresh-DB migrations (~4 min) plus 13-14 min (e2e) / 3.3 min (security) of tests; all within the 60-min matrix job timeout.
