# 05 Traceability matrix and requirements coverage

**Generated** by `python scripts/team/build_traceability.py` from the committed result files; do not edit by hand, re-run the script. Cell format: `tests (P = passed / X = expected-fail on a recorded defect / F = failed)`. A test that traces to several requirements is listed under each of them; the per-level totals below count every test once.

Evidence: `docs/team/mgmt/05_traceability_long.csv` (one row per requirement x test, with the evidence file), `docs/team/mgmt/05_traceability_matrix.csv`.

## Requirements coverage (FR-01..FR-13, BR-01..BR-04)

| Metric | Value |
|---|---|
| Requirements covered by at least one executed test | **17/17 = 100 %** |
| Requirements covered at 2 or more test levels | 17/17 = 100 % |
| Covered requirements with no failing test (xfails = recorded open defects) | 17/17 |
| Requirements with at least one expected-fail test (open defect) | 16/17 |
| Coverage at level `unit` | 17/17 = 100 % |
| Coverage at level `api` | 17/17 = 100 % |
| Coverage at level `e2e` | 15/17 = 88 % |
| Coverage at level `usability_a11y` | 8/17 = 47 % |
| Coverage at level `security` | 7/17 = 41 % |
| Coverage at level `perf` | 1/17 = 6 % |
| Coverage at level `recovery` | 4/17 = 24 % |

## Executed tests per level (each test counted once)

| Level | Tests | Passed | Expected-fail (open defect) | Failed | Source |
|---|---|---|---|---|---|
| unit | 440 | 433 | 7 | 0 | `results/area1_req_trace.csv` |
| api | 1181 | 1129 | 52 | 0 | `results/area2_api_junit.xml + markers` |
| e2e | 18 | 16 | 2 | 0 | `results/area3a_playwright_after_fix_5190/results.json` |
| usability_a11y | 5 | 5 | 0 | 0 | `same Playwright run (USAB-*, A11Y-AXE-*)` |
| security | 17 | 15 | 0 | 2 | `area3b_raw/security/access_checks.json, session_controls.json` |
| perf | 4 | 4 | 0 | 0 | `area3b_raw/perf_rerun/perf_results.json (run set 2)` |
| recovery | 7 | 6 | 1 | 0 | `area3b_raw/recovery/*_junit.xml` |

Security `failed` = the session/header control checks SC-04 (UI security headers missing, DEF-A3B-001) and SC-05 (CORS allow-all, DEF-A3B-002): real findings, not broken tests.

Tests that trace to no FR/BR/NFR id (counted in the totals above, not in the matrix): `unit` unit/test_fr10_fr11_services.py::test_module_constant_is_used_for_refusal_message; `unit` unit/test_smoke_env.py::test_workflow_constants_are_the_real_ones; `unit` unit/test_smoke_env.py::test_admin_can_create_lead_in_process; `unit` unit/test_smoke_env.py::test_conversion_runs_on_the_test_database; `e2e` UC-01-AF3 alternative: user cancels, nothing is stored; `e2e` UC-01-EF2 exception: no name, client check refuses and focuses the field.

## Matrix

| Req | Description | unit | api | e2e | usability_a11y | security | perf | recovery | Levels | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| FR-01 | An authenticated member (ADMIN or USER) can create a lead with POST /api/leads/; the respo | 23 (23P) | 239 (226P/13X) | 3 (3P) | 1 (1P) | 1 (1P) | 4 (4P) | 4 (3P/1X) | 7 | PASS, known defect(s) xfail |
| FR-02 | A request without a valid JWT (missing or malformed) is refused and nothing is created. Ob | 10 (10P) | 41 (36P/5X) | - | - | 2 (2P) | - | - | 3 | PASS, known defect(s) xfail |
| FR-03 | A new lead is visible to its creator and to every ADMIN of the org, and not to another USE | 50 (50P) | 86 (85P/1X) | 2 (2P) | 1 (1P) | 3 (3P) | - | - | 5 | PASS, known defect(s) xfail |
| FR-04 | Numeric fields are validated: probability integer 0..100, opportunity_amount decimal >= 0  | 22 (22P) | 96 (94P/2X) | 2 (2P) | - | - | - | - | 3 | PASS, known defect(s) xfail |
| FR-05 | E-mail is unique per org, case-insensitively; a second lead with the same e-mail (any case | 13 (13P) | 44 (43P/1X) | 1 (1P) | 1 (1P) | - | - | - | 4 | PASS, known defect(s) xfail |
| FR-06 | status must be one of assigned, in process, converted, recycled, closed; creating a lead d | 18 (16P/2X) | 69 (67P/2X) | 1 (1P) | - | - | - | - | 3 | PASS, known defect(s) xfail |
| FR-07 | source must be blank or one of the org's active lead-source keys; anything else is 400 "Ch | 37 (37P) | 24 (24P) | 1 (1P) | - | - | - | - | 3 | PASS |
| FR-08 | A permitted actor can change the status between assigned, in process, recycled and closed  | 58 (54P/4X) | 557 (533P/24X) | 2 (2P) | - | 1 (1P) | - | - | 4 | PASS, known defect(s) xfail |
| FR-09 | An update that violates a validation rule is refused with 400 and leaves the lead unchange | 37 (37P) | 473 (453P/20X) | 2 (0P/2X) | - | - | - | - | 3 | PASS, known defect(s) xfail |
| FR-10 | Setting status converted on a non-converted lead converts it: 200 "Lead Converted Successf | 116 (113P/3X) | 109 (96P/13X) | 3 (3P) | 1 (1P) | 1 (1P) | - | 3 (3P) | 6 | PASS, known defect(s) xfail |
| FR-11 | Conversion is refused (400) when the lead would have no e-mail after the save, or when the | 36 (35P/1X) | 46 (45P/1X) | 4 (2P/2X) | 1 (1P) | - | - | - | 4 | PASS, known defect(s) xfail |
| FR-12 | Only an ADMIN, the lead's creator or one of its assignees may update / convert a lead; any | 49 (49P) | 59 (57P/2X) | 1 (1P) | - | 3 (3P) | - | - | 4 | PASS, known defect(s) xfail |
| FR-13 | Only an ADMIN or the lead's creator may delete it; an assignee gets 403. | 45 (45P) | 44 (41P/3X) | - | - | 2 (2P) | - | - | 3 | PASS, known defect(s) xfail |
| BR-01 | probability must satisfy 0 <= p <= 100 (integer); opportunity_amount must be >= 0.00 and f | 23 (23P) | 97 (94P/3X) | 3 (3P) | - | - | - | - | 3 | PASS, known defect(s) xfail |
| BR-02 | (a) Access decision for reading / updating / converting a lead: allowed iff is_org_admin(p | 152 (152P) | 139 (127P/12X) | 5 (3P/2X) | 1 (1P) | - | - | - | 4 | PASS, known defect(s) xfail |
| BR-03 | Status state machine over {assigned, in process, recycled, closed, converted}: every trans | 87 (83P/4X) | 115 (102P/13X) | 7 (5P/2X) | 1 (1P) | - | - | 3 (3P) | 5 | PASS, known defect(s) xfail |
| BR-04 | At most one lead per e-mail per org, compared case-insensitively; empty e-mail is exempt.  | 14 (14P) | 48 (44P/4X) | 1 (1P) | 1 (1P) | - | - | 4 (3P/1X) | 5 | PASS, known defect(s) xfail |
| NFR-A11Y | Accessibility of the key screens (axe-core, WCAG 2.1 AA) | - | - | - | 3 (3P) | - | - | - | 1 | PASS |
| NFR-SEC | Session / cookie controls (security) | - | - | - | - | 5 (3P/2F) | - | - | 1 | FAIL |
| NFR-PERF | Create-lead response time and failure rate under 1 and 5 users | - | - | - | - | - | 4 (4P) | - | 1 | PASS |
| NFR-REC | No partial / duplicate record after a failed write; retry reaches expected state | - | - | - | - | - | - | 7 (6P/1X) | 1 | PASS, known defect(s) xfail |

## Mapping rules (how each level is traced)

* **unit**: `req` markers recorded per case in `area1_req_trace.csv` (Area 1).
* **api**: `FR_xx` / `BR_xx` pytest markers (module `pytestmark`, decorators, and per generated case from `x-requirements` / `x-business-rules` of the spec, `a2lib.case_marks`), joined with the outcome in `area2_api_junit.xml`. Generated cases of fields that carry no id (e.g. `title`) are traced to the operation they exercise: POST -> FR-01, PATCH/PUT -> FR-08, FR-09, list -> FR-03.
* **e2e**: Playwright test title prefix = flow id (UC-01-MF ...), FR/BR from the flow-to-test table of `usecases/use_cases.md` (BR-02a/b counted as BR-02); DEF-A3A-004 repro tests use the FR/BR of the defect record.
* **usability_a11y**: USAB-W1 = flows UC-01-EF1 + UC-01-MF, USAB-W2 = UC-02-EF1 + UC-02-AF2; axe scans -> NFR-A11Y. Lighthouse runs are not test cases (scores in `area3a_summary.md`).
* **security**: the `requirement` field of each access check (AC-01..12); session controls (SC-*) -> NFR-SEC.
* **perf**: the 4 measured k6 runs of run set 2 (quiet machine, `area3b_raw/perf_rerun/`; run set 1 contended and superseded) of `POST /api/leads/` -> FR-01 + NFR-PERF (pass = meets the limits fixed in `area3b_perf_targets.md`).
* **recovery**: conversion cases -> FR-10, BR-03; create cases -> FR-01, BR-04; all -> NFR-REC.
