# Area 2 summary: API & integration testing, automated test-data generation

Owner: area 2 (roll 24I-3118). System: BottleCRM / Django-CRM, Leads module (W1 create lead, W2 change status / convert), baseline `95ab5a7` (upstream f63fe8cf). All numbers below were read from files produced by the runs on 2026-11-24/25. The files are listed at the end.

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
| leads_create (POST, W1) | 33 | 195 | 99 | 294 |
| leads_partial_update (PATCH, W2) | 34 | 199 | 99 | 298 |
| leads_update (PUT, W2) | 34 | 199 | 99 | 298 |
| leads_list (GET) | 10 | 33 | 27 | 60 |
| leads_retrieve (GET id) | 1 | 4 | 0 | 4 |
| leads_destroy (DELETE) | 1 | 4 | 0 | 4 |
| **Total** | | **634** | **324** | **958** (565 expected accept, 393 expected reject) |

Generator unit tests: **56 passed** (`tools/datagen/tests/test_generate.py`). Business-rule limits, for example: probability -1/0/1 and 99/100/101; opportunity_amount -0.01/0.00/0.01 and 9999999999.98/9999999999.99/10000000000.00; decimal places 1/2/3; e-mail length 253/254/255.

## 3. API test run (`bash scripts/team/run_api_tests.sh`)

| Executed | Passed | Failed | Xfailed (known defects) | Wall time |
|---|---|---|---|---|
| 863 | 836 | 0 | 27 | 946.1 s (pytest), 948 s (script) |

Final run: 2026-11-25 00:44 (`area2_raw_output.txt`, HEAD 1b0e32b, same test code as 7196fa9). The 27 xfails are 8 generated BVA cases blocked by DEF-A2-001 (first/last name maxLength below/at, POST and PATCH) plus 19 weakness tests in `test_weaknesses.py` (19 functions, 21 tests; the other 2 are passing characterisation tests, `test_def001_patch_500_...` and `test_def007_...`). All are strict except the timing-dependent DEF-A2-016 race check. Earlier runs, kept as evidence: run 1 (2026-11-24 23:49): 862 tests, 836 passed, 26 xfailed. Run 2 (00:07): 1 failed, an XPASS(strict) of that race check, which is why it was made non-strict and a deterministic phone check was added (`area2_raw_output_run2_flaky.txt`). Run 3 (00:24) is discarded: by mistake two copies of the script ran at the same time and wrote into the same output files. One copy reported 836 passed / 27 xfailed, the other 835 passed / 1 failed (`ConnectionResetError 10054` on `test_dt1_access[GET-R8]` under the doubled load). The clean run 4 above replaced both. Per-function table: `area2_api_report.md`.

| Technique / level part | Executed tests |
|---|---|
| Generated EP + BVA, body (POST 294, PATCH 294, PUT BR fields 61) | 649 |
| Generated EP + BVA, query (60) and path (16) parameters | 76 |
| State transition (BR-03) | 30 |
| Decision table: DT-1 access (8 rules x GET/PATCH/DELETE) + DT-2 conversion (8 rules) | 32 |
| Repeated requests / idempotency | 9 |
| Authentication (6 credential variants x 6 operations) | 36 |
| Cross-workflow W1 <-> W2 | 7 |
| Supporting read-back status codes | 3 |
| Weakness evidence (`test_weaknesses.py`) | 21 |

Status-code coverage: every documented code of all 9 operations was observed (200/400/403 list and create; 200/403/404 reads and delete; 200/400/403/404 PATCH/PUT). The 500s observed on create / PATCH / DELETE come only from the defect cases (DEF-A2-001, DEF-A2-014).

## 4. API coverage criteria (details: `area2_api_coverage_matrix.md`)

| Criterion | Met |
|---|---|
| Every endpoint + method | 9/9 |
| Every documented status code | yes (table in report) |
| Every input parameter (body 33/34, query 10, path 1) | yes (custom_fields, is_converted excluded with reason) |
| EP every class, one invalid value per case / 3-point BVA every limit | yes (generated) |
| Every error response + schema | yes (`check_contract` on every response) |
| BR-01..BR-04 rejections | 4/4 |
| Invalid transitions (re-convert, converted -> any) | 13 disallowed cases, at least 1 per state |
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
| 005 | 5 different error envelopes | no common exception handler | Minor | client misreads errors | one envelope |
| 015 | Status blank/null accepted on update (outside BR-03) | model blank/null; `validate_status` guards converted only | Minor | undefined lead state (with DEF-A1-002) | refuse blank/null |
| 009 | PUT conversion needs e-mail in the body | rule implemented twice | Minor | conversion refused wrongly | single after-save check |
| 007 | Docs: 403 for hidden lead, API: 404 | docs not updated | Minor (doc) | test basis | fix docs |
| 017 | Debug HTML 500 pages (stack trace) | DEBUG on in the stack | Minor (env) | information disclosure | DEBUG off |
| 006, 008, 010, 011, 012, 016 | HTML 404 for non-UUID; website not a URL; paging defaults silently; `""` inconsistent; custom_fields unchecked; two messages for one rule | see records | Trivial | - | see records |

Pareto by category (17 records): input validation / unhandled exception 7 (001, 003, 004, 008, 010, 012, 014); API consistency / message quality 5 (005, 006, 009, 011, 016); documentation / spec mismatch 2 (007, 013); HTTP semantics 1 (002); business-rule implementation 1 (015); security configuration 1 (017). RCA (5 Whys + fishbone, corrective / preventive actions) for 001, 014 and 013: `area2_rca.md`.

## 6. Regeneration demo (`area2_regeneration_demo.md`)

| Changed constraint (in `openapi/demo_changed_spec.yaml`) | Generated cases changed | Tests failing against the real API (predicted / observed) |
|---|---|---|
| `probability.maximum` 100 -> 50 | 18 (6 per operation x POST/PATCH/PUT) | 6 / 6 (`maximum.above` = 51, `above_maximum` = 100) |
| `company_name.maxLength` 255 -> 100 | 12 (4 per operation) | 6 / 6 (`maxLength.above` = 101 chars, `too_long` = 200 chars) |
| **Total** | **30 of 958** | **12 / 12** (`12 failed, 51 passed`) |

## 7. Evidence files

* Spec: `openapi/leads_api.yaml`, `openapi/demo_changed_spec.yaml`, `openapi/upstream_live_schema.yml`; comparison `docs/team/results/area2_spec_comparison.md`
* Generator: `tools/datagen/generate.py`, `tools/datagen/README.md`, `tools/datagen/diff_cases.py`, `tools/datagen/tests/test_generate.py`, output `tools/datagen/out/*.json`, `tools/datagen/out_demo/*.json`
* Tests: `tests/team/api/` (`a2lib.py`, `conftest.py`, `test_generated_body.py`, `test_generated_params.py`, `test_state_transitions.py`, `test_decision_tables.py`, `test_idempotency.py`, `test_auth.py`, `test_cross_workflow.py`, `test_supporting_reads.py`, `test_weaknesses.py`, `make_report.py`, `pytest.ini`)
* Scripts: `scripts/team/run_api_tests.sh`, `scripts/team/ci_api.sh`
* Results: `docs/team/results/area2_raw_output.txt`, `area2_api_junit.xml`, `area2_datagen_junit.xml`, `area2_api_report.md`, `area2_observed_status_codes.json`, `area2_api_coverage_matrix.md`, `area2_regeneration_demo.md`, `area2_regeneration_diff.md`, `area2_regen_demo_output.txt`, `area2_regen_demo_junit.xml`, `area2_rca.md`, `area2_viva_notes.md`
* Defects: `docs/team/defects/DEF-A2-001.md` ... `DEF-A2-017.md`
