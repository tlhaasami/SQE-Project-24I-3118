# Area 2 viva cheat-sheet: API testing and data generation

## The chain in one line
`openapi/leads_api.yaml` (the contract, checked against the running API) → `tools/datagen/generate.py` (EP classes + 3-point BVA per input, with expected outcomes) → `tools/datagen/out/*.json` → `tests/team/api/test_generated_*.py` (parametrised only from the JSON) → read-back assertions and a contract check of every response against the same spec.

## Commands
```bash
bash scripts/team/run_api_tests.sh                 # everything: venv, spec check, tokens, generate, tests, report
python tools/datagen/generate.py                   # regenerate after a spec change
git diff --stat tools/datagen/out                  # what changed in the data
python tools/datagen/diff_cases.py <before_dir> <after_dir>   # case-by-case diff
cd tests/team/api && .venv/Scripts/python -m pytest -k "probability" -q          # rerun a subset
cd tests/team/api && .venv/Scripts/python -m pytest -m BR_01 -q                   # all tests of one rule
cd tests/team/api && .venv/Scripts/python -m pytest "test_generated_body.py::test_create_ep_bva[leads_create.probability.BVA.maximum.above]" -v
```
Tokens expire after 1 h. The fixtures re-mint them automatically (`a2lib.fresh_seed()` runs `scripts/team/seed_team_data.sh --tokens`).

## Live task: "the spec changed" / "the business rule changed"
1. **Edit the spec.** For example, `components.schemas.LeadWrite.properties.probability.maximum: 80`. Validate it: `python -c "from openapi_spec_validator import validate; from openapi_spec_validator.readers import read_from_filename as r; validate(r('openapi/leads_api.yaml')[0])"`.
2. **Predict.** The generator derives, for each changed keyword, 3 BVA points (limit-1, limit, limit+1) and the EP representatives (mid value, above-maximum = max+50, too_long = 2 x maxLength). Cases whose *expected* outcome flips (or whose value moves into or out of the real API's valid range) fail while the code is unchanged. Example: probability max 100→80 means 81 (BVA above) and 130 (EP above_maximum = max+50) are now expected "reject". The API accepts 81 but still refuses 130 (> 100), so only the 81 case fails: 1 case x 3 operations (POST, PATCH, PUT) = 3 failures. 79/80, the valid case 40 and 130 still pass. With max 100→50 (the demo), above_maximum = 100 is legal in the API, so 2 cases per operation fail. A change of a *minimum* moves the -1/0/1 points instead.
3. **Regenerate**: `python tools/datagen/generate.py`, then `git diff tools/datagen/out`.
4. **Run**: `bash scripts/team/run_api_tests.sh -k probability` (or the full run). The failures are exactly the predicted ids.
5. **Pipeline gate**: the API job (`scripts/team/ci_api.sh`) exits non-zero on any failure or any XPASS (strict xfail). So a spec change with no code change is blocked, and a code change with no spec change is blocked as well (the spec-derived tests fail).
6. **If the business rule really changes in code** (for example the serializer `max_value=80`): change the code and the spec together. Everything passes again, and no test file changes.

Worked, executed example: `docs/team/results/area2_regeneration_demo.md` (probability max 100→50, company_name maxLength 255→100: 30 cases changed, 12 predicted failures, 12 observed).

## Explaining a test's assertions (example: `leads_create.probability.BVA.maximum.above`)
* The value 101 comes from the generator (`maximum: 100` + 1), expected `reject`, status 400.
* Assertions: (1) HTTP 400; (2) the response matches the spec's 400 schema (`check_contract`); (3) `probability` is named in `errors`; (4) **read-back**: `GET /api/leads/?search=<token>` as ADMIN finds no lead, so nothing was stored.
* For an accept case (100): 200, then `GET /api/leads/<id>/` returns `probability == 100` and `created_by == caller`. The lead is deleted in teardown.
* For W2 (PATCH) cases: a fresh lead is created, the lead is read before and after, and for a rejection the whole `lead_obj` must be identical (including `updated_at`). For an accept, only the sent field (and derived currency/status) may differ.

## Vocabulary of the generator
EP classes: `valid`, `null`, `empty_string`, `wrong_type`, `too_long`, `out_of_enum`, `wrong_case`, `malformed_*`, `pattern_mismatch`, `non_integer`, `non_numeric`, `not_finite`, `below_minimum`, `above_maximum`, `too_many_decimal_places`, `impossible_date`, `wrong_format`, `missing_conditionally_required` / `blank_conditionally_required` (e-mail for conversion), `duplicate` (BR-04), `malformed_item`, `unknown_id`, path `foreign_lead`. BVA classes: `minLength`, `maxLength`, `minimum`, `maximum`, `decimal_places`, `day_minimum`, `day_maximum`, `month_maximum`, each with points `below` / `at` / `above`. Vendor keys: `x-blank`, `x-wrong-type`, `x-unique`, `x-required-if`, `x-max-digits`, `x-decimal-places`, `x-out-of-range`, `x-unknown-enum`, `x-datagen` (see `tools/datagen/README.md`).

## Why counts look the way they do
* Every case is counted once within the API level. A generated EP `empty_string` and the BVA `minLength.below` (length 0) of `first_name` are different techniques and have different ids. Both are executed and both are counted, each once.
* PUT runs **all** its generated body cases (327) since the review fixes: each sends a full valid base body plus the one mutated field. Before review fixes it ran only the business-rule fields (61 of 298); that gap was a review finding (G1a) and running the rest found DEF-A2-018 and the PUT side of DEF-A2-001.
* `custom_fields` and `is_converted` are generated since the review fixes (before: excluded with `x-datagen: skip`). `is_converted` is exactly the input of Major DEF-A1-001: the generated PATCH cases "false" / "0" (JSON, form, multipart), "abc", [1], -1 and 2 convert the lead on the real API and are strict xfail; PUT ignores the flag (generated with `x-ignored`). See `area2_review_fixes.md`.
* Every xfail is `strict=True, raises=AssertionError`: an exception other than a failed assertion (crash, ConnectionError, timeout) is a real failure, never an expected one.

## Defects to know (details in docs/team/defects/DEF-A2-*.md)
* **001 (major)**: first + last name > 255 characters gives 500 (`common/signals.py` activity name). The PATCH is committed anyway and the lead cannot be deleted.
* **014 (major)**: a JSON array body gives 500 (`converts()` runs before validation).
* **013 (major)**: the upstream OpenAPI is wrong (probability int32, negative amounts, no PATCH in `schema.yml`, no 4xx responses). That is why we wrote our own spec.
* 002: 403 instead of 401. 003: unknown assignee silently dropped. 004: `{}` creates a lead. 005: five error envelopes. 015: blank/null status on update (with DEF-A1-002).
* Strict xfail: the test asserts the desired behaviour. The run stays green while the defect is open, and it fails (XPASS) when somebody fixes the defect, which forces an update of the record.
