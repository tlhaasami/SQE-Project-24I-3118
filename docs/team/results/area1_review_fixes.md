# Area 1: teacher-review findings F1-F5 and how they were fixed

Date: 2026-11-25. Every number below comes from a real run on this machine (Windows 11 + Docker Desktop; backend image Python 3.12.16 / Django 6.1.2); raw outputs are listed per finding. The values before the fixes are kept, labelled, in `area1_raw/review_fixes/before_review_fixes/` and in the "before" columns. Nothing was pushed or run on GitHub Actions.

## Summary of numbers

| | Before review fixes | After review fixes |
|---|---|---|
| Unit scope | 7 files: 239 statements / 100 branches | **8 files: 489 statements / 202 branches** (+ `HasOrgContext`, + the W1/W2 write path of `lead_views.py`) |
| Statement / branch coverage | 100 % / 100 % | **100.00 % / 100.00 %** |
| Unit tests | 241 passed, 6 xfailed | **433 passed, 7 xfailed** (strict xfails: DEF-A1-001 x4, DEF-A1-002 x2, **DEF-A1-004** x1) |
| MCC / MC/DC | `has_lead_access` 16 rows (not on the W1/W2 path), `may_delete_lead` 8, `is_org_admin` 5 | **P conversion precondition 16 rows + 4 pairs; V visibility/delete 32 rows x (PATCH, DELETE) + 5 + 3 pairs; 3 SQL short-circuit checks** (95 passed + 1 xfail) + the old tables as secondary |
| CC hand calculation | `validate_status`: 4 = Sonar 4 | + **`LeadDetailView.patch`: 45 nodes, 66 edges, 22 predicates, V(G) = 23; SonarQube 22** (cognitive 44) |
| mutmut | 596/605 = 98.51 % (old scope; 9 survivors "equivalent", 6 wrongly) | **review_before 1347/1506 = 89.44 % -> review_after 1483/1506 = 98.47 %** (23 survivors, each argued equivalent) |
| Custom mutation | 17 single-site "operators" 17/17 | **17/17 targeted mutants + 5 parametric AST operators: 106/109 -> 108/109 = 99.08 %** |
| Mutation gate | mutmut >= 98, custom 100 | **mutmut >= 98, targeted 100, operators >= 99** (`gate_review_after.txt`: PASS; `gate_review_before.txt`: FAIL) |
| Sonar scope project | 734 ncloc, cov 86.2 %, gate OK, floor 85 | **1 685 ncloc, cov 76.4 %, 0 bugs / 0 vulns / 0 hotspots, ratings A, dup 1.6 %, gate OK, explicit metric check PASS, floor 76** |
| Team suites on each PR | API only (`ci_api.sh`), "none found" = pass | **api, e2e, security, recovery** as a parallel matrix; missing or zero suites fail |
| Defects | DEF-A1-001..003 | + **DEF-A1-004** (Major): PUT `status=converted` with `email: ""` converts without e-mail / contact |

## F1: the unit 100 % target excluded server-side W2 rules

**Finding.** The re-convert guard (`lead_views.py:1025-1038`), the e-mail-required-for-conversion refusal (1047-1064), `_conversion_refused` (98-116), the delete 403 rule (1168-1182) and `HasOrgContext` (FR-02) were outside the measured scope; the README coverage command used a second config (`tests/team/.coveragerc`) that did not reproduce the gate.

**Changes.**
* `tests/team/unit/coverage_scope.cfg` is now the **single source of truth**: include list + `lead_views.py`; `exclude_also` removes only out-of-scope blocks (read side of the views, comment upload, schema serializers, non-W1/W2 permissions). The whole relevant view methods are in scope: `_atomic_when_converting`, `_conversion_refused`, `LeadListView.post`, `LeadDetailView.get_object / put / patch / delete`, and `HasOrgContext`. `tests/team/.coveragerc` was removed (`git rm`).
* `docs/team/00_system_and_scope.md` section 7 lists the 8 rows of the scope explicitly; `docs/team/README_TEAM.md` documents the command `pytest unit -p no:randomly --cov --cov-config=unit/coverage_scope.cfg ... --cov-fail-under=100`, which is the same as the CI job and reproduces 100 %. `scripts/team/run_all_area1.sh` uses the same file; its whole-file transparency report is now produced from the same coverage data (`coverage report --rcfile=/dev/null --include=...`), not from a second config.
* New `tests/team/unit/test_w1_w2_views.py` (56 tests): DRF `APIClient` with a real JWT through middleware, `HasOrgContext`, view, serializer and services, plus `APIRequestFactory` / plain request objects for the `HasOrgContext` decision table H1-H6; in-memory SQLite. Test doubles only for the Celery task (spy) and for the race-only `IntegrityError` branch.
* `area1_uncovered_justification.md` rewritten: nothing in scope uncovered; race-only branches named with their test doubles.

**Evidence.** `docs/team/results/area1_coverage_scope_term.txt` (489 / 202 / 100.00 %), `area1_pytest_full.txt` (433 passed, 7 xfailed), `area1_coverage_scope.xml`, `area1_htmlcov/`, `area1_junit.xml`, `area1_req_trace.csv`, `area1_coverage_wholefile_term.txt` (whole files: 796 / 270, 76 %, misses = the excluded blocks), `area1_raw/review_fixes/pytest_unit_after.txt`.

## F2: the critical module was not on the W1/W2 request path

**Finding.** `has_lead_access` is used only by a serializer; the views decide with `visible_leads_qs` and the conversion guards.

**Changes.** `docs/team/mcc/mcc_tables.md` rewritten. Re-reading the code: `has_lead_access`'s only caller is `LeadKanbanCardSerializer.get_can_move` (kanban drag flag). The two real decisions:
* **P (conversion precondition, `LeadDetailView.patch`)**: accept = ¬K ∧ E ∧ (¬M ∨ X) with K already converted, E e-mail after the save non-blank, M a same-named account exists, X the caller may open it (`has_account_access`). 16 MCC rows, 5 short-circuit-feasible evaluated vectors **measured** with call-counting spies on `conversion_refusal` and `has_account_access`, MC/DC pairs K P05/P13, E P05/P01, M P05/P07, X P08/P07 (minimal set 5 = N+1).
* **V (visibility as the views use it, `get_object` -> `visible_leads_qs`)**: V = O ∧ (A ∨ B ∨ C ∨ D) (O lead in caller's org, A ADMIN, B superuser, C creator, D assignee), with DELETE = 404 / 200 iff A ∨ B ∨ C / 403. 32 MCC rows, each run as PATCH and as DELETE (all constructible: multi-org user for O=F∧C=T, deliberately inconsistent assignee for O=F∧D=T); 12 evaluated vectors proved by inspecting the SQL `WHERE` clause; MC/DC pairs O/A/B/C/D and delete pairs A/B/C.
* `has_lead_access`, `may_delete_lead` (used by `delete` and the merge view), `is_org_admin`, `HasOrgContext` kept as secondary decisions with where they are used.
* The MCC of P through PUT found **DEF-A1-004** (`docs/team/defects/DEF-A1-004.md`, strict xfail, raw `area1_raw/review_fixes/def_a1_004_repro.txt`).

**Evidence.** `tests/team/unit/test_w2_mcc_request_path.py` (95 passed, 1 xfailed), `docs/team/mcc/mcc_tables.md`, `area1_pytest_full.txt`.

## F3: a second, bigger hand-calculated cyclomatic complexity

**Changes.** `area1_cc_handcalc.md` section 5: `LeadDetailView.patch` (lead_views.py:994-1152), 22 predicates listed by line (16 `if`, 3 short-circuit `or`, 2 conditional expressions, 1 `try/except` edge), node table N1-N45 with every out-edge, mermaid CFG, V(G) = E − N + 2P = 66 − 45 + 2 = **23** = π + 1 = regions, and the 23 basis paths (baseline + one flip per predicate) mapped to tests. SonarQube was re-obtained (container started with `docker compose -f docker-compose.sonar.yml -p area1-sonar up -d`, stopped afterwards): **cyclomatic 22, cognitive 44**. The difference of exactly 1 is the `except` edge, which SonarPython's cyclomatic metric does not count (21 counted predicates + 1 = 22). `validate_status` re-measured: still 4.

**Evidence.** `area1_raw/sonar/cc_probe_issues.json`, `area1_sonar_function_complexity.md`, `area1_raw/sonar/run_sonar_console_review.txt`.

## F4: mutation analysis re-opened

**Changes.**
* Section 3 of `area1_mutation_analysis.md` corrected inline: #2 (exception type observable), #21/#25 (duplicate-UUID technique), #23/#27 (cross-org data as #16), #34 (lost update, killed by a deterministic interleaving: the `has_contact_access` call between load and save is used to write the row "concurrently") are **not** equivalent and are killed (`tests/team/unit/test_mutation_review_killers.py`, 4 tests).
* mutmut re-run on the **new scope** incl. the view methods. mutmut 3.8.1 skips decorated functions, so `tools/mutation/lift_decorators.py` re-applies the decorators of `post/put/patch/delete` at module end in the throw-away workspace (behaviour-preserving). `run_mutmut.sh` / `mutmut_setup.cfg` patterns extended.
* **5 parametric custom operators** in `tools/mutation/rule_operators.py` (AST, every matching site, 109 mutants): BoundaryFlip, CaseSensitivity, RoleCondition, StatusTerminalRule, RefusalGuardDrop (incl. EmailRuleDrop). Per operator after: 10/10, 5/5, 39/39, 35/35, 19/20. The 17 old ones are kept and called **targeted mutants** (17/17).
* All 159 survivors of review_before classified (23 equivalent with arguments, 59 missing test, 77 weak assertion); the 136 killable ones killed by `tests/team/unit/test_mutation_view_killers.py` (37 tests) - review_after leaves exactly the 23 equivalent ones.
* Thresholds re-justified (section 6.6): `MUTATION_MIN = 98` (floor of 98.47 %, explicitly not a ceiling), `OPERATORS_MIN = 99` (108/109, no new operator survivor tolerated), targeted 100 %. `check_score.py` gained `--operators/--operators-min`; the CI `mutation` job runs all three.

**Evidence.** `area1_raw/mutation/mutmut_review_{before,after}_{results.txt,survivors.diff,cicd_stats.json}`, `.log`, `operators_review_{before,after}.{json,txt}`, `custom_review_after.{json,txt}`, `gate_review_{before,after}.txt`; analysis `area1_mutation_analysis.md` section 6.

## F5: CI

| Item | Change | Evidence |
|---|---|---|
| (i) all test families per PR | `scripts/team/ci_e2e.sh` (db+redis+backend+frontend, seed, full Playwright e2e suite), `ci_security.sh` (same stack, access matrix + session controls via Playwright, no ZAP in CI: ZAP stays the separate evidence run), `ci_recovery.sh` (recovery test-double suite in a one-off backend container + datagen regeneration diff + generator tests); shared `lib_ci_stack.sh`: distinct compose project per suite (`sqe-ci-e2e`, `sqe-ci-sec`, `sqe-ci-rec`; API keeps `sqe-ci`), health timeout and suite timeout (`timeout`) exit 1, no `|| true`; token helpers (`global-setup.ts` x2, `magic_link_token.sh`) follow `TEAM_COMPOSE`. Workflow: `team-suites` is a matrix over the 4 suites (parallel, `fail-fast: false`), in parallel with `sonarqube` and `mutation` | local dry runs below |
| (ii) required suites | `run_team_ci_suites.sh` has an explicit `REQUIRED=(api e2e security recovery)`; fails when a required script is missing, an unknown suite is named, or none ran | `ci_scenarios/review_dryrun/run_team_ci_suites_negative.txt` (both negative cases exit 1) |
| (iii) pins | SonarQube `sonarqube@sha256:7b2296713a92...` (Community Build 26.11.0.134175, read from `SONAR_VERSION` of the image), scanner `sonarsource/sonar-scanner-cli@sha256:8bb84373f003...` (SonarScanner CLI 8.5.0.16571); actionlint / shellcheck images by digest in `run_all_area1.sh`; workflow `PYTHON_VERSION: 3.12.16`, `NODE_VERSION: 24.18.1` | `docker-compose.sonar.yml`, `tools/sonar/run_sonar.sh`, workflow |
| (iv) Sonar new-code weakness | documented honestly (`area1_sonar_analysis.md` s.5): the ephemeral CI server makes every analysis a first analysis, so the gate's new-code conditions are not applied in CI. Compensating control `tools/sonar/check_scope_metrics.py` (run by `run_sonar.sh`) reads the scope measures from the API and fails unless bugs = vulns = hotspots = 0, ratings A, dup <= 3 %, coverage >= `SCOPE_COVERAGE_MIN`. Floor from evidence: measured 76.4 % (whole files incl. the out-of-scope read side of `lead_views.py`) -> **76** | `area1_raw/sonar/run_sonar_console_review_gate76.txt`, `scope_metrics_check.json` (PASS) |
| (v) upstream workflows | `tests.yml`, `codeql-analysis.yml`, `publish.yml`, `tag-release.yml` moved with `git mv` to `.github/workflows-upstream-disabled/` + README (why: `|| true` escape hatches, CI pushes, upstream publishing); deviation recorded in `UPSTREAM.md` | (the rename itself was swept into the concurrent commit `82f2c06` of another workstream because it was already staged; content unchanged) |
| (vi) logs | `tests/team/server.log` and `tests/team/security_audit.log` were already untracked (`git ls-files` empty, never in history); they are now listed explicitly in `.gitignore` together with `tests/team/.coverage` | `.gitignore` |
| (vii) validation | actionlint 1.7.12: 0 errors; shellcheck 0.11.0 `-S warning` on all changed / CI scripts: clean (4 warnings fixed, two of them in our older scripts) | `area1_raw/review_fixes/actionlint_shellcheck.txt` |

**Local dry runs** (git worktree of commit `e374615`, distinct compose projects `sqe-ci-*-dry`, ports remapped by an uncommitted override (`ports: !reset []`, API 18100, UI 15181), `CI_TEARDOWN=1`; the developer stack `repo` was never touched or restarted):

| Suite | Result | Wall time | Raw |
|---|---|---|---|
| recovery | 4 passed + 1 xfailed (DEF-A3B-004), regenerated data identical to `tools/datagen/out/`, 60 generator tests passed, exit 0 | 36 s | `docs/team/ci_scenarios/review_dryrun/ci_recovery_dry.log` |
| security | backend healthy after 230 s (fresh DB, migrations), frontend after 68 s, **14 passed** (AC-01..AC-12, SC-01..05), exit 0 | 534 s | `review_dryrun/ci_security_dry3.log` |
| e2e | backend healthy after 237 s, frontend after 68 s, **23 passed** in 11.3 min (incl. the 2 `test.fail` reproductions of open DEF-A3A-004, reported as expected failures), compose project torn down, exit 0 | 1 039 s | `review_dryrun/ci_e2e_dry.log` |
| api | not re-run here: `ci_api.sh` is unchanged and owned by Area 2 (its own dry run: 863 tests, 539.6 s, `ci_api_dryrun_log.txt`); it is in the REQUIRED list and the matrix | | |

Two script defects found and fixed by the dry runs (kept in the logs): (1) with `MSYS_NO_PATHCONV=1` a native `curl.exe` cannot write to `-o /dev/null`, so the health wait timed out although the backend answered 200 (`ci_security_dry.log`, `ci_security_dry2.log`: the timeout path itself worked: exit 1 after 600 s with diagnostics); the probe now redirects in the shell. (2) the EXIT trap ran `compose down` from `tests/team/<suite>` after the suite's `cd`, so the teardown silently missed the repo-relative compose files; the trap now returns to the repo root first. Also `ci_recovery.sh` writes its regeneration temp dir inside the checkout (Windows Python cannot resolve Git-Bash `/tmp`).

**CI scenarios re-verified after the scope change** (`docs/team/ci_scenarios/local_verification_review.txt`): fix PR step 1 (`0001-test-unit-DEF-A1-001-expected-behaviour-as-normal-te.patch`) **7 failed, 440 passed, 3 xfailed, exit 1**; step 2 (`0002-fix-leads-is_converted-sent-as-text-false-no-longer-.patch`) **447 passed, 3 xfailed, 100 % (493 / 204), exit 0**; blocked PR **99.71 %, `access.py` 92.31 %, "FAIL Required test coverage of 100% not reached", exit 1**. Patches apply unchanged; no regeneration was needed. `DEF-A1-001.md` now names the real patch files (verified with `ls`).

## Files changed (Area 1 review fixes)

Tests: `tests/team/unit/coverage_scope.cfg`, `test_w1_w2_views.py`, `test_w2_mcc_request_path.py`, `test_mutation_review_killers.py`, `test_mutation_view_killers.py`; removed `tests/team/.coveragerc`. Tools: `tools/mutation/{rule_operators.py, lift_decorators.py, run_operators.sh, run_mutmut.sh, mutmut_setup.cfg, check_score.py}`, `tools/sonar/{check_scope_metrics.py, run_sonar.sh}`. CI: `.github/workflows/pr-quality-gate.yml`, `.github/workflows-upstream-disabled/`, `scripts/team/{lib_ci_stack.sh, ci_e2e.sh, ci_security.sh, ci_recovery.sh, run_team_ci_suites.sh, magic_link_token.sh, run_all_area1.sh}`, `tests/team/{e2e,security}/global-setup.ts`, `docker-compose.sonar.yml`, `.gitignore`, `UPSTREAM.md`. Docs: `docs/team/00_system_and_scope.md` (s.7), `README_TEAM.md`, `mcc/mcc_tables.md`, `results/area1_{summary, mutation_analysis, cc_handcalc, sonar_analysis, uncovered_justification, review_fixes}.md`, `defects/DEF-A1-001.md`, `defects/DEF-A1-004.md`, `ci_scenarios/README.md`, `effort_log.csv` (rows `A1fix`).

## Not done / limits

* Nothing ran on GitHub Actions (no push, as instructed); runner times are local measurements on Windows + Docker Desktop.
* The mutation gate was not re-run on the fix-PR head with the new scope (the unit gate was); the old-scope evidence remains in `fix_pr/mutation_evidence/`.
* A real PostgreSQL concurrency test of the conversion lock and of the lost-update case remains an integration-level item; the unit tests pin the decisions deterministically.
* Commit hygiene: three of these changes were committed by a concurrent workstream that staged shared files: the `git mv` of the upstream workflows (in `82f2c06`) and the edits of `docs/team/00_system_and_scope.md` s.7 and `docs/team/defects/DEF-A1-001.md` (in `f6a7ec0`). Their content is exactly as described here.
* `ci_api.sh` was not re-dry-run (unchanged, Area 2's file, Area 2 was editing `tests/team/api` concurrently).
