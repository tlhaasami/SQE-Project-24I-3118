# 01 Endpoints and UI routes used by W1 / W2

Base URLs (local Docker stack): API `http://localhost:8000`, UI `http://localhost:5181`, OpenAPI `http://localhost:8000/api/schema/` (Swagger `/swagger-ui/`).
All behaviour below was observed against the running stack; raw request/response pairs: `docs/team/evidence/api_rule_verification.json` (V-xx ids); UI probe: `docs/team/evidence/ui/`.

## Authentication

* Header `Authorization: Bearer <access JWT>`. The JWT carries `org_id`; the middleware (`common/middleware/get_company.py`) resolves `request.profile` from it. No org header is needed.
* Missing or malformed token -> **403** `{"detail": "Organization context is required. Please login again."}` (observed, V-02/V-03/V-03b; not 401).
* Access token lifetime 1 h, refresh 14 d (`crm/settings.py` `SIMPLE_JWT`). Refresh: `POST /api/auth/refresh-token/` `{"refresh": "<jwt>"}`.
* There is **no password login endpoint**. Ways to get tokens:
  1. `bash scripts/team/seed_team_data.sh --tokens` -> `tests/team/.auth/team_seed.json` (`users.admin|user|user2.access/refresh`, `org.id`). Uses upstream `OrgAwareRefreshToken.for_user_and_org` (same as `manage.py devlogin`).
  2. Real magic-link flow: `POST /api/auth/magic-link/request/` `{"email": "...", "delivery": "link"}` (always 200), read the token with `bash scripts/team/magic_link_token.sh <email>`, `POST /api/auth/magic-link/verify/` `{"token": "..."}` -> `{access_token, refresh_token, user{organizations[...]}}` (org-less token), then `POST /api/auth/switch-org/` `{"org_id": "<uuid>"}` (with the org-less access token) for an org-bound pair. Limits: 5 tokens / address / hour; 30 requests / IP / hour.

## W1: create a lead

### `POST /api/leads/`  (`LeadListView.post`, `backend/leads/views/lead_views.py:416-556`)

Auth: any active member (ADMIN or USER). Content-Type: `application/json` (or multipart with `lead_attachment`).

Body (all optional unless noted; serializer `LeadCreateSerializer`, `backend/leads/serializer.py:143-299`):

| Field | Type / constraint |
|---|---|
| `first_name`, `last_name` | string <= 255, optional (forced optional) |
| `salutation` | string <= 64 |
| `title`, `job_title`, `company_name`, `website`, `address_line`, `city`, `state` | string <= 255 |
| `email` | valid e-mail <= 254; unique per org case-insensitive; **required when `status` = `converted`** |
| `phone` | string <= 25, `flexible_phone_validator` |
| `linkedin_url` | URL <= 500 |
| `status` | enum `assigned` \| `in process` \| `converted` \| `recycled` \| `closed` (nullable) |
| `source` | one of the org's active lead-source keys (`call`, `email`, `existing customer`, `partner`, `public relations`, `campaign`, `other`, `web form`, `meta ads`, `google ads`, `linkedin ads`, `directory or marketplace`, `whatsapp`, `referral`, `walk-in`) or blank |
| `source_detail` | string <= 100; `source_ref` string <= 255 |
| `industry` | enum `INDCHOICES` (e.g. `SOFTWARE`) |
| `rating` | `HOT` \| `WARM` \| `COLD` |
| `probability` | integer **0..100**, nullable |
| `opportunity_amount` | decimal **>= 0**, max_digits 12, decimal_places 2, nullable |
| `currency` | 3-letter code from `CURRENCY_CODES`; defaults to org currency when amount set |
| `close_date`, `last_contacted`, `next_follow_up` | date `YYYY-MM-DD` |
| `postcode` | string <= 64; `country` ISO-3166 alpha-2 from `COUNTRIES` |
| `description` | text; `is_active` boolean |
| `assigned_to`, `teams`, `tags`, `contacts` | list of UUIDs (org-scoped; read by the view, not the serializer) |
| `custom_fields` | object validated against the org's custom field definitions |

Responses:

* **200** `{"error": false, "message": "Lead Created Successfully", "id": "<uuid>"}` (note: 200, not 201)
* **200** when `status` = `converted`: `{"error": false, "message": "Lead Converted Successfully", "id", "account_id", "contact_id", "opportunity_id"}`
* **400** `{"error": true, "errors": {"<field>": ["<message>"]}}`, e.g. `{"email": ["Another lead in this organisation already uses that email address."]}`, `{"probability": ["Ensure this value is less than or equal to 100."]}`, `{"source": ["Choose one of your lead sources."]}`, `{"status": ["\"won\" is not a valid choice."]}`
* **403** without / with a malformed token (see Authentication).

## W2: change status / convert

### `GET /api/leads/<id>/`  (read-back)

Auth: ADMIN, creator or assignee; anyone else **404** `{"detail": "No Lead matches the given query."}`. 200 body: `{"lead_obj": {id, status, email, probability, opportunity_amount, created_by{...}, assigned_to[...], ...}, "attachments", "comments", "can_delete", ...}`.

### `PATCH /api/leads/<id>/`  (`LeadDetailView.patch`, `lead_views.py:994-1155`)

Partial update. Same field set/constraints as POST. Branches:

* Body does **not** convert (`status` != `converted` and no truthy `is_converted`): `leads.updates.update_lead` -> **200** `{"error": false, "message": "Lead updated Successfully"}` or **400** `{"error": true, "errors": {...}}`. From `converted` any `status` -> 400 `{"status": ["A converted lead cannot be changed back to '<x>'. ..."]}`.
* Body converts (`{"status": "converted"}` or `{"is_converted": true}`): lead already converted -> **400** `{"status": ["This lead is already converted. Converting it again would create a second opportunity against the same account."]}`; no e-mail after the save -> **400** `{"email": ["This lead needs an email address before it can be converted. The contact record is created from it."]}`; same-named Account the caller cannot open -> **400** `{"status": ["An account named '<name>' already exists and you don't have access to it. ..."]}`; else **200** `{"error": false, "message": "Lead Converted Successfully", "account_id", "contact_id", "opportunity_id"}`.
* Not visible to caller -> **404**.

### `PUT /api/leads/<id>/`  (`lead_views.py:836-971`)

Full update with `LeadCreateSerializer` (non-partial; replaces tags/teams/assigned_to). Same status rules (`validate_status`) and conversion branch. **200** "Lead updated Successfully" / conversion shape; **400**; **404**.

### `DELETE /api/leads/<id>/`  (`lead_views.py:1168-1182`)

ADMIN or creator -> **200** `{"error": false, "message": "Lead deleted Successfully"}`; visible but not allowed (assignee) -> **403** `{"error": true, "errors": "you don't have permission to delete this lead"}`; invisible -> 404.

### Supporting reads

* `GET /api/leads/?limit=&offset=` -> `{"open_leads": {"leads_count", "open_leads": [...], "offset"}, "close_leads": {...}, "totals", "status", "source", ...}`; converted leads are excluded from both lists (`lead_views.py:131`).
* `GET /api/accounts/<id>/`, `GET /api/contacts/<id>/`, `GET /api/opportunities/<id>/` to read back what a conversion created.
* `POST /api/accounts/` `{"name": "..."}` (used to set up the BR-02 "account you cannot open" case).
* `GET /api/opportunities/` -> `{"opportunities_count", "opportunities": [{id, name, account{id,name}, ...}], ...}` (used to prove no duplicate deal after refused re-conversions, V-43b).

## UI routes and selectors (SvelteKit)

| Screen | Route file | URL |
|---|---|---|
| Sign in | `frontend/src/routes/(no-layout)/login/+page.svelte` | `/login` |
| Magic link landing | `(no-layout)/login/verify/+page.svelte` | `/login/verify?token=<token>` |
| Org picker | `(no-layout)/org/+page.svelte` | `/org` |
| Leads list | `(app)/leads/+page.svelte` | `/leads` |
| New lead (W1) | `(app)/leads/new/+page.svelte` + `+page.server.ts` action `create` | `/leads/new` |
| Lead detail + Convert (W2) | `(app)/leads/[id]/+page.svelte` action `?/convert` | `/leads/<id>` |
| Edit lead / status (W2) | `(app)/leads/[id]/edit/+page.svelte` action `save` | `/leads/<id>/edit` |

Sign-in for Playwright (choose one):

1. **Cookie injection (fast, used by most tests):** run `bash scripts/team/seed_team_data.sh --tokens`, then `context.addCookies([{name:'jwt_access', value: access}, {name:'jwt_refresh', value: refresh}, {name:'org', value: orgId}])` for domain `localhost`, path `/`, then `page.goto('http://localhost:5181/leads')`. `hooks.server.ts` reads exactly these three cookies.
2. **Real magic link:** `/login` -> fill `#email` -> click button "Continue with email" -> `bash scripts/team/magic_link_token.sh <email>` -> `page.goto('/login/verify?token=...')` -> click "Continue to BottleCRM" -> `/org` -> click the org button ("SQE Team Org") -> dashboard `/`.

New lead form (`/leads/new`), field ids: `#f-first` (first_name), `#f-last` (last_name), `#f-company` (company_name), `#f-email` (email), `#f-owner` (select assigned_to, defaults to me), `#f-jobtitle`, `#f-phone`, `#f-website`, `#f-status` (select; default `assigned`), `#f-source` (select), `#f-source-detail`, `#f-source-ref`, `#f-industry`, `#f-amount` (opportunity_amount, "Estimated value"), `#f-notes`; submit `button[type=submit]` text "Create lead". Field errors: `p.v2-error` (`#e-email`, `#e-amount`, `#e-phone`, `#e-last`); server refusal returned through `fail(400)` and shown on the form. Success: redirect to `/leads/<uuid>`.

Edit form (`/leads/<id>/edit`): same ids (`#f-status` is disabled once converted, with a "Settled" lock), submit `button[type=submit]` (Save). Server refusal: `[role=alert]` "The server refused this change" + message; client validation summary `[role=alert]` "N field(s) still need...".

Observed in Chromium (`tests/team/e2e/tools/ui_probe.mjs`, log `docs/team/evidence/ui/ui_probe_log.json`): duplicate e-mail on `/leads/new` stays on `/leads/new?/create` and shows "The server refused this lead / email: Another lead in this organisation already uses that email address."; success redirects to `/leads/<uuid>`; edit save posts to `?/save`; a USER opening another member's lead gets HTTP 404.

Lead page (`/leads/<id>`): Convert form `form[action="?/convert"]` with button "Convert lead" (disabled when the lead has no e-mail, hint text "Add an email address first. The contact record is created from it."). Success panel `[role=status]` "Converted" with links "View account", "View contact", "View deal". Failure `p.note-err`. Converted lead shows "Already converted" (use `getByText('Already converted', { exact: true })`; a non-exact match also hits the error text). Reloading right after converting re-POSTs `?/convert` and shows `p.note-err` "status: This lead is already converted. ...". No probability field exists in the UI.
