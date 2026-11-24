# Area 2 summary: API & integration testing, automated test-data generation

Owner: area 2 (roll 24I-3118). System: BottleCRM / Django-CRM, Leads module (W1 create lead, W2 change status / convert), baseline `95ab5a7` (upstream f63fe8cf). All numbers below were read from files produced by the runs on 2026-11-24/25. The files are listed at the end. **Updated after the review fixes (G1-G4, 2026-11-25): `area2_review_fixes.md`**; superseded numbers are kept and labelled "before review fixes".

## 1. OpenAPI specification

| Item | Value |
|---|---|
| File | `openapi/leads_api.yaml` (OpenAPI 3.0.3, team-written, checked against the running API) |
| Validation | `openapi-spec-validator` 0.9.0: valid (`area2_raw_output.txt`, step 1) |
| Operations | 9: GET/POST `/api/leads/`, GET/PATCH/PUT/DELETE `/api/leads/{id}/`, GET `/api/accounts/{id}/`, `/api/contacts/{id}/`, `/api/opportunities/{id}/` (read-back) |
| Constraints per field | type, nullable, minLength / maxLength, minimum / maximum, enum, pattern, format (email, uri, date, decimal, uuid), `x-max-digits` / `x-decimal-places`, `x-blank`, `x-unique`, `x-required-if`, BR/FR ids |
| Business rules | BR-01 (limits), BR-02 (access + conversion precondition), BR-03 (`x-state-machine` on PATCH), BR-04 (`x-unique`) |
| Error responses | 400 (3 envelopes), 403 (`Detail`, `DeleteForbidden`), 404 (`Detail`, HTML, opportunity envelope) with schemas |
| Upstream comparison | `schema.yml` and live `/schema/` do not match the API (probability int32, negative amounts allowed, no PATCH in `schema.yml`, DELETE 204, no 4xx responses): `area2_spec_comparison.md`, DEF-A2-013 |

## 2. Generated EP / BVA data (`tools/datagen/generate.py`, reads the spec)

| Operation | Inputs | EP cases | BVA cases | Total |
|---|---|---|---|---|
| leads_create (POST, W1) | 34 | 206 | 99 | 305 |
| leads_partial_update (PATCH, W2) | 36 | 232 | 105 | 337 |
| leads_update (PUT, W2) | 36 | 232 | 99 | 331 |
| leads_list (GET) | 10 | 33 | 27 | 60 |
| leads_retrieve (GET id) | 1 | 4 | 0 | 4 |
| leads_destroy (DELETE) | 1 | 4 | 0 | 4 |
| **Total** | | **711** | **330** | **1041** (626 expected accept, 415 expected reject) |

Before review fixes: 958 cases (634 EP, 324 BVA; POST 294, PATCH 298, PUT 298), with `is_converted` and `custom_fields` excluded. Both are now generated: `is_converted` (PATCH; PUT where it is ignored) with bool, text "true"/"false"/"1"/"0", int 0/1, null, "", wrong types, form / multipart encodings and 3-point BVA on the 0/1 integer domain; `custom_fields` (POST/PATCH/PUT) with {}, unknown key, JSON text, null, "" and 6 wrong-type classes (no BVA: no size limit).

Generator unit tests: **60 passed** (before review fixes: 56) (`tools/datagen/tests/test_generate.py`). Business-rule limits, for example: probability -1/0/1 and 99/100/101; opportunity_amount -0.01/0.00/0.01 and 9999999999.98/9999999999.99/10000000000.00; decimal places 1/2/3; e-mail length 253/254/255.

## 3. API test run (`bash scripts/team/run_api_tests.sh`)

| Executed | Passed | Failed | Xfailed (known defects, all strict, raises=AssertionError) | Wall time |
|---|---|---|---|---|
| **1181** | **1129** | 0 | **52** | 783.1 s (pytest), 785 s (script) |

Final review-fix run (run 2): 2026-11-25 03:52-04:06 +0500 at HEAD f6a7ec0 (+ the `conftest.py` guard below) (`area2_raw_output.txt`, `area2_api_junit.xml`, `area2_api_report.md`). Review-fix run 1 (03:29-03:47, 1051.9 s, same code before commit) gave the identical result, 1181 / 1129 passed / 52 xfailed / 0 failed (`area2_raw_output_review_run1.txt`, `area2_api_junit_review_run1.xml`, `area2_api_report_review_run1.md`); it was repeated only because the regeneration-demo subset run afterwards overwrote `area2_observed_status_codes.json` with its subset, which `conftest.py` now prevents (the file is written only when `A2_FULL_RUN=1`). Machine load at the start of both runs is recorded in `area2_run_machine_load.txt`: another workstream's mutation-testing container(s) and an unrelated CI container were running, so the machine was not idle; no test failed or timed out in either run. All 1041 generated cases ran (1010 passed, 31 strict xfail). The 52 xfails: 31 generated cases (DEF-A2-001 first/last name maxLength below/at on POST, PATCH and PUT: 12; DEF-A1-001 `is_converted`: 10; DEF-A2-012 `custom_fields` wrong types: 9) + 21 weakness tests (`test_weaknesses.py`, 20 functions, 23 tests; 2 are passing characterisation tests).

**Before review fixes** (final run 4, 2026-11-25 00:44, HEAD 1b0e32b, kept as `area2_raw_output_before_review_fixes.txt` / `area2_api_junit_before_review_fixes.xml`): 863 executed, 836 passed, 0 failed, 27 xfailed, 946.1 s; PUT ran only 61 of its 298 cases. The 27 xfails were 8 generated BVA cases (DEF-A2-001) plus 19 weakness tests; all strict except the timing-dependent DEF-A2-016 race check (now replaced by a deterministic strict test). Earlier runs, kept as evidence: run 1 (2026-11-24 23:49): 862 tests, 836 passed, 26 xfailed. Run 2 (00:07): 1 failed, an XPASS(strict) of that race check (`area2_raw_output_run2_flaky.txt`). Run 3 (00:24) is discarded: two copies of the script ran at the same time. Per-function table: `area2_api_report.md`.

| Technique / level part | Executed tests |
|---|---|
| Generated EP + BVA, body (POST 305, PATCH 333, PUT 327; before review fixes 294 / 294 / 61 = 649) | 965 |
| Generated EP + BVA, query (60) and path (16) parameters | 76 |
| State transition (BR-03): 16 allowed + 9 disallowed (all out of `converted`) + initial converted; plus 4 enum-validation EP cases open -> "won" in the same file | 30 |
| Decision table: DT-1 access (8 rules x GET/PATCH/DELETE) + DT-2 conversion (8 rules) | 32 |
| Repeated requests / idempotency | 9 |
| Authentication (6 credential variants x 6 operations) | 36 |
| Cross-workflow W1 <-> W2 | 7 |
| Supporting read-back status codes | 3 |
| Weakness evidence (`test_weaknesses.py`; before review fixes 21) | 23 |

Status-code coverage: every documented code of all 9 operations was observed (200/400/403 list and create; 200/403/404 reads and delete; 200/400/403/404 PATCH/PUT). The 500s observed on create / PATCH / PUT / DELETE come only from the defect cases (DEF-A2-001, DEF-A2-014; PUT 500 is new in the review-fix run because the PUT first/last name maxLength cases now run).

## 4. API coverage criteria (details: `area2_api_coverage_matrix.md`)

| Criterion | Met |
|---|---|
| Every endpoint + method | 9/9 |
| Every documented status code | yes (table in report) |
| Every input parameter (body 34 POST / 35 PATCH / 35 PUT, query 10, path 1) | yes, none excluded (before review fixes: custom_fields, is_converted excluded) |
| EP every class, one invalid value per case / 3-point BVA every limit | yes (generated) |
| Every error response + schema | yes (`check_contract` on every response) |
| BR-01..BR-04 rejections | 4/4 |
| Invalid transitions (only out of `converted`: re-convert x3 variants, converted -> 4 open states and "", converted -> assigned via PUT) | 9 disallowed-transition tests; open -> "won" (4) is an enum-validation EP case, not a transition; blank/null status accepted = DEF-A2-015 / DEF-A1-002 |
| Repeated requests, no duplicates (create x2, 6 concurrent creates -> 1 lead, re-convert -> 1 deal) | yes |
| Roles ADMIN/USER, other user's lead 404, assignee delete 403 | yes |
| Unauthenticated / malformed token | 36 cases |
| Read-back after every success and rejection | yes |
| Cross-workflow | 7 tests |

## 5. Endpoint weaknesses / defects (`docs/team/defects/DEF-A2-*.md`)

| Id | Weakness | Root cause | Severity | Risk | Fix |
|---|---|---|---|---|---|
| 001 | First + last name > 255 characters gives 500. The PATCH is committed anyway and the lead cannot be deleted | `get_entity_name` writes the untruncated name to `Activity.entity_name` varchar(255); update path not atomic | **Major** | data integrity of the shared Lead | truncate; atomic update |
| 013 | Upstream OpenAPI does not match the API | schema generated from swagger-only serializers; stale `schema.yml` | **Major** | test basis inaccurate | generate from the real serializer; CI schema check |
| 014 | JSON array body gives 500 (POST/PATCH/PUT) | `converts()` reads `request.data.get` before validation | **Major** | availability / malformed input | type guard, 400 |
| 002 | No or bad token gives 403, not 401, with no `WWW-Authenticate` | org-context permission denies before authentication | Minor | session handling | return `NotAuthenticated` |
| 003 | Unknown assignee id silently dropped | id lists filtered, not validated | Minor | wrong access (BR-02) | 400 for unresolved ids |
| 004 | `{}` creates an anonymous lead | names forced optional, no object rule | Minor | invalid data | require one identifying field |
| 005 | 6 different error envelopes (6th, nested custom_fields error, found in the review-fix run) | no common exception handler | Minor | client misreads errors | one envelope |
| 015 | Status blank/null accepted on update (outside BR-03) | model blank/null; `validate_status` guards converted only | Minor | undefined lead state (with DEF-A1-002) | refuse blank/null |
| 009 | PUT conversion needs e-mail in the body | rule implemented twice | Minor | conversion refused wrongly | single after-save check |
| 007 | Docs: 403 for hidden lead, API: 404 | docs not updated | Minor (doc) | test basis | fix docs |
| 017 | Debug HTML 500 pages (stack trace) | DEBUG on in the stack | Minor (env) | information disclosure | DEBUG off |
| 018 | Form / multipart PUT without `is_active` sets it to false (found in the review-fix run) | non-partial serializer + DRF HTML-input boolean default | Minor | wrong data (R-03) | partial PUT |
| 006, 008, 010, 011, 012, 016 | HTML 404 for non-UUID; website not a URL; paging defaults silently; `""` inconsistent; custom_fields unchecked; two messages for one rule | see records | Trivial | - | see records |

Pareto by category (17 records, before review fixes; DEF-A2-018 adds 1 to business-rule / data mapping): input validation / unhandled exception 7 (001, 003, 004, 008, 010, 012, 014); API consistency / message quality 5 (005, 006, 009, 011, 016); documentation / spec mismatch 2 (007, 013); HTTP semantics 1 (002); business-rule implementation 1 (015); security configuration 1 (017). RCA (5 Whys + fishbone, corrective / preventive actions) for 001, 014 and 013: `area2_rca.md`.

## 6. Regeneration demo (`area2_regeneration_demo.md`)

| Changed constraint (in `openapi/demo_changed_spec.yaml`) | Generated cases changed | Tests failing against the real API (predicted / observed) |
|---|---|---|
| `probability.maximum` 100 -> 50 | 18 (6 per operation x POST/PATCH/PUT) | 6 / 6 (`maximum.above` = 51, `above_maximum` = 100) |
| `company_name.maxLength` 255 -> 100 | 12 (4 per operation) | 6 / 6 (`maxLength.above` = 101 chars, `too_long` = 200 chars) |
| **Total** | **30 of 1041** (before review fixes: 30 of 958) | **12 / 12** (`12 failed, 51 passed`, re-run 2026-11-25) |

## 7. Evidence files

* Spec: `openapi/leads_api.yaml`, `openapi/demo_changed_spec.yaml`, `openapi/upstream_live_schema.yml`; comparison `docs/team/results/area2_spec_comparison.md`
* Generator: `tools/datagen/generate.py`, `tools/datagen/README.md`, `tools/datagen/diff_cases.py`, `tools/datagen/tests/test_generate.py`, output `tools/datagen/out/*.json`, `tools/datagen/out_demo/*.json`
* Tests: `tests/team/api/` (`a2lib.py`, `conftest.py`, `test_generated_body.py`, `test_generated_params.py`, `test_state_transitions.py`, `test_decision_tables.py`, `test_idempotency.py`, `test_auth.py`, `test_cross_workflow.py`, `test_supporting_reads.py`, `test_weaknesses.py`, `make_report.py`, `pytest.ini`)
* Scripts: `scripts/team/run_api_tests.sh`, `scripts/team/ci_api.sh`
* Results: `docs/team/results/area2_raw_output.txt`, `area2_api_junit.xml`, `area2_datagen_junit.xml`, `area2_api_report.md`, `area2_observed_status_codes.json`, `area2_api_coverage_matrix.md`, `area2_regeneration_demo.md`, `area2_regeneration_diff.md`, `area2_regen_demo_output.txt`, `area2_regen_demo_junit.xml`, `area2_rca.md`, `area2_viva_notes.md`
* Defects: `docs/team/defects/DEF-A2-001.md` ... `DEF-A2-018.md`
* Review fixes: `docs/team/results/area2_review_fixes.md`, `area2_review_probe_raw.txt` (`tests/team/api/review_probe.py`), `area2_run_machine_load.txt`, `area2_raw_output_before_review_fixes.txt`, `area2_api_junit_before_review_fixes.xml`
