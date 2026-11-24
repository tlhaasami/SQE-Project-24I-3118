# Review fixes (teacher / strict-examiner findings G1-G4), 2026-11-25

Every number below was read from a file produced on 2026-11-25 by a real run against the live stack (API http://localhost:8000, UI http://localhost:5181). Old numbers are kept and labelled **before review fixes**. Nothing in the raw evidence of earlier runs was edited; earlier raw files are kept next to the new ones.

## G1 (S-09 / M-15): generated data, PUT, `is_converted`, `custom_fields`, xfail policy

### G1a: every generated PUT case runs

| | Before review fixes | After |
|---|---|---|
| PUT cases generated (`leads_update`) | 298 (294 body + 4 path) | 331 (327 body + 4 path) |
| PUT body cases executed | 61 (business-rule fields only, `PUT_FIELDS`) | **327 (all)**; `PUT_FIELDS` removed |
| PUT cases not executed | 233 (non-rule fields) | **0**; no exclusion needed |

How: `tests/team/api/test_generated_body.py::_run_update` sends, for PUT, a full valid base body (the lead's names, company, e-mail, `status=assigned`, `probability=10`, `opportunity_amount=100.00`, `is_active=true`) plus the one mutated field (or minus the omitted field). No generated class turned out to be inapplicable to PUT, so the coverage matrix has no exclusion rows. Running them found two things: first/last name maxLength below/at also give 500 on PUT (DEF-A2-001; the 4 PUT cases are now strict xfail), and a form / multipart PUT that does not send `is_active` sets it to `false` (**new DEF-A2-018**; the base body sends `is_active` so the generated cases test only their own field, and the defect has its own strict-xfail test).

### G1b: `is_converted` and `custom_fields` are generated

Spec `openapi/leads_api.yaml`:
* `LeadPatch.is_converted`: boolean, nullable, DRF-boolean semantics, `x-boolean-text`, `x-int-coded`, `x-encodings: [form, multipart]`, `x-effect-true: converts`, `x-effect-false: no_conversion`, `x-wrong-types {string_word: "abc", array: [1]}`, `x-weakness: DEF-A1-001`. PATCH/PUT request bodies now also document `application/x-www-form-urlencoded` and `multipart/form-data`.
* new `LeadPut` = `LeadWrite` + `is_converted` with `x-ignored` (PUT does not read it: real behaviour, verified for 22 values).
* `LeadWrite.custom_fields`: object, nullable, `x-unknown-keys: drop`, `x-string-encoded`, `x-wrong-types` (array `[1]`, integer `5`, `true`, non-JSON string, `[]`, `false`). No BVA: no size limit in the spec (reason recorded in the spec description and generator).
* New error shape documented: `CustomFieldsError` (`errors.custom_fields` is an object), found by `check_contract` on the real 400 (DEF-A2-005 (f)).

Generator `tools/datagen/generate.py`: new classes `text_true` / `text_false`, `int_true` / `int_false`, 3-point BVA on the boolean-integer domain {0, 1} (-1/0/1 and 0/1/2), `<encoding>_text_*` and `<encoding>_empty` with a case key `encoding`, `wrong_type_<name>`, `x-ignored`, object classes. JSON cases that existed before are byte-identical (checked: 0 changed, 0 removed; only added ids). Generator unit tests: 56 -> **60** (4 new: boolean text/int/encodings, ignored, object/wrong types, real spec).

| Generated cases | Before review fixes | After |
|---|---|---|
| leads_create (POST) | 294 (195 EP / 99 BVA) | **305** (206 / 99) |
| leads_partial_update (PATCH) | 298 (199 / 99) | **337** (232 / 105) |
| leads_update (PUT) | 298 (199 / 99) | **331** (232 / 99) |
| leads_list / retrieve / destroy | 60 / 4 / 4 | 60 / 4 / 4 |
| **Total** | **958** (634 EP, 324 BVA) | **1041** (711 EP, 330 BVA; 626 accept, 415 reject) |

Tests consume only generator output (`a2lib.params_from`). DEF-A1-001 on the real API (raw: `area2_review_probe_raw.txt` section 1): PATCH `is_converted` = JSON `"false"` / `"0"`, form `false` / `0`, multipart `false` / `0`, and `"abc"`, `[1]`, `-1`, `2` all **convert the lead**; these 10 generated cases are strict xfail (`raises=AssertionError`, reason "DEF-A1-001"). The correct cases (true, "true", "1", 1, form/multipart "true"/"1" convert; false, 0, null, "" do not) pass and read back status, message and the created Account. DEF-A2-012 now has 9 generated reproductions (wrong types `"not-an-object"`, `[]`, `false` accepted on POST, PATCH, PUT).

### G1c: xfail policy

* Every xfail in `tests/team/api` is now `strict=True, raises=AssertionError` (generated cases via `a2lib.KNOWN_DEFECTS`, weakness tests via `test_weaknesses.xfail`). A ConnectionError, timeout, KeyError or jsonschema error is reported as a failure, not as an expected failure.
* The non-strict `test_def016_one_message_per_rule` (6-thread race, XFAIL in run 1, XPASS in run 2) is replaced by a **deterministic strict xfail**: `k.<tok>@example.com` then the Kelvin-sign address `K.<tok>@example.com` passes the serializer pre-check (`UPPER()` compare) and hits the DB constraint (`Lower()`), so the IntegrityError handler and its different message are reached every time without a race (5/5 repeated runs XFAIL; raw `area2_review_probe_raw.txt` section 4).
* The duplicate-email race check `test_idempotency.py::test_concurrent_creates_same_email` stays as it was: it asserts only the deterministic outcome (exactly 1 x 200, 5 x 400, 1 lead stored).

### G1d: full re-run (`bash scripts/team/run_api_tests.sh`)

Two full runs of `bash scripts/team/run_api_tests.sh`, identical results:
* run 1: 2026-11-25 03:29:32-03:47:06 +0500, working tree before the commit, 1051.9 s (`area2_raw_output_review_run1.txt`, `area2_api_junit_review_run1.xml`, `area2_api_report_review_run1.md`);
* run 2 (**final**, current `area2_raw_output.txt`, `area2_api_junit.xml`, `area2_api_report.md`, `area2_observed_status_codes.json`): 2026-11-25 03:52:50-04:06 +0500 at HEAD `f6a7ec0` plus a `conftest.py` guard, 783.1 s. Run 2 was needed because the regeneration-demo subset run after run 1 overwrote `area2_observed_status_codes.json` with its subset; `conftest.py` now writes that file only when `A2_FULL_RUN=1` (set by `run_api_tests.sh`).

Machine load at the start of both runs: `area2_run_machine_load.txt` (another workstream's `area1-mutmut` container(s) and an unrelated CI container were busy; an idle machine could not be arranged; no failure or timeout occurred).

| | Before review fixes (run 4, 2026-11-25 00:44) | After (review-fix runs 1 and 2) |
|---|---|---|
| Generated cases | 958 | **1041** |
| Generated cases executed | 725 | **1041** (all; 1010 passed, 31 strict xfail) |
| API tests executed | 863 | **1181** |
| Passed | 836 | **1129** |
| Failed | 0 | **0** |
| Xfailed | 27 (1 non-strict) | **52** (all strict, `raises=AssertionError`) |
| pytest wall time | 946.1 s | 1051.9 s / 783.1 s |
| Generator unit tests | 56 passed | **60 passed** |

Executed generated body cases: POST 305 (298 passed + 7 xfail), PATCH 333 (316 + 17), PUT 327 (320 + 7); query 60 and path 16 all passed. The 52 xfails: DEF-A2-001 12 generated (first/last name maxLength below/at x POST/PATCH/PUT), DEF-A1-001 10 generated (`is_converted`), DEF-A2-012 9 generated (`custom_fields`), and 21 weakness tests (`test_weaknesses.py`: 20 functions / 23 tests, 2 passing characterisation tests).

Coverage matrix: `area2_api_coverage_matrix.md` (C1, C3, C4, C5, C8, C14, section 3 updated; no exclusions). Summary: `area2_summary.md`.

## G2 (S-13): state transitions and BR-01 BVA wording

* Unit and API level now say the same: disallowed transitions exist only **out of `converted`** (API: 9 tests = re-convert via PATCH status / PATCH is_converted / PUT, converted -> 4 open states and `""` via PATCH, converted -> assigned via PUT). Open state -> `"won"` is an enum-validation EP case, not a transition (test renamed `test_enum_validation_open_status_to_unknown_value`, marked `ep`). Blank / null status accepted = DEF-A2-015 / DEF-A1-002. Before review fixes the area-2 docs said "13 disallowed, at least 1 per state". Changed: `area2_api_coverage_matrix.md` (C8, FR-09 row, section 3 counts, transition table), `area2_summary.md`, `test_state_transitions.py` docstring.
* BR-01 amount upper limit: 3 points 9999999999.98 / 9999999999.99 / 10000000000.00 (checked in `tools/datagen/out/leads_{create,partial_update,update}.json`, `opportunity_amount.BVA.maximum.below/at/above`). The only document that listed 2 points, `docs/team/00_system_and_scope.md` BR-01, is corrected (area-2 docs already listed 3).

## G3 (M-13): like-for-like accessibility

Lighthouse 13.6.0 (accessibility, best practices, SEO) and axe were re-run on **:5181** (stack frontend after the restart, serving fix 36e7a6a; `<main>` present: axe `landmark-one-main` and `region` pass, Lighthouse `landmark-one-main` = 1), with the existing tools (`tests/team/e2e/tools/lighthouse_run.mjs`, `specs/a11y_axe.spec.ts`, `tools/a11y_merge.mjs` with new `A11Y_RUNS` / `A11Y_COMPARE_OUT` options).

| Screen | LH accessibility before (:5181) -> after (:5181) | Best practices | SEO | axe rules / nodes |
|---|---|---|---|---|
| create | 93 -> 100 | 100 -> 100 | 50 -> 50 | 3 / 18 -> 0 / 0 |
| detail | 94 -> 100 | 100 -> 100 | 50 -> 50 | 3 / 12 -> 0 / 0 |
| edit | 93 -> 100 | 100 -> 100 | 50 -> 50 | 3 / 17 -> 0 / 0 |

Same as the earlier "after (:5190)" run, which is kept. Evidence: `docs/team/results/area3a_after_restart_5181_review/` (raw reports, consoles, README), `area3a_a11y_compare_5181_like_for_like.{md,json}`; `area3a_a11y_compare.md` and `area3a_summary.md` point to it.

## G4 (S-14 / M-12): access-decision counts

From `area3b_raw/security/access_checks.json` (unchanged): 12 checks, all PASS = **5 allowed** (AC-01, 02, 04, 07, 10), **6 denied** (AC-03, 05, 06, 09, 11, 12), **1 mixed list check** (AC-08). Role decisions (authenticated ADMIN / USER): 10 (5 allowed, 4 denied, 1 mixed; 5 UI, 5 API). Anonymous: 2 (AC-11 API, AC-12 UI), both denied; they test authentication, not a role. By channel: 6 UI, 6 API. Per role: USER 3 allowed / 4 denied, ADMIN 2 allowed / 0 denied. Before review fixes the documents said "6 allowed, 6 denied, across ADMIN and USER". Corrected in `area3b_security.md`, `area3b_summary.md`, `mgmt/04_exit_criteria.md` (EC-5 now "Partly": no denied case for ADMIN), `mgmt/10_viva_prep.md`.

## New / updated defect records

* **DEF-A2-018 (new, Minor)**: form / multipart PUT without `is_active` sets it to `false`.
* DEF-A1-001: API-level reproduction added (JSON clients affected too).
* DEF-A2-005: sixth shape (custom_fields nested object).
* DEF-A2-012: generated on POST/PATCH/PUT; expectation narrowed to wrong types (unknown keys are dropped by documented design).
* DEF-A2-016: deterministic reproduction.

## Not done here (needs the coordinator)

* `scripts/team/build_mgmt_artifacts.py` / `build_traceability.py` were not re-run: the run fails on `DEF-A1-004` (a record another workstream is adding, not yet in the script's `CATEGORY` map), and the traceability build would pick up that workstream's in-progress area-1 results. `DEF-A2-018` is already added to the script's maps. After both workstreams finish, re-run both scripts so the defect log, Pareto, metrics and the "35 defect records" counts in `mgmt/*.md` and `README_TEAM.md` become 37 (36 + DEF-A1-004).
* The PDF report (`docs/team/report/build/`) was not rebuilt.
* Commit hygiene: commit `82f2c06` (G3/G4) also contains four `.github/workflows/* -> .github/workflows-upstream-disabled/*` renames that another workstream had staged at that moment, and commit `f6a7ec0` (G1/G2) contains that workstream's concurrent edits to `docs/team/00_system_and_scope.md` (scope / MCC paragraphs) besides the BR-01 BVA line of this fix. Nothing was pushed; the content is that workstream's, only the commit boundary is shared.

## Evidence

* Spec / generator: `openapi/leads_api.yaml`, `openapi/demo_changed_spec.yaml` (same 2 demo changes on the new spec), `tools/datagen/generate.py`, `tools/datagen/README.md`, `tools/datagen/tests/test_generate.py`, `tools/datagen/out*/`
* Tests: `tests/team/api/a2lib.py`, `test_generated_body.py`, `test_weaknesses.py`, `test_state_transitions.py`, `make_report.py`, `review_probe.py`
* Raw: `docs/team/results/area2_raw_output.txt`, `area2_api_junit.xml`, `area2_datagen_junit.xml`, `area2_api_report.md`, `area2_observed_status_codes.json`, `area2_review_probe_raw.txt`, `area2_run_machine_load.txt`, review-fix run 1: `area2_*_review_run1.*`; before review fixes: `area2_raw_output_before_review_fixes.txt`, `area2_api_junit_before_review_fixes.xml`
* Regeneration demo re-run: `openapi/demo_changed_spec.yaml` rebuilt from the new spec + the same 2 changes, `tools/datagen/out_demo/`, `area2_regeneration_diff.md` (30 of 1041 changed), `area2_regen_demo_output.txt` / `area2_regen_demo_junit.xml` (12 failed / 51 passed = 12/12 predicted), `area2_regeneration_demo.md`.
