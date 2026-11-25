# Area 1 summary: static analysis, white-box unit testing, mutation, CI

> **Final numbers after the teacher-review fixes (F1-F5, 2026-11-25)** - details, before/after and evidence paths: `area1_review_fixes.md`.
>
> | | Before review fixes | **After** |
> |---|---|---|
> | Unit scope | 7 files, 239 stmts / 100 branches | **8 files (+ W1/W2 view methods, HasOrgContext), 489 stmts / 202 branches** |
> | Statement / branch coverage | 100 % / 100 % | **100.00 % / 100.00 %** (single config `unit/coverage_scope.cfg`) |
> | Unit tests | 241 passed, 6 xfailed | **433 passed, 7 xfailed** (new strict xfail: DEF-A1-004) |
> | MCC | `has_lead_access` (not on the W1/W2 path) | **conversion precondition P (16 rows) + visibility/delete V (32 rows x PATCH/DELETE) on the real request path**; `has_lead_access`/`may_delete_lead` secondary |
> | CC hand calc | `validate_status` 4 = Sonar 4 | + **`LeadDetailView.patch`: hand 23 (45 nodes, 66 edges, 22 predicates) vs Sonar 22** (Sonar does not count `except`) |
> | mutmut | 596/605 = 98.51 % (old scope) | **1483/1506 = 98.47 %** (new scope; 89.44 % before the new killers; 23 survivors, all argued equivalent) |
> | Custom mutation | 17 single-site "operators" | **17/17 targeted mutants + 5 parametric AST operators: 108/109 = 99.08 %** (1 equivalent) |
> | Gates | mutmut >= 98, custom 100, Sonar cov >= 85 | **mutmut >= 98, targeted 100, operators >= 99, Sonar gate OK + explicit metric check, Sonar cov >= 76** (76.4 % measured) |
> | CI suites per PR | API only | **api, e2e, security, recovery** (parallel matrix, explicit REQUIRED list) |

Owner: Area 1. The sections below are the original summary (**before review fixes**) unless marked; all numbers come from real runs on 2026-11-24/25 (Windows 11 host, Docker Desktop; Python 3.12.16 / Django 6.1.2 in the backend image). Raw outputs are listed in section 8. Nothing has been run on GitHub Actions yet (no push); see section 6.

## 1. White-box unit tests (pytest + coverage.py, branch = True)

Scope: the business-logic module of `docs/team/00_system_and_scope.md` s.7 (`workflow.py`, `access.py`, `LeadCreateSerializer`, `source_rules.py`, `updates.py`, `services.py`, `is_org_admin`). Tests: `tests/team/unit/` (8 files), in-memory SQLite test DB, run inside the backend container.

| File | Stmts | Miss | Branches | Partial | Cover |
|---|---|---|---|---|---|
| common/permissions.py (`is_org_admin`) | 8 | 0 | 4 | 0 | 100 % |
| leads/access.py | 16 | 0 | 6 | 0 | 100 % |
| leads/serializer.py (`LeadCreateSerializer`) | 57 | 0 | 18 | 0 | 100 % |
| leads/services.py | 80 | 0 | 36 | 0 | 100 % |
| leads/source_rules.py | 18 | 0 | 12 | 0 | 100 % |
| leads/updates.py | 57 | 0 | 24 | 0 | 100 % |
| leads/workflow.py | 3 | 0 | 0 | 0 | 100 % |
| **Total** | **239** | **0** | **100** | **0** | **100 % statement and branch** |

Run: **241 passed, 6 xfailed** (strict xfails = the two open defects DEF-A1-001 ×4 and DEF-A1-002 ×2), 63 s. `--cov-fail-under=100` passes. Same suite with the shared whole-file config (no scope exclusions): 86.21 %, all misses in out-of-scope classes (`area1_uncovered_justification.md`: nothing in scope is uncovered, no pragmas).

Techniques and requirement coverage (from the `req`/`technique` markers, `area1_req_trace.csv`, 247 executed cases):

| Technique | Cases | Where |
|---|---|---|
| Equivalence partitioning (one invalid value per test) | 84 | numeric/email/status/source classes, `is_org_admin` flag classes, update payloads |
| 3-point BVA | 14 | probability {-1,0,1,99,100,101}; amount {-0.01,0.00,0.01, 9999999999.98, 9999999999.99, 10000000000.00}; update {-1,101} |
| Decision tables | 75 | `validate_status` (R1-R4), `validate_email` (E1-E5), `__init__` (I1-I4), `check_source` (S01-S15), `converts` (C1-C8), conversion refusal (R1-R4), opportunity creation (O1-O6), existing contact (X1-X3), `create()` currency |
| State transition | 32 | all 25 (from, to) status pairs: 20 allowed incl. 4 → converted, 5 disallowed out of `converted` (the only state with disallowed transitions), + `update_lead` transitions |
| MCC / MC/DC | 33 + 4 | section 2 |

| Req | BR-01 | BR-02 | BR-03 | BR-04 | FR-01 | FR-03 | FR-04 | FR-05 | FR-06 | FR-07 | FR-08 | FR-09 | FR-10 | FR-11 | FR-12 | FR-13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Unit cases | 23 | 53 | 60 | 10 | 7 | 17 | 21 | 10 | 15 | 37 | 45 | 11 | 66 | 7 | 16 | 8 |

(FR-02, the 403 without token, is HTTP-level and covered by Area 2.)

## 2. Critical module: MCC and MC/DC (before review fixes: `leads.access`; re-anchored on the W2 request path, see `docs/team/mcc/mcc_tables.md`)

| Decision | Conditions | MCC rows (all executed) | Distinct evaluated vectors (short-circuit) | Minimal MC/DC set |
|---|---|---|---|---|
| `has_lead_access` = A ∨ B ∨ C ∨ D | A role ADMIN, B superuser `is True`, C creator, D assignee | 16 (M01-M16) | 5 | {M01, M02, M03, M05, M09} (pairs A: M01/M09, B: M01/M05, C: M01/M03, D: M01/M02) |
| `may_delete_lead` = A ∨ B ∨ C | A, B, C (D shown irrelevant) | 8 (D1-D8) | 4 | {D1, D2, D3, D5} |
| `is_org_admin` = ¬P ∧ (A ∨ B) | P profile None, A, B | 5 feasible (I1-I5; 3 infeasible: no profile) | 4 | {I1, I2, I3, I4} |

Short-circuiting proven by query counting (D is the only condition that runs SQL: 0 queries when A, B or C is true, 1 when all are false). Each MCC row also checks `visible_leads_qs` gives the same answer. Tables: `docs/team/mcc/mcc_tables.md`. All pass; mutmut left **0 survivors** in `access.py`.

## 3. Cyclomatic complexity: `LeadCreateSerializer.validate_status` (serializer.py:210-250)

| | Value |
|---|---|
| CFG | 8 nodes, 10 edges, 1 component, 3 predicates |
| Hand V(G) = E − N + 2P = π + 1 = regions | 10 − 8 + 2 = **4** = 3 + 1 = 4 regions |
| SonarQube 26.11 cyclomatic (S1541 probe) | **4** (equal) |
| SonarQube cognitive (S3776 probe) | **3** (no +1 for the function, no nesting) |

Details, CFG (mermaid + ASCII), basis paths: `area1_cc_handcalc.md`.

## 4. SonarQube (Community Build 26.11.0.134175, Docker)

| Metric | Whole backend | Business-logic scope |
|---|---|---|
| ncloc | 69 904 | 734 |
| Cyclomatic / cognitive complexity | 10 550 / 9 837 | 131 / 114 |
| Duplication | 1.5 % | 0.0 % |
| Code smells / bugs / vulnerabilities | 18 / 18 / 160 | 1 (test code) / 0 / 0 |
| Security hotspots | 0 (deprecated in 26.x, reported as vulnerabilities) | 0 |
| Coverage (our unit suite) | 31.1 % | 86.2 % (whole files; 100 % on the scope per coverage.py) |
| Technical debt | 250 min (ratio 0.0 %) | 10 min |
| Ratings maint. / reliability / security | A / C / D | A / A / A |
| Quality gate | OK (Sonar way) | **OK** ("Area1 Leads Gate", 8 conditions evaluated) |

Triage of the backend's 160 vulnerabilities: 153 pseudo-random in seed/demo code (false positives), certificate-validation CRITICAL false positive (`ssl.create_default_context()`), SHA-1 required by AWS SNS v1 (accepted), **DB password default `"postgres"` in settings (real config risk)**, plus 4 for security review. None in Leads. Full analysis and gate justification: `area1_sonar_analysis.md`; metrics JSON: `area1_sonar_metrics.json`; screenshots: `area1_raw/sonar/screenshots/`.

## 5. Mutation testing (before review fixes: mutmut 3.8.1 in Linux container + 17 targeted mutants; after: see banner and `area1_mutation_analysis.md` s.6)

| Run | Mutants run | Killed | Survived | Score | Custom operators |
|---|---|---|---|---|---|
| Before | 605 | 532 | 73 | **87.93 %** | 17/17 killed |
| After (+20 tests in `test_mutation_survivor_killers.py`) | 605 | 596 | 9 | **98.51 %** | 17/17 killed |
| After, excluding 9 argued-equivalent | 596 | 596 | 0 | 100 % | |
| Fix-PR head (DEF-A1-001 fixed, local check) | 609 | 600 | 9 | 98.52 % | 17/17 |

73 survivors classified: 9 equivalent, 27 missing test, 37 weak assertion; all 64 killable ones killed (`area1_mutation_analysis.md`). Custom operators encode BR faults (probability bound 100→101 / 0→-1, amount floor removed, `converted` not terminal, `closed` terminal, guard on target instead of source state, Profile/User id confusion, admin AND creator, assignee may delete, truthy superuser, e-mail-required disabled, case-sensitive / cross-org / self-colliding uniqueness, `is_converted` ignored, case-sensitive refusal, legacy aliases dropped).

## 6. CI quality gate (`.github/workflows/pr-quality-gate.yml`, actionlint 1.7.12: 0 errors)

| Job | What it runs | Blocks when | Threshold justification |
|---|---|---|---|
| `unit-coverage` | pytest unit suite, `--cov-config=unit/coverage_scope.cfg --cov-fail-under=100` | any test fails or statement/branch coverage < 100 % on the scope | brief requires 100 %; measured 100 % with no exclusions inside scope |
| `sonarqube` (needs unit) | ephemeral SonarQube container in the job + `tools/sonar/run_sonar.sh` (no secrets) | "Area1 Leads Gate" status ≠ OK | after the review fixes: "Area1 Leads Gate" + `check_scope_metrics.py` (0 bugs/vulns/hotspots, ratings A, dup <= 3 %, coverage >= 76: measured 76.4 % on whole files of the 8-file scope); before the review fixes: coverage 86.2 % on 7 files → floor 85 % |
| `mutation` (needs unit) | mutmut on in-scope functions + targeted mutants + rule operators + `check_score.py` | mutmut score < 98 %, any targeted mutant not killed / errored, or rule operators < 99 % | after the review fixes: measured 98.47 % (1483/1506), 17/17, 99.08 % (108/109), floors of the measured values (`area1_mutation_analysis.md` s.6.6); before: 98.51 % on the old scope |
| `team-suites` (needs unit; after review: matrix api / e2e / security / recovery, explicit REQUIRED list) | every `scripts/team/ci_*.sh` of the other areas (`run_team_ci_suites.sh`) | any suite script fails, a required script is missing, or none ran | owned by the respective areas; present: `scripts/team/ci_api.sh` (Area 2). Since 2026-11-25 (packaging) the script starts its own stack (project `sqe-ci`), fails on a health timeout and runs the full API suite; local dry run passed, see `docs/team/ci_scenarios/README.md` s.4 |
| `merge-gate` | `needs` all four, fails unless every result is `success` | anything failed / cancelled / skipped | single required status check for branch protection |
| `deploy` | only on push to `main`, `needs: merge-gate`, environment `production` | gate red | blocked deployment |

No `continue-on-error`, no `|| true`. Branch protection to configure: require PR + status check `merge-gate`, include administrators, block force-push (`docs/team/ci_scenarios/README.md`).

Prepared, verified locally, **not yet executed on GitHub** (the human runs them and records URLs):
* Documented fix PR (DEF-A1-001): commit 1 tests only → unit job red (**7 failed**, exit 1); commit 2 fix → **255 passed**, coverage 100 %, mutation gate PASS 98.52 %.
* Blocked PR: untested "any member may delete sample leads" in `may_delete_lead` → coverage **99.42 %** (`access.py` 92.31 %), `--cov-fail-under=100` fails, exit 1 → merge-gate red.

## 7. Defects found by Area 1

| Id | Title | Severity / priority | Status |
|---|---|---|---|
| DEF-A1-001 | PATCH with `is_converted=false` (form text) converts the lead | Major / High | Open, fix prepared in `ci_scenarios/fix_pr` |
| DEF-A1-002 | Blank or null `status` accepted on create (FR-06) | Minor / Low | Open, deferred (spec decision) |
| DEF-A1-003 | Lead probability 0 % becomes 25 % on the converted deal | Minor / Medium | Open, deferred to product owner |
| DEF-A1-004 (review fixes) | PUT `status=converted` with blank e-mail converts the lead without e-mail / contact | Major / Medium | Open, strict xfail |

Observations (not logged as defects): Sonar `python:S2068` default DB password, `S8786` super-linear regexes in inbound e-mail parsing (outside Leads; for the security area).

## 8. Evidence files

* Tests: `tests/team/unit/` (`conftest.py`, `test_br02_access_mcc.py`, `test_br03_status_state_machine.py`, `test_br01_br04_create_serializer.py`, `test_fr07_source_rules.py`, `test_fr08_fr09_updates.py`, `test_fr10_fr11_services.py`, `test_def_a1_001_is_converted_text.py`, `test_mutation_survivor_killers.py`), coverage config `tests/team/unit/coverage_scope.cfg`
* Coverage: `docs/team/results/area1_pytest_full.txt`, `area1_coverage_scope_term.txt`, `area1_coverage_wholefile_term.txt`, `area1_coverage_scope.xml`, `area1_coverage_all.xml`, `area1_coverage_sonar.xml`, `area1_htmlcov/`, `area1_junit.xml`, `area1_req_trace.csv`, `area1_uncovered_justification.md`
* MCC: `docs/team/mcc/mcc_tables.md`
* CC: `docs/team/results/area1_cc_handcalc.md`, `area1_sonar_function_complexity.md`
* Sonar: `docker-compose.sonar.yml`, `sonar-project.properties`, `tools/sonar/` (`run_sonar.sh`, `setup_gate.py`, `export_metrics.py`, `normalize_coverage.py`, `cc_probe_table.py`, `print_gate.py`, `screenshots.mjs`), `docs/team/results/area1_sonar_metrics.json`, `area1_sonar_analysis.md`, `area1_raw/sonar/` (logs, API dumps, `gate_scope.json`, `screenshots/*.png`)
* Mutation: `tools/mutation/` (`Dockerfile`, `mutmut_setup.cfg`, `run_mutmut.sh`, `run_custom.sh`, `custom_mutants.py`, `check_score.py`), `docs/team/results/area1_mutation_analysis.md`, `area1_raw/mutation/` (before/after logs, results, survivors diffs, custom JSON, gate outputs)
* CI: `.github/workflows/pr-quality-gate.yml`, `docs/team/results/area1_raw/actionlint.txt`, `scripts/team/run_team_ci_suites.sh`, `scripts/team/run_all_area1.sh`, `docs/team/ci_scenarios/` (README, patches, `local_verification.txt`, fix-PR mutation evidence)
* Review fixes: `docs/team/results/area1_review_fixes.md`, `area1_raw/review_fixes/`
* Defects: `docs/team/defects/DEF-A1-001.md`..`004.md`, reproduction `docs/team/results/area1_def001_repro_raw.txt`
* Effort: `docs/team/effort_log.csv` (rows `A1`)
