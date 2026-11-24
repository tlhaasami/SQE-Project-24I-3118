# tools/datagen: spec-driven EP / BVA test-data generator (area 2)

`generate.py` reads an OpenAPI 3 spec (default `openapi/leads_api.yaml`) and writes one JSON file per operation to `tools/datagen/out/` plus `summary.json`. The API tests in `tests/team/api/` are parametrised **only** from these files (`a2lib.params_from(<operationId>)`). No test value is copied by hand.

```bash
python tools/datagen/generate.py                                   # spec -> tools/datagen/out/
python tools/datagen/generate.py --spec openapi/demo_changed_spec.yaml --out tools/datagen/out_demo
python -m pytest tools/datagen/tests -q                            # unit tests of the generator (no network)
```

Only PyYAML is needed. `scripts/team/run_api_tests.sh` runs the generator before every test run, so a changed spec always means changed test data.

## What it generates for each input

The inputs are the request-body properties (`allOf` merged, `$ref` resolved), the query parameters and the path parameters of every operation that has no `x-datagen: {skip: ...}`.

| Schema feature | EP classes (valid / one invalid value each) | 3-point BVA |
|---|---|---|
| every field | `null` (accept if `nullable`), `wrong_type` (value from `x-wrong-type`) | |
| string | `valid`, `empty_string` (accept/reject from `x-blank`; default reject only if `minLength >= 1`), `too_long` (2 x maxLength) | minLength-1/min/min+1, maxLength-1/max/max+1 |
| `format: email` | `valid`, `malformed_no_at`, `malformed_no_tld`, `too_long` | 253/254/255 chars, built with RFC-valid labels so only the length decides |
| `format: uri` | `valid`, `malformed_uri`, `too_long` | max-1/max/max+1 chars |
| `pattern` | `valid`, `pattern_mismatch`, `too_long` | lengths from minLength/maxLength |
| `enum` | every member (or first/middle/last if more than 6), `out_of_enum`, `wrong_case` | (no reachable length limit) |
| integer | `valid` (mid-range), `non_integer` (x.5), `below_minimum`, `above_maximum` | min-1/min/min+1, max-1/max/max+1 |
| `format: decimal` | `valid`, `non_numeric`, `not_finite` (NaN), `too_many_decimal_places`, `below_minimum`, `above_maximum` | min-step/min/min+step, max-step/max/max+step (step = 10^-places; max from `maximum` or `x-max-digits`), decimal places p-1/p/p+1 |
| `format: date` | `valid`, `wrong_format`, `impossible_date` (30 Feb) | day 0/1/2, day 27/28/29 of Feb 2027, month 11/12/13 |
| boolean | `true`, `false` | |
| boolean + `x-boolean-text` | `text_true` ("true", "1"), `text_false` ("false", "0") with the effect from `x-effect-true` / `x-effect-false` | |
| boolean + `x-int-coded` | `int_true` (1), `int_false` (0) | integer domain {0, 1}: -1/0/1 and 0/1/2 (-1 and 2 reject) |
| boolean + `x-encodings: [form, multipart]` | `<enc>_text_true` / `<enc>_text_false` ("true", "1", "false", "0") and `<enc>_empty` sent in that body encoding (case key `encoding`) | |
| any + `x-wrong-types: {name: value}` | one `wrong_type_<name>` class per entry (reject) | |
| any + `x-ignored: reason` | every class above expected **accept** with effect `x-effect-false` (the operation ignores the property) | no BVA (no limit applies) |
| object | `valid.empty` ({}), `valid.unknown_key` (`x-unknown-keys: drop`, effect `stored_empty`), `valid.json_text` (`x-string-encoded`) | none: no minProperties / maxProperties |
| array of uuid | `valid` (runtime value `x-runtime-valid`), empty list, `malformed_item`, `unknown_id` (accepted, effect `ignored`) | |
| `x-required-if` | `missing_conditionally_required` (field omitted, trigger set) or, with `evaluated: after-save`, `blank_conditionally_required` | |
| `x-unique` | `duplicate` (`$dup_upper`: an existing value in upper case) | |
| query integer + `x-out-of-range` | `valid`, `wrong_type` (accept with effect `default`, or reject) | as integer, out-of-range points get effect `default` / `clamp` or reject |
| query enum + `x-unknown-enum` | members, `out_of_enum` (reject, or accept with effect `ignore` / `empty`) | |
| query uuid / date / text | `valid`, `malformed`, `unknown_id`; date classes and calendar BVA; `no_match`, blank | |
| path uuid | `valid` (`$own_lead`), `malformed` (404), `unknown_id` (404), `foreign_lead` (404, BR-02) | |

Every case is one JSON object:

```json
{"id": "leads_create.probability.BVA.maximum.above", "operation": "leads_create", "method": "POST",
 "path": "/api/leads/", "location": "body", "field": "probability", "technique": "BVA",
 "class": "maximum", "value": 101, "omit": false, "extra": {}, "expected": "reject",
 "expected_status": 400, "effect": null, "limit": 100, "point": "above",
 "rules": ["BR-01"], "requirements": ["FR-04"], "weakness": null, "note": "101 vs maximum 100"}
```

Runtime placeholders resolved by the tests (`tests/team/api/conftest.py::resolve`): `XUIDXUID` (replaced by 8 random hex characters, so lengths stay exact and e-mails stay unique), `$profile.<user>`, `$random_uuid`, `$dup` / `$dup_upper` (the test first creates a lead with that e-mail), `$own_lead` / `$foreign_lead`, `$token`.

## Vendor extensions read from the spec

| Extension | Meaning |
|---|---|
| `x-blank: accept \| reject` | how `""` is treated |
| `x-wrong-type: <json>` | the wrong-type value for that field |
| `x-unique: {scope, case_insensitive}` | uniqueness rule, which gives the duplicate class |
| `x-required-if: {field, equals, evaluated}` | conditional requirement (BR-02b: e-mail needed for conversion) |
| `x-max-digits`, `x-decimal-places` | decimal digit limits |
| `x-out-of-range: {below_min, above_max, wrong_type}` | `reject`, `default` or `clamp` (query parameters) |
| `x-unknown-enum: reject \| ignore \| empty` | what an unknown filter value does |
| `x-runtime-valid` | placeholder for a valid id that only exists at run time |
| `x-business-rules`, `x-requirements` | traceability copied into every case and turned into pytest markers (`BR_01`, `FR_04`, ...) |
| `x-weakness` | linked defect id |
| `x-datagen: {skip: reason}` | exclude an operation, parameter or property |
| `x-patch-overrides` | per-field overrides in a body schema built with `allOf` |
| `x-wrong-types` | several named wrong-type classes for one field |
| `x-boolean-text`, `x-int-coded`, `x-encodings` | boolean text forms, 0/1 integer coding (with BVA), form / multipart body encodings |
| `x-effect-true`, `x-effect-false` | observable effect of a true / false value (e.g. `converts` / `no_conversion` for `is_converted`) |
| `x-ignored` | the operation ignores the property (PUT `is_converted`) |
| `x-unknown-keys: drop`, `x-string-encoded` | object keys without a definition are dropped; the object may be sent as JSON text (`custom_fields`) |

## Changing a constraint (viva)

1. Edit the constraint in `openapi/leads_api.yaml` (for example `probability.maximum`).
2. `python tools/datagen/generate.py`. `summary.json` and the per-operation files change. Use `git diff tools/datagen/out` to see the effect.
3. `bash scripts/team/run_api_tests.sh`. Tests whose expectation now differs from the real API fail. Worked example: `docs/team/results/area2_regeneration_demo.md`.
