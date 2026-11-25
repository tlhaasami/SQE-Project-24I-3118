# 10 Viva preparation

Everything below refers to files in this repository; check each answer against the file before relying on it. Prerequisite for all live runs: `docker compose up -d db redis backend frontend && bash scripts/team/reset_db.sh` (API :8000, UI :5181); tokens last 1 h (`bash scripts/team/seed_team_data.sh --tokens`).

## 1. Key numbers

| Topic | Number | Source |
|---|---|---|
| Requirements | 13 FR, 4 BR, 2 roles; 17/17 covered, all at >= 2 levels | `00_system_and_scope.md`, `mgmt/05_traceability_matrix.md` |
| Unit | 440 cases: 433 passed + 7 strict xfail; 489/489 statements, 202/202 branches on 8 files (single config `coverage_scope.cfg`; before the review fixes 247 / 239 / 100) | `results/area1_summary.md`, `area1_review_fixes.md` |
| MCC / MC/DC | P (conversion precondition, 4 conditions K, E, M, X): 16 rows, pairs K P05/P13, E P05/P01, M P05/P07, X P08/P07; V (visibility/delete, O and (A or B or C or D)): 32 rows x PATCH/DELETE + pairs; `has_lead_access` 16 rows kept as secondary | `mcc/mcc_tables.md` |
| CC | `validate_status`: hand 4, SonarQube 4 (cognitive 3); `LeadDetailView.patch`: hand 23 (66 edges, 45 nodes, 22 predicates), SonarQube 22 (cognitive 44) | `results/area1_cc_handcalc.md` |
| SonarQube | scope: 8 files, 1 685 ncloc, complexity 235, dup 1.6 %, 0 bugs / 0 vulns / 0 hotspots, ratings A/A/A, coverage 76.4 % (whole files), gate OK; whole backend: 69 904 ncloc, 18 bugs, 160 vulnerabilities, reliability C, security D, maintainability A, coverage 31.6 %, gate OK | `results/area1_sonar_metrics.json` |
| Mutation | new scope: mutmut 89.44 % -> 98.47 % (1483/1506, 23 equivalent survivors); targeted 17/17; rule operators 99.08 % (108/109); gate 98 / 100 / 99 (old scope: 87.93 % -> 98.51 %, 605 mutants) | `results/area1_mutation_analysis.md` s.6 |
| API | 1041 generated cases (711 EP, 330 BVA), all run; 1181 tests: 1129 passed, 52 strict xfail, 0 failed, 783 s (review-fix run, identical in 2 runs; before: 958 generated, 863 tests, 836 passed, 27 xfail) | `results/area2_summary.md` |
| Regeneration | 2 constraints changed -> 30 cases changed, 12/12 predicted failures | `results/area2_regeneration_demo.md` |
| e2e | 16 flows + 2 usability + 3 axe + 2 repro = 23/23 expected, twice | `results/area3a_summary.md` |
| Accessibility | Lighthouse a11y 93/94/93 -> 100/100/100; axe 3/18, 3/12, 3/17 rules/nodes -> 0 | `results/area3a_summary.md` |
| Security | access 12/12: 5 allowed, 6 denied, 1 mixed (10 role decisions + 2 anonymous; no ADMIN denial); ZAP 15 alert types, 4 valid Medium; 48 Python + 11 npm advisories (5 High) | `results/area3b_summary.md` |
| Performance | run set 2 (quiet machine): p95 163.8 / 175.4 ms (1 VU, limit 500), 327.8 / 328.0 ms (5 VUs, limit 1000), 0 % failures; run set 1 (contended, superseded) 441.7 / 288.4 and 793.2 / 649.8 ms | `results/area3b_raw/perf_rerun/perf_results.md` |
| Recovery | 7 cases: 6 pass, 1 strict xfail (DEF-A3B-004) | `results/area3b_raw/recovery/` |
| Defects | 37 records (36 unique): Major 12, Minor 17, Trivial 7; 32 open; 10 open Major | `mgmt/06_defect_log_and_triage.md` |
| Risks | 13 product + 5 project; highest R-01 (20) | `mgmt/03_risk_register.md` |
| Decision | HOLD: RC-1 6 vs 0 (not met), RC-2 met (175.4 / 328.0 ms), RC-3 5 + 4 vs 0 (not met) | `mgmt/04_exit_criteria.md` |

## 2. Re-running each test (exact commands, from the repo root, Git Bash)

| What | Command |
|---|---|
| Unit + coverage gate | `docker compose exec -T backend bash -c "cd /tests/team && pytest unit -p no:randomly --cov --cov-config=/tests/team/unit/coverage_scope.cfg --cov-report=term-missing --cov-fail-under=100"` |
| MCC of the request-path decisions | `docker compose exec -T backend bash -c "cd /tests/team && pytest unit/test_w2_mcc_request_path.py -v -p no:randomly"` (95 passed, 1 xfailed) |
| DEF-A1-001 reproduction | `docker compose exec -T backend bash -c "cd /tests/team && pytest unit/test_def_a1_001_is_converted_text.py -q --runxfail -p no:randomly"` |
| Mutation (long) | `bash tools/mutation/run_mutmut.sh review_after`, `MUTATION_IMAGE=area1-mutmut bash tools/mutation/run_operators.sh review_after`, `MUTATION_IMAGE=area1-mutmut bash tools/mutation/run_custom.sh review_after` (gate: `check_score.py` with `--min 98 --custom-min 100 --operators-min 99`, `area1_mutation_analysis.md` s.6) |
| SonarQube | `STEPS=sonar bash scripts/team/run_all_area1.sh` |
| Everything of area 1 | `bash scripts/team/run_all_area1.sh` (1.5-2.5 h) |
| API, full | `bash scripts/team/run_api_tests.sh` |
| API, one rule / one case | `cd tests/team/api && .venv/Scripts/python -m pytest -m BR_01 -q`; `... -m pytest "test_generated_body.py::test_create_ep_bva[leads_create.probability.BVA.maximum.above]" -v` |
| Regenerate data | `python tools/datagen/generate.py && git diff --stat tools/datagen/out` |
| e2e, full | `bash scripts/team/run_e2e.sh` (needs `cd tests/team/e2e && npm install` once) |
| e2e, one flow, visible | `cd tests/team/e2e && npx playwright test specs/uc01_create_lead.spec.ts -g "UC-01-EF1" --headed` |
| Security (access matrix + ZAP) | `bash scripts/team/run_security.sh` |
| Performance | `bash scripts/team/run_perf.sh` |
| Recovery | `bash scripts/team/run_recovery.sh` |
| Traceability + management artefacts | `python scripts/team/build_traceability.py && python scripts/team/build_mgmt_artifacts.py` |

## 3. Likely questions and short model answers

### Area 1: static analysis, white-box, mutation, CI
* **Which decisions are critical, and where do they run?** The conversion precondition P in `LeadDetailView.patch` (accept = not K and E and (not M or X): already converted, e-mail after save, same-named account exists, caller may open it) and the visibility/delete decision V in `get_object` -> `visible_leads_qs` (O and (A or B or C or D)). Both run on every W2 request. `has_lead_access` is only called by the kanban serializer, so it was demoted to a secondary decision after the strict review (S-06).
* **MCC vs MC/DC?** MCC executes all combinations (16 for P, 32 for V); with short-circuit evaluation fewer distinct vectors exist (measured with call-counting spies, and for V by inspecting the SQL `WHERE`). MC/DC needs, per condition, a pair differing only in that condition that flips the outcome (P: K P05/P13, E P05/P01, M P05/P07, X P08/P07; minimal set N+1 = 5).
* **What did the MCC find?** DEF-A1-004: the PUT path converts with `email: ""`, because only PATCH has the after-save e-mail check.
* **Why 100 % coverage but 89.44 % mutation first (new scope)?** Coverage proves lines ran; mutation proves assertions detect changed behaviour. 136 killable survivors were killed by 37 new tests (missing tests and weak assertions), leaving 23 equivalent ones.
* **Equivalent mutant example, and which were not?** See `area1_mutation_analysis.md` s.6. #2 (exception type observable), #21/#23/#25/#27 (duplicate-UUID / cross-org data) and #34 (lost update) were wrongly called equivalent before the review and are now killed.
* **Targeted mutants vs operators?** 17 targeted mutants are single-site BR faults; the 5 rule operators (BoundaryFlip, CaseSensitivity, RoleCondition, StatusTerminalRule, RefusalGuardDrop) are AST transformations applied at every matching site (109 mutants).
* **Gate thresholds?** Coverage 100 % (brief requirement), mutmut >= 98, targeted 100, operators >= 99: floors of the measured values, not ceilings; Sonar scope check (0 bugs/vulns/hotspots, A ratings, dup <= 3 %, coverage >= 76 because Sonar measures whole files incl. the out-of-scope read side of `lead_views.py`). No `continue-on-error`; `merge-gate` needs all jobs; `team-suites` runs api, e2e, security, recovery and fails if a required suite is missing.
* **Why does the blocked PR fail?** Untested new branch in `may_delete_lead` -> coverage 99.71 % (`access.py` 92.31 %) -> `--cov-fail-under=100` exits 1 -> `merge-gate` red, `deploy` skipped (`ci_scenarios/local_verification_review.txt`).

### Area 2: API testing and data generation
* **How is the data generated?** `generate.py` reads each property's constraints in `openapi/leads_api.yaml` (type, min/max, length, enum, pattern, `x-unique`...) and emits EP classes (one invalid value each) and limit-1/limit/limit+1 values, with the expected outcome; tests are parametrised only from `tools/datagen/out/*.json`.
* **What is asserted?** Status code, response body against the spec schema (`check_contract`), the field named in errors, and a read-back: rejected -> nothing stored / lead unchanged (whole object incl. `updated_at`); accepted -> stored values.
* **Why not upstream's schema?** It documents probability as int32, allows negative amounts, lacks PATCH and 4xx responses (DEF-A2-013, `area2_spec_comparison.md`).
* **Repeated requests?** Same create twice, 6 concurrent creates -> exactly 1 lead; re-convert x3 -> 1 deal; DELETE twice.
* **Strict xfail?** The test asserts the correct behaviour; the run stays green while the defect is open and fails (XPASS) when it is fixed, forcing the record update.

### Area 3: use cases, usability, accessibility, security, performance
* **Alternative vs exception flow?** Alternative reaches the goal another way (UC-02-AF1 convert from the lead page); exception ends without the goal and leaves a defined state (UC-02-EF1 no e-mail -> refused, status unchanged).
* **Postcondition checks?** Each flow reads the lead back through the REST API with the actor's token (and another role where visibility matters) and/or reloads the page.
* **What did the a11y fix change and how was it verified?** `<div class="v2-main">` -> `<main>`, three contrast colours (3.05, 3.82, 4.39 -> >= 4.5:1), em dash for empty values; axe and Lighthouse rerun on :5190 and, like-for-like, on :5181 after the frontend restart: 0 violations, 100/100/100.
* **Access decisions?** 12 checks: 5 allowed / 6 denied / 1 mixed list check (AC-08); 10 are ADMIN/USER role decisions, 2 are anonymous, incl. USER opening ADMIN's lead -> 404, assignee delete -> 403, anonymous POST -> 403.
* **Why p95 and these limits?** p95 = 95 % of requests finished within the value; 500 ms for one interactive save, 1000 ms at 5 continuous writers on the dev server; failures < 1 %; fixed before the runs (`f612b3e`).
* **Why two run sets?** Run set 1 ran while a mutation container used ~380-400 % CPU (A/B spread 153 ms); that breaks suspension criterion S4, so all 4 runs were repeated on a quiet machine (spread 11.6 / 0.2 ms). Set 1 is kept, labelled superseded.
* **Recovery result?** Conversion is atomic (failure -> nothing; retry -> exactly 1 account/contact/deal). Create is not (DEF-A3B-004: partial lead, retry refused as duplicate).

### Test management
* **How did the risk level decide technique and depth?** Critical R-01 got every technique at 4 levels incl. MCC of the conversion precondition, all state pairs, targeted mutants and rule operators; Medium R-11 got one tool (k6) at one level (`03_risk_register.md` s.1). Project risks get a mitigation and a contingency, not test techniques.
* **Were the plan and the risk register written before testing?** No. They are retrospective (written 2026-11-25 after execution, labelled so); only the perf targets were committed before their measurement. Say this plainly.
* **Why HOLD although coverage is 100 %?** Release criteria are about the product, not the tests: 6 open Majors on the rule and write path (incl. DEF-A1-004 found in the review round) and 5 High advisories (RC-1, RC-3).
* **Why are actuals 5-10 % of the estimate?** Estimates are human-equivalent; execution was AI-assisted and parallel; human verification time is not yet spent (`02_estimation.md` s.3).
* **Defect density meaning?** 17 defects / 1.685 KLOC in the scope = 10.09/KLOC (before the scope grew: 9 / 0.734 = 12.26), high because the most intensive tests targeted exactly that code; 2.71/KLOC over the Leads backend.

## 4. Live task A: a business-rule change (example: probability maximum 100 -> 80)

**Predict before changing anything:**

| Where | Fails? | Why |
|---|---|---|
| Unit `test_probability_bva[P-hi-below]` (99) and `[P-hi-at]` (100) | yes | expected valid, now rejected |
| Unit `[P-hi-above]` (101), lower bound cases | no | still invalid / unchanged |
| Targeted mutants CM-01, CM-02 | error | their search pattern `min_value=0, max_value=100, ...` no longer matches -> status `error` -> `check_score.py --custom-min 100` fails (the parametric BoundaryFlip operator adapts: it mutates whatever bound is in the code) |
| API generated cases (spec still says 100): `probability.BVA.maximum.below/at` (99/100) on POST, PATCH, PUT | yes (6) | spec expects accept, API now rejects |
| e2e | no | the UI does not expose probability |
| CI | `unit-coverage` red -> `sonarqube`/`mutation` skipped -> `merge-gate` red; `team-suites` (API) red | |

**Do it**: change `max_value=100` -> `80` in `backend/leads/serializer.py` (LeadCreateSerializer probability, line ~148), run the unit command (2 failures), then update the expectations: the BVA table in `tests/team/unit/test_br01_br04_create_serializer.py` (79/80/81), the CM-01/CM-02 patterns in `tools/mutation/custom_mutants.py`, `maximum: 80` in `openapi/leads_api.yaml`, `python tools/datagen/generate.py`, rerun unit + `run_api_tests.sh -k probability`: green again. Keep the doc (`00_system_and_scope.md` BR-01) in step.

## 5. Live task B: an updated API spec

1. Edit `openapi/leads_api.yaml` (e.g. `company_name.maxLength: 100`); validate: `python -c "from openapi_spec_validator import validate; from openapi_spec_validator.readers import read_from_filename as r; validate(r('openapi/leads_api.yaml')[0])"`.
2. Predict: the generator emits BVA 99/100/101 and EP `too_long` = 200; cases whose expected outcome flips but the API still accepts (101 and 200 chars, API limit 255) fail: 2 per operation x POST/PATCH/PUT = 6 (exactly the executed demo, `area2_regeneration_demo.md`).
3. `python tools/datagen/generate.py && python tools/datagen/diff_cases.py <old_out> tools/datagen/out` to show the changed cases.
4. `bash scripts/team/run_api_tests.sh -k company_name`: the predicted ids fail; pipeline gate `team-suites` would block the PR until code and spec agree.
