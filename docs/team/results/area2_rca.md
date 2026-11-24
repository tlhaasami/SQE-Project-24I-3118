# Area 2: root-cause analysis of the major API defects

Major defects found at API level: **DEF-A2-001** (a long full name gives 500, a partial commit, and a lead that cannot be deleted), **DEF-A2-014** (a JSON array body gives 500), and **DEF-A2-013** (the upstream OpenAPI does not match the API). Each has a 5-Whys chain and a fishbone. Corrective actions fix the instance. Preventive actions stop the class of defect.

## DEF-A2-001: first + last name > 255 characters gives HTTP 500; the PATCH is still committed; the lead cannot be deleted

**5 Whys**
1. Why does a valid create / update return 500? The `Activity` insert in the post_save signal raises `DataError: value too long for type character varying(255)`.
2. Why is the value too long? `common/signals.py:get_entity_name()` builds `"{first_name} {last_name}"` (up to 511 characters) and does not truncate. Its own fallback (`str(instance)[:100]`) and every `cases/*` caller (`[:255]`) do truncate.
3. Why did validation not stop it? The serializer checks `max_length` per field. The derived activity name is computed after validation, in a signal.
4. Why is the PATCH committed although the client gets 500? The non-converting update path runs in autocommit (`_atomic_when_converting` only wraps conversions, and `ATOMIC_REQUESTS` is off). The UPDATE is committed before the post_save signal raises. POST uses a savepoint and DELETE cascades atomically, so both roll back. As a result, DELETE keeps failing for the stored long name.
5. Why was this not caught upstream? No test sends two fields at their maximum together. The activity log is a cross-cutting side effect that the leads tests never exercise at the limits.

```mermaid
flowchart LR
  P[DEF-A2-001: 500 + partial commit + undeletable lead]
  M1[Method: per-field validation only; no rule for derived values] --> P
  M2[Code: get_entity_name lacks truncation, unlike other callers] --> P
  M3[Design: side effects in signals run after validation] --> P
  M4[Transactions: update path not atomic, ATOMIC_REQUESTS off] --> P
  M5[Tests: no combined-boundary tests; signals not tested at limits] --> P
  M6[Data model: Activity.entity_name 255 < first 255 + last 255] --> P
```

Fishbone (text): **Method**: field-by-field validation. **Machine/Environment**: Postgres enforces varchar(255) strictly (SQLite, used by the unit tests, does not, so the unit level cannot see this). **Material/Data**: derived value up to 511 characters. **Code**: missing `[:255]`. **Process**: no transaction around update + side effects. **Measurement**: no BVA on combined fields, no API-level tests upstream.

**Corrective**: truncate in `get_entity_name` (`return name[:255]`); wrap `LeadDetailView.put/patch/delete` (or the whole request, `ATOMIC_REQUESTS=True`) in `transaction.atomic()` so a failing side effect rolls the write back; repair any lead already stored with a long name. **Preventive**: (1) generated BVA data stays in CI (after the fix the 8 strict-xfail cases XPASS, which fails the run until their `a2lib.KNOWN_DEFECTS` entry is removed, and from then on they are ordinary regression cases); (2) add a rule to the spec / generator for combined-field boundaries; (3) run the API tests against Postgres, not SQLite; (4) review rule: every write to a fixed-length column from derived data must be truncated or validated.

## DEF-A2-014: a JSON array body gives HTTP 500 on POST / PATCH / PUT

**5 Whys**
1. Why 500? `AttributeError: 'list' object has no attribute 'get'` at `leads/updates.py:33` (`converts()`).
2. Why is `converts()` called with a list? The decorator `_atomic_when_converting` inspects `request.data` before the view or serializer runs, to decide whether to open a transaction.
3. Why does it assume a mapping? It was written for the two clients (web form, mobile app), which always send objects. Malformed input was never considered at that point.
4. Why does DRF not reject the list first? DRF accepts any JSON value as `request.data`. The serializer's "Expected a dictionary" check only runs inside `is_valid()`, which comes after the decorator.
5. Why was it not found? Upstream tests only send well-formed objects. No negative tests on the shape of the body.

```mermaid
flowchart LR
  P[DEF-A2-014: 500 on array body]
  A[Code: converts assumes dict] --> P
  B[Design: pre-validation logic in a decorator runs before the serializer] --> P
  C[Framework: DRF parsers accept any JSON type] --> P
  D[Tests: no malformed-shape inputs] --> P
  E[Spec: request body type object not enforced at the edge] --> P
```

**Corrective**: in `_atomic_when_converting` (or in `converts()`) return 400 `{"non_field_errors": ["Invalid data. Expected a dictionary"]}` when `request.data` is not a mapping. **Preventive**: the generator's next increment adds a body-level "wrong JSON type" class for every `type: object` request body (array, string, number). Contract tests run in CI. A coding rule: no logic may read `request.data` before validation without a type guard.

## DEF-A2-013: the upstream OpenAPI does not describe the real API

**5 Whys**
1. Why are the limits wrong (probability int32, negative amounts allowed)? The schema is generated from `LeadCreateSwaggerSerializer`, a documentation-only copy of the model fields, not from `LeadCreateSerializer`, which has `min_value` / `max_value`.
2. Why is there a separate swagger serializer? The real view reads extra keys from `request.data` (id lists, attachment) that the serializer does not declare, so a second class was written for the docs.
3. Why are business rules and errors missing? They live in `validate_*` methods, view branches and `services.py`, which drf-spectacular cannot introspect, and the views have no `@extend_schema(responses={400: ..., 403: ..., 404: ...})`.
4. Why is `schema.yml` even older (no PATCH, integer ids, DELETE 204)? It was committed once and is not regenerated or checked in CI.
5. Why did nobody notice? No contract test compares the published schema with real responses.

```mermaid
flowchart LR
  P[DEF-A2-013: spec does not match API]
  S1[Tooling: drf-spectacular infers from swagger-only serializers] --> P
  S2[Code: rules in validate_* / views, invisible to the generator] --> P
  S3[Process: schema.yml never regenerated, no CI check] --> P
  S4[People/Docs: docs written separately from code, e.g. 403 vs 404] --> P
  S5[Measurement: no contract tests against the running API] --> P
```

**Corrective**: point `extend_schema(request=...)` at `LeadCreateSerializer` and add explicit 400/403/404 responses. Regenerate `schema.yml` (or delete it). Merge the constraints of `openapi/leads_api.yaml` upstream. **Preventive**: CI step that runs `manage.py spectacular --validate` and diffs against the committed file; contract tests (our `check_contract()` validates the status code and JSON body of every operation response in the API tests against the spec) in the pipeline.
