# Area 2: data-generation regeneration demo (two changed constraints)

Goal (brief): "Change two constraints, regenerate and show the effect." The real API was not changed. The changes were made in a **copy** of the spec, so the real-API contract in `openapi/leads_api.yaml` stays correct.


> **Re-run after the review fixes (2026-11-25).** The team spec gained `is_converted` (PATCH, PUT), `custom_fields` and the `CustomFieldsError` shape, so the demo spec was rebuilt as the new `leads_api.yaml` + the same two changes (diff in section 1: still exactly the version line and the two constraints), regenerated, diffed and re-run. Totals are now 1041 cases (before review fixes: 958); still **30 cases changed** and **12 / 12** predicted failures observed (`12 failed, 51 passed`, `area2_regen_demo_output.txt`, `area2_regen_demo_junit.xml`). PUT cases of `probability` and `company_name` were already executed before the review fixes, so the selection is the same 63 tests.

## 1. The change

`openapi/demo_changed_spec.yaml` = `openapi/leads_api.yaml` with two constraints changed (verified with `diff`):

```
$ diff openapi/leads_api.yaml openapi/demo_changed_spec.yaml
4c4
<   version: 1.0.0-sqe-a2
---
>   version: 1.0.0-sqe-a2-DEMO (probability.maximum 100->50, company_name.maxLength 255->100)
599c599
<           maximum: 100
---
>           maximum: 50
663c663
<           maxLength: 255
---
>           maxLength: 100
```

| # | Constraint | Before | After | Rule |
|---|---|---|---|---|
| C1 | `LeadWrite.probability.maximum` | 100 | **50** | BR-01 (numeric limit) |
| C2 | `LeadWrite.company_name.maxLength` | 255 | **100** | BR-02b (the company name becomes the Account name) |

The demo spec is also a valid OpenAPI 3.0.3 document (`openapi-spec-validator` 0.9.0: "demo spec valid").

## 2. Regenerate

```
$ python tools/datagen/generate.py --spec openapi/demo_changed_spec.yaml --out tools/datagen/out_demo
spec openapi/demo_changed_spec.yaml sha256[:16]=694f9bdbeefaeb0a
  leads_list               GET    /api/leads/            inputs= 10 EP=  33 BVA=  27 cases=  60
  leads_create             POST   /api/leads/            inputs= 34 EP= 206 BVA=  99 cases= 305
  leads_retrieve           GET    /api/leads/{id}/       inputs=  1 EP=   4 BVA=   0 cases=   4
  leads_update             PUT    /api/leads/{id}/       inputs= 36 EP= 232 BVA=  99 cases= 331
  leads_partial_update     PATCH  /api/leads/{id}/       inputs= 36 EP= 232 BVA= 105 cases= 337
  leads_destroy            DELETE /api/leads/{id}/       inputs=  1 EP=   4 BVA=   0 cases=   4
TOTAL cases=1041 EP=711 BVA=330 accept=626 reject=415
```

Before = `tools/datagen/out/` (from `leads_api.yaml`). After = `tools/datagen/out_demo/`. Both are committed. The number of cases is unchanged, because the same classes exist. **30 cases changed their value** (10 per operation for POST, PUT and PATCH). Full table: `area2_regeneration_diff.md` (`python tools/datagen/diff_cases.py tools/datagen/out tools/datagen/out_demo`). For POST:

| Case id | Before | After |
|---|---|---|
| `leads_create.probability.BVA.maximum.below` | 99, accept | 49, accept |
| `leads_create.probability.BVA.maximum.at` | 100, accept | 50, accept |
| `leads_create.probability.BVA.maximum.above` | 101, reject 400 | **51**, reject 400 |
| `leads_create.probability.EP.above_maximum` | 150, reject 400 | **100**, reject 400 |
| `leads_create.probability.EP.valid` | 50, accept | 25, accept |
| `leads_create.probability.EP.non_integer` | 50.5, reject | 25.5, reject |
| `leads_create.company_name.BVA.maxLength.below` | 254 chars, accept | 99 chars, accept |
| `leads_create.company_name.BVA.maxLength.at` | 255 chars, accept | 100 chars, accept |
| `leads_create.company_name.BVA.maxLength.above` | 256 chars, reject | **101 chars**, reject |
| `leads_create.company_name.EP.too_long` | 510 chars, reject | **200 chars**, reject |

The minimum-side BVA (-1/0/1), the wrong-type, null and blank classes and every other field are **unchanged**. Only cases derived from the two changed keywords moved.

## 3. Which tests change and which fail against the real API

**Prediction** (before running): the real API still allows probability up to 100 and company names up to 255 characters. So every case that the new spec expects to be *rejected* but whose value is legal in the real API fails: `probability` 51 and 100, `company_name` 101 and 200 chars. That is 4 cases x 3 operations (POST, PATCH, PUT) = **12 failures**. All "accept" cases (49, 50, 25, 99, 100 chars) still pass because they are also valid in the real API.

**Run** (raw output: `docs/team/results/area2_regen_demo_output.txt`, junit: `area2_regen_demo_junit.xml`):

```
cd tests/team/api && A2_SPEC=<repo>/openapi/demo_changed_spec.yaml A2_DATAGEN_OUT=<repo>/tools/datagen/out_demo \
  .venv/Scripts/python -m pytest test_generated_body.py -k "probability or company_name" -q -rfE
...
FAILED test_generated_body.py::test_create_ep_bva[leads_create.probability.EP.above_maximum]
FAILED test_generated_body.py::test_create_ep_bva[leads_create.probability.BVA.maximum.above]
FAILED test_generated_body.py::test_create_ep_bva[leads_create.company_name.EP.too_long]
FAILED test_generated_body.py::test_create_ep_bva[leads_create.company_name.BVA.maxLength.above]
FAILED test_generated_body.py::test_patch_ep_bva[leads_partial_update.probability.EP.above_maximum]
FAILED test_generated_body.py::test_patch_ep_bva[leads_partial_update.probability.BVA.maximum.above]
FAILED test_generated_body.py::test_patch_ep_bva[leads_partial_update.company_name.EP.too_long]
FAILED test_generated_body.py::test_patch_ep_bva[leads_partial_update.company_name.BVA.maxLength.above]
FAILED test_generated_body.py::test_put_ep_bva[leads_update.probability.EP.above_maximum]
FAILED test_generated_body.py::test_put_ep_bva[leads_update.probability.BVA.maximum.above]
FAILED test_generated_body.py::test_put_ep_bva[leads_update.company_name.EP.too_long]
FAILED test_generated_body.py::test_put_ep_bva[leads_update.company_name.BVA.maxLength.above]
12 failed, 51 passed, 902 deselected in 33.39s
```

The observed result matches the prediction exactly (12 / 12). Each failure has the form `assert 200 == 400`: the API accepted a value that the changed spec says must be refused. The read-back after the 200 also shows the value stored. These failures are the intended signal. The spec and the implementation now disagree, and the CI API gate (`scripts/team/ci_api.sh`, non-zero exit on any failed test) would block the change until either the code implements the new rule or the spec is reverted.

### What would make the demo pass

Implementing the new rules in the code, i.e. `LeadCreateSerializer.probability = IntegerField(min_value=0, max_value=50, ...)` and `company_name` `max_length=100` (serializer field + migration), turns all 12 failures into passes without touching any test. The tests only read `tools/datagen/out*`.

## 4. Reproduce

```bash
python tools/datagen/generate.py --spec openapi/demo_changed_spec.yaml --out tools/datagen/out_demo
python tools/datagen/diff_cases.py tools/datagen/out tools/datagen/out_demo --md docs/team/results/area2_regeneration_diff.md
cd tests/team/api && A2_SPEC=$PWD/../../../openapi/demo_changed_spec.yaml A2_DATAGEN_OUT=$PWD/../../../tools/datagen/out_demo \
  .venv/Scripts/python -m pytest test_generated_body.py -k "probability or company_name" -q
```
