# Area 2: upstream OpenAPI vs the real API vs our spec

Sources compared, all for the W1/W2 lead endpoints:

* **repo**: `schema.yml` at the repository root, shipped by upstream at f63fe8cf.
* **live**: the drf-spectacular document served by the running backend at `GET /schema/`. It needs a token: without one the response is 403. `GET /api/schema/` is 404. It was fetched with the ADMIN JWT on 2026-11-24 and saved as `openapi/upstream_live_schema.yml`.
* **ours**: `openapi/leads_api.yaml`, checked against the running API by the 2026-11-24 test run (see `area2_api_report.md`).

The field-level diff was produced by a comparison script run during this work, using PyYAML on the three files.

## Operations and status codes

| Item | repo `schema.yml` | live `/schema/` | Real behaviour (ours) |
|---|---|---|---|
| `{id}` type | `integer` | `string` (no format) | UUID. A non-UUID gives an HTML 404 |
| `PATCH /api/leads/{id}/` (W2 main path) | **missing** | present | present, 200/400/403/404 |
| `PUT` body | given as ~25 **query** parameters (`skype_ID`, `street`, `account_name` ...) | request body `LeadCreateSwaggerRequest` | JSON body, `LeadCreateSerializer` |
| `DELETE` success code | **204** | 200 | **200** `{"error": false, "message": "Lead deleted Successfully"}` |
| `POST` success code | 200 (no body schema) | 200 `LeadCreateResponse` | 200 (not 201); converted shape when `status=converted` |
| Error responses (400 / 403 / 404) | none documented | none documented | 400 (three envelopes), 403 (no / bad token; assignee delete), 404 (hidden or unknown) |
| Security | `jwtAuth` | `jwtAuth`, PAT, API key | Bearer JWT. Missing or bad credentials give **403**, not 401 |
| `org` header parameter | documented | not documented | not needed (the org comes from the JWT) |

## Request fields (LeadCreateSwaggerRequest vs LeadWrite)

| Field | repo | live | Real (ours) |
|---|---|---|---|
| `probability` | integer, -2147483648..2147483647 | integer, -2147483648..2147483647 | integer **0..100** (BR-01) |
| `opportunity_amount` | decimal pattern `^-?\d{0,10}(?:\.\d{0,2})?$` (negatives allowed) | same | decimal **>= 0**, max_digits 12, decimal_places 2 (BR-01); NaN / Infinity refused |
| `title` | minLength 1, maxLength **64** | maxLength 255, nullable | maxLength 255, nullable, blank allowed |
| `phone` | maxLength **128** | pattern `{7,25}` / blank | pattern `{7,25}` / blank / null |
| `source` | enum `SourceEnum` | free string <= 255 | one of the org's **active** lead-source keys or blank (FR-07) |
| `email` | email <= 254 | email <= 254 or blank | + unique per org case-insensitively (BR-04) + required when `status=converted` (FR-06). Neither rule is in either upstream schema |
| `status` | enum + blank + null | enum + blank + null | same values. The converted-is-terminal rule (BR-03) is not documented upstream |
| `skype_ID`, `street`, `company`, `account_name`, `lead_attachment` | present | absent | not accepted (ignored) |
| `company_name`, `job_title`, `salutation`, `linkedin_url`, `rating`, `source_detail`, `source_ref`, dates | **absent** | present | present (constraints as live) |
| `currency`, `is_active` | absent | absent | accepted (`currency` enum of 14, `is_active` boolean, not nullable) |
| `assigned_to` / `teams` / `tags` / `contacts` | array | array | array of UUID or null. Malformed id gives 400; unknown id is silently dropped (DEF-A2-003) |
| `first_name` / `last_name` | minLength 1, <= 255 | minLength 1, <= 255 | as live, but first + last > 255 gives 500 (DEF-A2-001) |

## Conclusion

Neither upstream schema can serve as the test basis or as input for the generator. The checked-in `schema.yml` is stale: it has no PATCH, uses integer ids, puts PUT fields in the query string and documents DELETE as 204. The live schema leaves out every business-rule limit (BR-01 bounds, BR-03 terminal state, BR-04 uniqueness, the e-mail-for-conversion rule) and every error response. A generator reading it would produce probability BVA values around +/-2^31 instead of 0/100, and would treat negative amounts as valid. Recorded as **DEF-A2-013**. Our spec `openapi/leads_api.yaml` fixes these points, and each one is exercised by a test.
