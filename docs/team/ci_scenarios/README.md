# CI scenarios: a documented fix and a blocked pull request

**Executed on GitHub Actions on 2026-11-29** in the public repository https://github.com/tlhaasami/SQE-Project-24I-3118 (real run URLs in section 3, first-run fixes in section 6, branch protection in `branch_protection.json`, raw logs in `github_evidence/`). The patches were first created and verified locally with the same commands the workflow runs (`local_verification.txt`); the fix PR on GitHub extends the prepared fix (section 3).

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

## 3. Record of real runs (GitHub Actions, 2026-11-29)

Repository: https://github.com/tlhaasami/SQE-Project-24I-3118. Branch protection on `main` (`branch_protection.json`): required status check `merge-gate` (strict, branch must be up to date), pull request required (0 approvals, solo), **enforced for administrators**, no force pushes, no deletions. Environment `production` (protected branches only) for the `deploy` job.

| Scenario | Commit | Run URL | Result |
|---|---|---|---|
| First push of `main` (before fixes) | `0ba6925` | https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46276129798 | RED: all jobs green except `team suite recovery` (datagen hash, fix 1 in s.6) -> `merge-gate` failed |
| `main` after fix 1 | `c2a636b` | https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46277553559 | see `links.yaml` / s.6 |
| Fix PR #36, step 1 (tests only) | `42a9f91` | https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46278065580 | RED: `unit-coverage` 16 failed, 440 passed, 3 xfailed; sonarqube / mutation / team suites skipped; `merge-gate` failed (`github_evidence/run_46278065580_failed.log`) |
| Fix PR #36, step 2 (fix) | `0f12cc9` | https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46278354100 | RED (genuine regression caught by the gate): unit 100 % and Sonar, recovery, security green, but `team suite api` failed 2 tests, 1137 passed, 42 xfailed: `test_put_ep_bva[leads_update.is_converted.EP.wrong_type_string_word / wrong_type_array]`, PUT answered 400 "Must be a valid boolean." although PUT ignores `is_converted` by contract (`_atomic_when_converting` also calls `converts()` on PUT / POST). Run superseded (cancelled by the next push) (`github_evidence/run_46278354100_api_failed_summary.txt`) |
| Fix PR #36, step 3 (regression fix) | `a534477` | https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46279366301 | GREEN (all jobs); PR merged (merge commit), issue #1 closed by "Fixes #1" |
| Blocked PR #21 | `f1fdfdb` | https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46277932072 | RED: coverage 99.71 % (`access.py` 92.31 %, line 42 missed), "FAIL Required test coverage of 100% not reached", 433 passed, 7 xfailed; `merge-gate` failed; `mergeStateStatus: BLOCKED`; `gh pr merge` and `gh pr merge --admin` both refused (`github_evidence/blocked_pr21_merge_refused.txt`). Left open with an explanatory comment. |

Pull requests: fix https://github.com/tlhaasami/SQE-Project-24I-3118/pull/36, blocked https://github.com/tlhaasami/SQE-Project-24I-3118/pull/21.

**Fix PR differs from the prepared patches.** Rebased on the current `main`. Commit 1 additionally (a) requires a 400 on `is_converted` for values that are not booleans (unit + request level) and (b) removes DEF-A1-001 from `tests/team/api/a2lib.py::KNOWN_DEFECTS`: with only the prepared text fix, the 6 text-"false" API cases would XPASS (strict) and turn the API suite red, while "abc", [1], -1 and 2 would still convert the lead, so the defect could not honestly be closed. Commit 2 therefore uses DRF `BooleanField(allow_null=True)` semantics and raises a 400 for any other value. Locally before the push (throw-away container from the backend image, scratch worktree): 456 passed, 3 xfailed, 100 % statements (499) and branches (206). The unit tests did not cover PUT with an invalid flag; the generated API suite on GitHub did (step 2 RED), so commit 3 makes the wrapper treat a non-boolean flag as "no conversion" (PATCH still answers 400 inside the method) and adds a unit test (PUT with an invalid flag: 200, unchanged, no row lock); locally 458 passed, 3 xfailed, 100 % (504 statements, 206 branches).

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

Limits of this evidence: it ran on Windows + Docker Desktop with host Python 3.14.7, not on an `ubuntu-24.04` runner with Python 3.12; the health timeout was raised from 420 s to 600 s after the dry run (the fresh-database start took 259 s here). **The job ran on GitHub on 2026-11-29** (section 3 and 6: `team suite api` passed on the first run).

## 5. Review fixes (2026-11-25): all test families on each PR

* `team-suites` is a **matrix** over `api`, `e2e`, `security`, `recovery` (`scripts/team/ci_<suite>.sh`), each on its own runner with its own compose project, in parallel with `sonarqube` and `mutation`; `run_team_ci_suites.sh <suite>` first checks the explicit REQUIRED list and fails if a script is missing, an unknown suite is named or nothing ran (negative checks: `review_dryrun/run_team_ci_suites_negative.txt`).
* Local dry runs from a clean worktree under distinct projects `sqe-ci-*-dry` (ports remapped by an uncommitted override, `CI_TEARDOWN=1`, developer stack untouched): recovery exit 0 in 36 s; security 14 passed, exit 0 in 534 s; e2e 23 passed, exit 0 in 1 039 s (logs in `review_dryrun/`). Two script defects found by the first security attempts and fixed (native curl and `-o /dev/null` under `MSYS_NO_PATHCONV`; teardown run from the wrong directory) - details in `docs/team/results/area1_review_fixes.md` (F5).
* Sonar: images pinned by digest, `check_scope_metrics.py` as explicit metric gate (coverage floor 76 from the 76.4 % measured after the scope extension).
* Measured local durations for job sizing: unit job ~2 min of tests; mutation ~11.5 min mutmut + ~7 min operators + ~5 min targeted (mutation job timeout raised to 120 min for the slower 4-core runner); e2e and security dominated by image build + fresh-DB migrations (~4 min) plus 13-14 min (e2e) / 3.3 min (security) of tests; all within the 60-min matrix job timeout.

## 6. GitHub first-run fixes (2026-11-29)

The pipeline had never run on GitHub before. First run on `main`: https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46276129798 (14 min 17 s). Results: `unit-coverage`, `sonarqube` (ephemeral SonarQube container, gate + metric check), `mutation` (12.8 min), `team suite api` (7.8 min), `e2e` (6.5 min), `security` (4.2 min) all **passed on the first attempt**; only `team suite recovery` failed. No threshold, timeout or job structure had to change.

| # | Failure (run, job) | Root cause | Fix (commit) | Verified by |
|---|---|---|---|---|
| 1 | 46276129798, `team suite recovery`: "tools/datagen/out is not what openapi/leads_api.yaml generates" - every `out/*.json` differed only in `spec_sha256_16` (`7e2f91c44f930b18` on the runner vs `3a99dc88a8c3bb0a` committed) | `tools/datagen/generate.py::spec_fingerprint` hashed the raw bytes of the spec. The committed data had been generated on a Windows checkout (`core.autocrlf=true`, CRLF), the runner checks out LF. A genuine portability defect of the generator, not of the test | Normalise CRLF to LF before hashing, regenerate `tools/datagen/out` (only the hash line changes): `a559864` | run 46277553559 on `main` (`team suite recovery` passed) and the fix-PR runs |

No `continue-on-error`, `|| true`, skipped job or lowered threshold was added.
