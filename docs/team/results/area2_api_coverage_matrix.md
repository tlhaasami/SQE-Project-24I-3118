# Area 2: API coverage criteria matrix

The test ids are pytest node ids under `tests/team/api/`. Generated ids follow `<operationId>.<input>.<EP|BVA>.<class>[.<point>]` and come from `tools/datagen/out/*.json`. Totals per test function and pass/fail come from the last full run: `area2_api_report.md` and `area2_api_junit.xml`. Every test also calls `check_contract()`, which asserts that the status code is documented for the operation in `openapi/leads_api.yaml` and that the JSON body validates against the documented schema.

## 1. API coverage criteria

| # | Criterion | How it is met | Test ids (count) | Covered |
|---|---|---|---|---|
| C1 | Every endpoint + method of W1/W2 | GET/POST `/api/leads/`; GET/PATCH/PUT/DELETE `/api/leads/{id}/`; supporting GET `/api/accounts/{id}/`, `/api/contacts/{id}/`, `/api/opportunities/{id}/` | `test_generated_params.py::test_list_query_param` (60), `test_generated_body.py::test_create_ep_bva` (305), `::test_patch_ep_bva` (333), `::test_put_ep_bva` (327; before review fixes 61), `test_generated_params.py::test_path_id` (16, GET/PATCH/PUT/DELETE), `test_supporting_reads.py` (3) | 9/9 operations |
| C2 | Every documented status code per operation | 200, 400, 403, 404 as documented; observed pairs written to `area2_observed_status_codes.json` and tabulated in `area2_api_report.md` ("Documented status codes observed") | 400: generated reject cases; 403: `test_auth.py` (36) + DT-1 R7; 404: `test_path_id`, DT-1 R8, `test_repeated_delete`, `test_supporting_reads` | all documented codes observed (see report) |
| C3 | Every input parameter (body, query, path) | Generator covers 34 body inputs of POST (incl. `custom_fields`), 35 of PATCH and PUT (+ `is_converted`; on PUT it is ignored by the API and generated with `x-ignored`), 10 query parameters of the list, the `{id}` path parameter of 4 operations. **No exclusions** (before review fixes `custom_fields` and `is_converted` were excluded). No generated class was inapplicable to an operation, so there is no exclusion list | generated cases (1041 generated, **1041 run**, see section 3) | 100 % of inputs |
| C4 | EP: every valid and invalid class, one invalid value per case | Generator classes (see `tools/datagen/README.md`); each invalid case changes exactly one field of an otherwise valid body (PUT: a full valid base body + the one mutated field); `is_converted` text / int / null / "" / wrong types and form / multipart encodings; `custom_fields` object / JSON text / wrong types | `*.EP.*` ids | yes |
| C5 | 3-point BVA on every limit | minLength, maxLength, minimum, maximum, decimal places, calendar day/month, query limit/offset, `is_converted` 0/1 integer domain (-1/0/1, 0/1/2): below / at / above. No BVA for `custom_fields` (no size limit in the spec) | `*.BVA.*` ids | yes |
| C6 | Every error response and its body | 400 (`ValidationError`, `BareFieldErrors`, `Detail`), 403 (`Detail`, `DeleteForbidden`), 404 (`Detail`, HTML for non-UUID, opportunity envelope) validated by `check_contract` | all reject cases; `test_auth.py`; `test_dt1_access[...R7]`; `test_path_id[...malformed]` | yes |
| C7 | Business-rule rejections BR-01..BR-04 | BR-01: probability / amount BVA (create, patch, put); BR-02: DT-1 (access), DT-2 (conversion precondition); BR-03: state transitions; BR-04: duplicate class + idempotency | see section 2 | 4/4 |
| C8 | Invalid state transitions | Disallowed transitions exist only OUT OF `converted` (same model as the unit level, `area1_summary.md`: "converted is the only state with disallowed transitions"): converted -> converted (PATCH status, PATCH is_converted, PUT), converted -> assigned / in process / recycled / closed / "" (PATCH), converted -> assigned (PUT). Open state -> "won" is NOT a transition test: "won" is no state, so it is an enum-validation EP case (`test_enum_validation_open_status_to_unknown_value`, 4). Blank / null status from an open state is accepted: defect DEF-A2-015 / DEF-A1-002 (`test_def015`, strict xfail) | `test_state_transitions.py::test_disallowed_*` (9) | every disallowed transition of the machine (all leave `converted`) |
| C9 | Repeated requests / no duplicates | same create x2 (exact, upper case, by ADMIN, by USER2 mixed case); 6 concurrent creates -> 1 lead; re-convert x3 -> 1 deal; identical PATCH x3; DELETE x2 | `test_idempotency.py` (9), `test_state_transitions.py::test_disallowed_reconvert` (3) | yes |
| C10 | Role checks (ADMIN vs USER, other user's lead, delete permission) | DT-1 8 rules x GET/PATCH/DELETE; foreign lead via path parameter; assignee delete 403 | `test_decision_tables.py::test_dt1_access` (24), `test_path_id[*foreign_lead]` (4), `test_cross_workflow.py::test_x7_*` | yes |
| C11 | Unauthenticated / malformed token | 6 credential variants x 6 operations | `test_auth.py::test_bad_credentials` (36) | yes |
| C12 | Read-back of the shared record after every success and rejection | W1 accept: GET lead + field value + creator; W1 reject: ADMIN search by test token finds nothing; W2 accept: GET, sent field stored, other fields unchanged; W2 reject: whole `lead_obj` identical; conversion: Account/Contact/Opportunity GET and opportunity count per account; auth / role refusals: lead unchanged | in every test function above | yes |
| C13 | Cross-workflow checks | W1 create -> W2 update by ADMIN -> W1 read/list; W1 -> W2 convert -> list exclusion + Account/Contact/Opportunity from lead fields; e-mail uniqueness after conversion; close/recycle moves between lists; e-mail change frees the old address; e-mail needed before conversion; assignee edits / cannot delete | `test_cross_workflow.py::test_x1..x7` (7) | yes |
| C14 | Endpoint weaknesses reported | 18 defect records `docs/team/defects/DEF-A2-001..018.md` (018 found by the review-fix run); executable evidence; every xfail `strict=True, raises=AssertionError` | `test_weaknesses.py` (20 functions, 23 tests) + `a2lib.KNOWN_DEFECTS` (31 generated cases: DEF-A2-001 12, DEF-A1-001 10, DEF-A2-012 9) | yes |

## 2. Traceability to FR / BR (pytest markers)

Markers: `-m FR_04`, `-m BR_01`, etc. Generated cases inherit the ids from `x-requirements` / `x-business-rules` on the spec element they test.

| Id | Tests (main) |
|---|---|
| FR-01 create | `test_create_ep_bva[*]`, `test_x1`, `test_def004`, `test_def008`, `test_def012` |
| FR-02 no / bad token refused | `test_auth.py` (36), `test_def002`, `test_supporting_reads` |
| FR-03 visibility | `test_dt1_access[*R6/R7/R8]`, `test_list_query_param[*]`, `test_x7` |
| FR-04 numeric validation | `*.probability.*`, `*.opportunity_amount.*` (create/patch/put) |
| FR-05 e-mail unique | `*.email.EP.duplicate`, `test_repeated_create_same_email` (4), `test_concurrent_creates_same_email`, `test_x3`, `test_x5` |
| FR-06 status enum, converted needs e-mail | `*.status.*`, `leads_create.email.EP.missing_conditionally_required`, `test_initial_state_converted_on_create` |
| FR-07 source | `*.source.*` |
| FR-08 status changes | `test_allowed_open_to_open` (12), `test_x4`, `test_repeated_identical_patch_is_idempotent` |
| FR-09 refused update leaves lead unchanged | all `test_patch_ep_bva` / `test_put_ep_bva` reject cases, `test_enum_validation_open_status_to_unknown_value` (EP) |
| FR-10 conversion | `test_allowed_open_to_converted` (4), `test_disallowed_reconvert` (3), `test_disallowed_converted_to_other` (5), `test_x2`, `test_reconvert_twice_creates_one_deal`, `test_supporting_reads` |
| FR-11 conversion refusals | `test_dt2_conversion` (8), `leads_partial_update.email.EP.blank_conditionally_required`, `test_x6` |
| FR-12 who may update | `test_dt1_access`, `test_path_id[*foreign_lead]`, `test_def007` |
| FR-13 who may delete | `test_dt1_access[DELETE-*]`, `test_repeated_delete`, `test_x7` |
| BR-01 limits | `-m BR_01`: probability BVA -1/0/1, 99/100/101; amount -0.01/0.00/0.01, 9999999999.98/.99/10000000000.00, decimal places 1/2/3, for POST, PATCH and PUT |
| BR-02 decisions | `-m BR_02`: DT-1 (24), DT-2 (8), path `foreign_lead` (4) |
| BR-03 state machine | `-m BR_03`: `test_state_transitions.py` (30), `test_def015` |
| BR-04 uniqueness | `-m BR_04`: duplicate classes (3), `test_idempotency.py`, `test_x3`, `test_x5` |

## 3. Executable cases per technique (each counted once within the API level)

| Technique | Source | Executed tests |
|---|---|---|
| EP + BVA (generated) on body inputs | `tools/datagen/out/leads_create.json`, `leads_partial_update.json`, `leads_update.json` (all cases) | 305 + 333 + 327 = 965 (before review fixes 294 + 294 + 61 = 649) |
| EP + BVA (generated) on query / path parameters | `leads_list.json`; path cases of 4 operations | 60 + 16 = 76 |
| State transition (BR-03) | `test_state_transitions.py` | 30 (16 allowed transitions + 9 disallowed transitions out of `converted` + 4 enum-validation EP cases open -> "won" + initial converted; before review fixes this said "13 disallowed", which counted the 4 EP cases as transitions) |
| Decision table (BR-02) | `test_decision_tables.py` | DT-1 8 rules x 3 actions = 24; DT-2 8 rules = 8 |
| Idempotency / repeated requests | `test_idempotency.py` | 9 |
| Authentication (FR-02) | `test_auth.py` | 36 |
| Cross-workflow | `test_cross_workflow.py` | 7 |
| Supporting read-back codes | `test_supporting_reads.py` | 3 |
| Weakness evidence | `test_weaknesses.py` | 23 (21 strict xfail + 2 passing characterisation tests: DEF-A2-001 PATCH commit, DEF-A2-007 docs) |
| **Total API level** | | **1181** (1129 passed, 52 strict xfail, 0 failed; before review fixes 863) |

The generated data has 1041 cases and **all 1041 are executed** (1010 passed, 31 strict xfail). Before review fixes 958 were generated and 725 run: the 233 PUT cases of non-rule fields were not executed. Generator unit tests (`tools/datagen/tests`, 60; before 56) are separate. They test the tool, not the API.

### Decision tables

DT-1 (BR-02a, `has_lead_access` / `may_delete_lead`). C1 = actor is ADMIN, C2 = actor is the creator, C3 = actor is an assignee. The superuser condition cannot be set through the API for the team org and is covered at unit level.

| Rule | C1 | C2 | C3 | GET | PATCH | DELETE |
|---|---|---|---|---|---|---|
| R1 | T | T | F | 200 | 200 | 200 |
| R2 | T | T | T | 200 | 200 | 200 |
| R3 | T | F | T | 200 | 200 | 200 |
| R4 | T | F | F | 200 | 200 | 200 |
| R5 | F | T | T | 200 | 200 | 200 |
| R6 | F | T | F | 200 | 200 | 200 |
| R7 | F | F | T | 200 | 200 | 403 |
| R8 | F | F | F | 404 | 404 | 404 |

DT-2 (BR-02b, conversion). C1 = already converted, C2 = e-mail present after the save, C3 = a same-named Account exists that the converter cannot open (always F for an ADMIN). R4 ("no e-mail" and "foreign account" together) records the 400 without fixing which reason is reported.

| Rule | Converter | C1 | C2 | C3 | Expected |
|---|---|---|---|---|---|
| R1 | USER | F | T | F | 200 converted |
| R2 | USER | F | F | F | 400 `email` |
| R3 | USER | F | T | T | 400 `status` (account) |
| R4 | USER | F | F | T | 400 |
| R5 | USER | T | T | F | 400 `status` (already converted) |
| R6 | ADMIN | F | T | (T for USER) | 200, into the existing account |
| R7 | ADMIN | F | F | F | 400 `email` |
| R8 | ADMIN | T | T | F | 400 `status` |

### State transitions (BR-03)

| From \ To | assigned | in process | recycled | closed | converted | not a state ("won": enum EP case, not a transition) |
|---|---|---|---|---|---|---|
| assigned | - | 200 | 200 | 200 | 200 (+A/C/O) | 400 |
| in process | 200 | - | 200 | 200 | 200 (+A/C/O) | 400 |
| recycled | 200 | 200 | - | 200 | 200 (+A/C/O) | 400 |
| closed | 200 | 200 | 200 | - | 200 (+A/C/O) | 400 |
| converted | 400 | 400 | 400 | 400 | 400 (PATCH status, is_converted, PUT) | 400 ("" too) |

Initial state `converted` on create: 200, exactly one opportunity. A blank or null status is accepted on create and update (DEF-A1-002 / DEF-A2-015). That status is outside the machine. Disallowed transitions are therefore the 9 cells/variants leaving `converted` (row 5); the "won" column is input validation (EP), which is why unit level (5 disallowed pairs, all out of `converted`) and API level do not contradict each other.
