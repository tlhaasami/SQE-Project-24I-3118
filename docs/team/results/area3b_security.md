# Area 3b - Defensive security assessment (Leads: W1 create, W2 status/convert)

Scope and rules of engagement: our own local copy only (Docker stack on localhost, UI :5181, API :8000), synthetic data (`sec.<uuid>@example.com`, seeded `sqe.*@example.com` accounts), passive inspection, source/configuration review and normal application actions. No active scanning, exploitation, fuzzing or brute force was performed; OWASP ZAP ran with its passive scanner only (no spider, no active scan).
Baseline: upstream `f63fe8cf`, our baseline commit `95ab5a7`; app code unchanged by this work.

Reproduce everything: `bash scripts/team/run_security.sh` (raw output in `docs/team/results/area3b_raw/security/` and `.../deps/`).

## 1. Attack surface of the two workflows

| # | Entry point | Used by | Data in / out | Authentication / authorisation |
|---|---|---|---|---|
| S1 | UI `/login` -> `POST /api/auth/magic-link/request/`, `/login/verify?token=` -> `POST /api/auth/magic-link/verify/`, `/org` -> `POST /api/auth/switch-org/` | sign-in before W1/W2 | e-mail, one-time 64-hex token (in the URL query of the verify page), JWT access/refresh pair | magic-link token (5/address/h, 30/IP/h throttles); SvelteKit stores the JWTs in cookies `jwt_access`, `jwt_refresh`, `org` |
| S2 | UI `/leads/new` form action `?/create` -> `POST /api/leads/` | W1 | lead PII (name, e-mail, phone, company, amount), assignees | cookie session (SvelteKit server reads `jwt_access`, calls Django with `Authorization: Bearer`) |
| S3 | UI `/leads/<id>` (load) -> `GET /api/leads/<id>/`; `/leads` -> `GET /api/leads/` | W1 read-back, W2 | lead detail incl. PII, comments, attachments | `visible_leads_qs` (ADMIN all; USER creator/assignee), else 404 |
| S4 | UI `/leads/<id>/edit` `?/save` -> `PATCH`/`PUT /api/leads/<id>/` | W2 status change | status, any lead field | same visibility rule; validation in `LeadCreateSerializer` |
| S5 | UI `/leads/<id>` `?/convert` -> `PATCH /api/leads/<id>/ {status: converted}` | W2 convert | creates Account, Contact, Opportunity | visibility rule + `conversion_refusal` (account the caller cannot open) |
| S6 | `DELETE /api/leads/<id>/` | clean-up / admin | - | `may_delete_lead` (ADMIN or creator), assignee 403 |
| S7 | Django API directly on :8000 (also reachable by any local client) | all API calls | JSON | DRF `IsAuthenticated` + `HasOrgContext`; JWT signed with `SECRET_KEY` (HS256), org id inside the token; Postgres RLS (`app.current_org`) as second layer |

Data stores touched: Postgres tables `lead`, `lead_assigned_to`, `accounts`, `contacts`, `opportunity` (RLS enabled and forced on all except the join table, see 4.3); Redis (Celery queue for assignment e-mails).

## 2. Access matrix (expected, from the requirements) and what was verified

Expected results come from FR-01..FR-13 / BR-02 (`docs/team/00_system_and_scope.md`). "Verified" = automated Playwright check id (section 3).

| Action | ADMIN | USER (creator / assignee) | USER (unrelated member) | Anonymous | Verified by |
|---|---|---|---|---|---|
| Create lead (W1) | allowed | allowed | allowed | denied (403, nothing stored) / UI redirect to /login | AC-01 (USER UI), AC-11, AC-12 |
| Read own lead | allowed | allowed | n/a | denied | AC-01 read-back, AC-08 |
| Read another member's lead | allowed (all leads of org) | only if assignee | denied, **404** (hidden, not 403) | denied | AC-02 (allowed), AC-03 (denied), AC-08 |
| List leads | all org leads | own + assigned only | own + assigned only | denied | AC-08 |
| Update status (W2) | allowed | allowed | denied, 404, unchanged | denied | AC-04 (allowed), AC-05 (denied) |
| Convert (W2) | allowed | allowed | denied, 404, nothing created | denied | AC-07 (allowed), AC-06 (denied) |
| Delete | allowed | creator only; assignee 403 | 404 | denied | AC-10 (allowed), AC-09 (denied 403) |

## 3. Playwright access-decision checks (automated)

Suite: `tests/team/security/access_matrix.spec.ts` (12 checks) + `session_controls.spec.ts` (5 control observations), Playwright 1.64.0 / Chromium 1248, run through the ZAP proxy by `run_security.sh`. Each check writes role, action, expected, observed, result, evidence to `area3b_raw/security/access_checks.{json,md}` and `session_controls.{json,md}`; screenshots `AC-*.png`; HTML report `playwright-report/`.

Final evidence run: 2026-11-25 01:02-01:06 +0500 (`run_security_console.txt`), every request through ZAP (`zap_proxy: http://localhost:8090` in the tables). Result: **12/12 checks as expected: 5 allowed, 6 denied, 1 mixed list check (AC-08)**. Of these, 10 are role decisions for an authenticated ADMIN or USER (5 allowed, 4 denied, 1 mixed; 5 UI, 5 API) and 2 are anonymous checks (AC-11 API, AC-12 UI; both denied), which test authentication rather than a role. (Before review fixes this sentence said "6 allowed, 6 denied, across ADMIN and USER", which miscounted AC-08 and folded the anonymous checks into the role decisions; the raw `access_checks.json` is unchanged.) Playwright `14 passed` (`playwright_console.txt`, `playwright_results.json`). The same 12/12 was observed in the first run without the proxy (2026-11-24 23:20) and in the intermediate proxied runs.

| ID | Role | Action | Channel | Req. | Expected | Observed | Result | Evidence |
|---|---|---|---|---|---|---|---|---|
| AC-01 | USER | Create lead (W1) via /leads/new | UI | FR-01 | allowed: redirect to /leads/<id>, lead stored with created_by = USER | redirect /leads/f1ba9d58-9026-48ea-b31a-025088aab213; API read-back email match=true, created_by="sqe.user@example.com" | **PASS** | AC-01_user_created_lead.png; GET /api/leads/<id>/ as USER |
| AC-02 | ADMIN | Read another member's lead (/leads/<id>) | UI | FR-03, BR-02a | allowed: HTTP 200, lead shown | HTTP 200, lead name visible=true | **PASS** | AC-02_admin_opens_user_lead.png |
| AC-03 | USER | Read ADMIN's lead (not creator/assignee) (/leads/<id>) | UI | FR-03, FR-12 | denied: HTTP 404, no lead data | HTTP 404, lead data visible=false | **PASS** | AC-03_user_opens_admin_lead.png |
| AC-04 | USER | Update status of own lead assigned -> in process (/leads/<id>/edit) | UI | FR-08 | allowed: status persisted as 'in process' | API read-back status='in process' (HTTP 200) | **PASS** | AC-04_user_status_change.png; GET /api/leads/<id>/ |
| AC-05 | USER (sqe.user2, not creator/assignee) | PATCH /api/leads/<id>/ {status: closed} on another USER's lead | API | FR-12 | denied: 404, status unchanged ('in process') | HTTP 404 {"detail":"No Lead matches the given query."}; status after='in process' | **PASS** | API response + ADMIN read-back |
| AC-06 | USER (sqe.user2) | Convert another USER's lead (PATCH status=converted) | API | FR-12, BR-02a | denied: 404, lead not converted, nothing created | HTTP 404; status after='in process' | **PASS** | API response + ADMIN read-back |
| AC-07 | USER | Convert own lead ("Convert lead" on /leads/<id>) | UI | FR-10 | allowed: 'Converted' panel, status 'converted' | panel shown=true; status after='converted' | **PASS** | AC-07_user_converts_own_lead.png |
| AC-08 | USER vs ADMIN | List leads (GET /api/leads/) | API | FR-03, BR-02a | USER list excludes ADMIN's private lead, includes the lead assigned to USER; ADMIN list includes both | USER: private=false, assigned=true (12 rows); ADMIN: private=true, assigned=true (14 rows) | **PASS** | GET /api/leads/?limit=100 as USER and ADMIN |
| AC-09 | USER (assignee) | DELETE /api/leads/<id>/ of a lead ADMIN created and assigned to USER | API | FR-13 | denied: 403, lead still exists | HTTP 403 {"error":true,"errors":"you don't have permission to delete this lead"}; lead still readable=true | **PASS** | API response + ADMIN read-back |
| AC-10 | ADMIN | DELETE /api/leads/<id>/ of a USER's lead | API | FR-13 | allowed: 200, lead gone (404 afterwards) | HTTP 200; GET afterwards 404 | **PASS** | API responses |
| AC-11 | anonymous (no JWT) | POST /api/leads/ | API | FR-02 | denied: 401/403, nothing stored | HTTP 403 {"detail": "Organization context is required. Please login again."}; stored=false | **PASS** | API response + ADMIN list |
| AC-12 | anonymous (no cookies) | Open /leads | UI | FR-02 | denied: redirect to /login | final URL /login | **PASS** | AC-12_anonymous_leads.png |

Clean-up of our own synthetic records after the run (`access_checks_cleanup.txt`): 3 leads, 1 account, 1 contact, 1 opportunity, all `DELETE -> 200`.

Note on AC-11: the check accepts 401 or 403; the API answers 403 (not the conventional 401) for a missing token. This is already recorded in the team scope (FR-02) and is not counted again here.

## 4. Security controls reviewed (observation + source/config corroboration)

Automated observations (`session_controls.spec.ts`, real magic-link sign-in as `sqe.user2` through ZAP; cookie values are redacted in all saved evidence):

| ID | Role | Action | Channel | Req. | Expected | Observed | Result | Evidence |
|---|---|---|---|---|---|---|---|---|
| SC-01 | USER (sqe.user2, real sign-in) | Cookie jwt_access attributes | UI | Session control | HttpOnly=true, SameSite=Lax\|Strict, Secure=true on HTTPS deployments (dev over http: false by design) | HttpOnly=true, SameSite=Lax, Secure=false, lifetime=1.0 d | **PASS** | session_set_cookie_headers.json |
| SC-02 | USER (sqe.user2, real sign-in) | Cookie jwt_refresh attributes | UI | Session control | HttpOnly=true, SameSite=Lax\|Strict, Secure=true on HTTPS deployments (dev over http: false by design) | HttpOnly=true, SameSite=Lax, Secure=false, lifetime=365.0 d | **PASS** | session_set_cookie_headers.json |
| SC-03 | USER (sqe.user2) | Cookie org attributes | UI | Session control | SameSite=Strict; holds only the org id (not a credential); HttpOnly not required | HttpOnly=true, SameSite=Strict, Secure=false, lifetime=365.0 d | **PASS** | session_set_cookie_headers.json |
| SC-04 | USER | UI page /leads security headers | UI | Security headers | CSP, X-Frame-Options (or frame-ancestors), X-Content-Type-Options, Referrer-Policy present | missing: content-security-policy, x-frame-options, x-content-type-options, referrer-policy | **FAIL** | security_headers.json |
| SC-05 | any | API CORS pre-flight from a foreign origin (OPTIONS /api/leads/) | API | CORS | foreign origin not allowed (no Access-Control-Allow-Origin for http://evil.example) | HTTP 200, Access-Control-Allow-Origin=*, Allow-Credentials=absent; API X-Frame-Options=DENY, X-Content-Type-Options=nosniff | **FAIL** | security_headers.json |

### 4.1 Session cookies (JWT in cookies): control present, with weaknesses

* Observed (`session_set_cookie_headers.json`): `/login/verify` (303) sets `jwt_access` (`Max-Age=86400; HttpOnly; SameSite=Lax`) and `jwt_refresh` (`Max-Age=31536000; HttpOnly; SameSite=Lax`); `/org?/selectOrg` sets them again plus `org` (`HttpOnly; SameSite=Strict`). No `Secure` flag on the http dev server.
* Source: `frontend/src/routes/(no-layout)/login/verify/+page.server.ts:61-74` and `(no-layout)/org/+page.server.ts:101-121` (`httpOnly: true, sameSite: 'lax', secure: NODE_ENV === 'production'`); refresh in `frontend/src/hooks.server.ts:260-276`; token lifetimes `backend/crm/settings.py:645-654` (access 1 h, refresh 14 d, rotation + blacklist, HS256 signed with `SECRET_KEY`, minimum 32 bytes enforced at lines 38-45).
* Verdict: HttpOnly + SameSite verified (tokens not readable by script, cookies not sent on cross-site POSTs). Weakness: cookie lifetimes exceed token lifetimes and `Secure` depends on `NODE_ENV`, not on HTTPS -> **DEF-A3B-009** (Low).

### 4.2 Role checks (authorisation): control verified

* Observed: all 10 role decisions (ADMIN/USER) and both anonymous checks match the matrix (section 3); hidden leads answer 404 to read and write verbs alike (AC-03, AC-05, AC-06), so other members' lead ids cannot be confirmed; delete is narrower than edit (AC-09 403).
* Source: every Leads view requires `IsAuthenticated, HasOrgContext` (`backend/leads/views/lead_views.py:227,561`; `backend/common/permissions.py:95-125`); org and profile come from the **signed JWT claim**, never from a header (`backend/common/middleware/get_company.py:239-270`); object access goes through one rule, `visible_leads_qs` / `has_lead_access` / `may_delete_lead` (`backend/leads/access.py:16-59`), applied in `get_object` (`lead_views.py:563-580`) and `delete` (`lead_views.py:1168-1182`); admin = `role == "ADMIN"` or superuser (`common/permissions.py:11-53`).
* Weakness found by the recovery test: infrastructure errors inside the JWT middleware are swallowed and reported as "Organization context is required" (403) -> **DEF-A3B-005** (fail-closed, Minor).

### 4.3 Tenant isolation in the database (Postgres RLS): control verified (defence in depth)

* Observed on the isolated DB (`rls_policies_isolated_db.txt`, same migrations): `relrowsecurity = t` and `relforcerowsecurity = t` on `lead`, `accounts`, `contacts`, `opportunity`; policy `org_isolation` = `org_id = current_setting('app.current_org')`; the application role `crm_user` is neither superuser nor `BYPASSRLS`.
* Source: `backend/common/middleware/rls_context.py:190-251` sets and clears `app.current_org` per request.
* Observation: the join table `lead_assigned_to` has no RLS (`relrowsecurity = f`); it holds only ids and is reached through `lead`, so no finding is raised.

### 4.4 Security headers and CORS: control missing on the UI tier

* Observed (`security_headers.json`): the **Django API** sends `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `Cross-Origin-Opener-Policy: same-origin` (from `SecurityMiddleware`/`XFrameOptionsMiddleware`, `backend/crm/settings.py:91-103,622`); the **SvelteKit UI**, which is what the browser actually loads, sends **none** of them and no CSP (ZAP 10038/10020/10021). `frontend/vite.config.js:20-29` configures no `csp`; `hooks.server.ts` `handle` (line 239) sets no headers -> **DEF-A3B-001**.
* CORS: a pre-flight from `http://evil.example` gets `Access-Control-Allow-Origin: *` (no credentials) because `.env.docker:34 CORS_ALLOW_ALL=True` overrides the allow-list in `backend/crm/settings.py:606-612` -> **DEF-A3B-002** (Low).
* CSRF for the SvelteKit form actions (`?/create`, `?/save`, `?/convert`): no token in the forms (ZAP 10202), but SvelteKit's built-in Origin check is on by default (no `csrf` override in `vite.config.js`) and the session cookies are `SameSite=Lax`, so cross-site form posts carry no session. Not verified by an attack (out of scope); judged a false positive from the passive evidence and the configuration.

## 5. OWASP ZAP passive scan

Configuration: `zaproxy/zap-stable` (ZAP **2.17.0**) daemon with `-silent`, **passive scanner only**: the spider and active scanner were never started (`spider={"scans":[]} ascan={"scans":[]}` in the console). The Playwright suites ran with `ZAP_PROXY=http://localhost:8090` for every browser context and API client, so ZAP saw both workflows (W1 create via `/leads/new`; W2 status edit and convert via `/leads/<id>/edit` and `/leads/<id>`), the real magic-link sign-in and the API calls. Two `alpine/socat` forwarders in ZAP's network namespace map `localhost:5181/8000` inside the container to the host ports, so URLs, Host and Origin stayed exactly as in normal use. The script waited until `recordsToScan = 0` before exporting.

Totals: **14 315 messages proxied, 4 734 alert instances, 15 alert types** (0 High, 5 Medium, 5 Low, 5 Informational). Exports: `zap_report.html`, `zap_report.json`, `zap_report.md`, `zap_alerts.json.gz` (raw API list), `zap_alerts_summary.md`, `zap_urls_seen.json`, `zap_meta.json`.

| ZAP alert (plugin, risk/confidence), instances | Element / evidence | Impact | Fix | Triage |
|---|---|---|---|---|
| CSP Header Not Set (10038, Medium/High), 14 | UI pages `/`, `/leads`, `/leads/<id>`, `/leads/<id>/edit`, `/leads/new`, `/login`; also API JSON responses | no browser-side limit on injected or third-party script on pages that show lead PII | SvelteKit `csp` option + headers in `handle` | **Valid -> DEF-A3B-001** (on JSON API responses: low relevance) |
| Missing Anti-clickjacking Header (10020, Medium/Medium), 11 | `x-frame-options` absent on `/leads/<id>` (Convert button), `/leads/<id>/edit` | convert / save buttons can be framed and clicked through | `X-Frame-Options: DENY` / `frame-ancestors 'none'` | **Valid -> DEF-A3B-001** |
| X-Content-Type-Options Header Missing (10021, Low/Medium), 4 474 | every UI response incl. Vite dev module files | MIME sniffing | `nosniff` header | **Valid -> DEF-A3B-001** (count inflated by dev-server module requests) |
| Sub Resource Integrity Attribute Missing (90003, Medium/High), 24 | `<link href="https://fonts.googleapis.com/css2?...">` on every page | a tampered CDN response would be applied | self-host fonts or add `integrity` | **Valid -> DEF-A3B-003** |
| Cross-Domain JavaScript Source File Inclusion (10017, Low/Medium), 12 | `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN">` (`frontend/src/app.html:11-20`) | third-party script with DOM access to lead PII; page views of a self-hosted CRM go to the upstream's analytics property | remove or make opt-in | **Valid -> DEF-A3B-003** |
| Cross-Domain Misconfiguration (10098, Medium/Medium), 1 | `GET /api/leads/` -> `access-control-allow-origin: *` | any origin may script the API (no credentials) | allow-list only | **Valid -> DEF-A3B-002** |
| Absence of Anti-CSRF Tokens (10202, Medium/Low), 11 | SvelteKit forms `?/create`, `?/save`, `?/convert`, `?/note` | - | - | **False positive**: SvelteKit Origin check + SameSite=Lax cookies (section 4.4) |
| Server Leaks Version Information (10036, Low/High), 18 | `Server: WSGIServer/0.2 CPython/3.12.16` on the API | fingerprinting | production runs gunicorn behind a proxy | **Environment-specific** (dev `runserver`); no defect raised |
| Private IP Disclosure (2, Low/Medium), 1; Timestamp Disclosure (10096, Low/Low), 1 | constants inside `@sentry/conventions/dist/attributes.mjs` served by the Vite dev server | none | - | **False positive / dev artefact** |
| Information Disclosure - Suspicious Comments (10027, Info/Medium), 147 | comments in Vite/Svelte dev module sources | none | - | **False positive / dev artefact** (production build is minified) |
| Sensitive Information in URL (10024, Info/Medium), 3 | `/login/verify?token=<64 hex>` (magic-link token) and `/?token=...` (Vite HMR token) | the magic-link token can land in history/logs; it is single-use, short-lived and redeemed only by a second POST | carry it in a POST body or URL fragment | **Accepted risk / informational** (the Vite token is dev-only; the tokens in the reports were already consumed) |
| Session Management Response Identified (10112, Info/Medium), 4 | `oauth_code_verifier`, `jwt_*` Set-Cookie | - | - | **Informational** (used for 4.1) |
| Cookie Poisoning (10029, Info/Low), 1 | `org_id` form field reflected into the `org` cookie at `/org?/selectOrg` | the org switch is validated server-side (`POST /api/auth/switch-org/` membership) | - | **False positive** |
| User Controllable HTML Element Attribute (10031, Info/Low), 12 | form values echoed into `value=""` on `/leads/<id>/edit?/save` | XSS only if unescaped; Svelte escapes attribute values | - | **False positive** (not tested actively) |

## 6. Dependency audit

Tools: **pip-audit 2.10.1** (PyPI/OSV advisories) on the pinned requirements exported from `backend/uv.lock` with uv 0.11.33 (`backend_requirements_uv_export.txt`: 97 pinned lines, 95 distinct packages reported as checked, runtime + dev groups); **pnpm audit** (pnpm 11.17.0, node v24.22.3) on `frontend/pnpm-lock.yaml` (419 packages: 121 prod, 197 dev, 124 optional; direct-dependency versions in `frontend_direct_dependencies.txt`). Run 2026-11-24 18:23-18:46 UTC and again by `run_security.sh` at 19:52 UTC with the same result. Raw: `docs/team/results/area3b_raw/deps/`.

| Component @ version | Evidence | Likely impact | Recommended correction | Defect |
|---|---|---|---|---|
| `@sveltejs/kit` 3.0.1 (direct; the UI server of W1/W2) | 5 advisories: GHSA-m9j8-jcmv-hp69 (High, server secrets into the client bundle), GHSA-3r8g-jcqq-3p5j (High, form-data DoS), GHSA-rqp5-r3wg-vg35, GHSA-mw6w-2fmv-pvw3, GHSA-6cf5-gc4q-fm3x (Moderate) | secret disclosure at build time, UI-server DoS/crash | upgrade to >= 3.1.1 | DEF-A3B-007 |
| `follow-redirects` 1.16.0 (via `axios` 1.20.0; server-side calls to Django carry the Bearer JWT) | GHSA-q3jh-wrc6-jgq8, GHSA-8r9p-f939-6h3c, GHSA-mrwp-f3q8-3g9p (High) | credential header kept on a cross-origin redirect | upgrade axios / follow-redirects >= 1.16.2 | DEF-A3B-007 |
| `@sveltejs/adapter-node` 6.0.0 | GHSA-rqw3-x7hx-mm3p (Moderate) | production server crash | >= 6.0.1 | DEF-A3B-007 |
| `glob` 13.0.6, `minimatch` 10.2.6 (build tooling) | GHSA-3g3m-2fjr-6pw4, GHSA-g3hv-75wg-m249 (Moderate) | dev/build only | update with the toolchain | DEF-A3B-007 (low) |
| `pillow` 12.3.0 (via weasyprint) | 42 advisories, all fixed in 13.0.0 (e.g. PYSEC-2026-4327, GHSA-4rr5-89j8-mwwm, GHSA-78g4-xqwv-q3g8) | memory corruption / DoS on crafted images during PDF rendering (not on the W1/W2 path) | `uv lock --upgrade-package pillow` | DEF-A3B-008 |
| `brotli` 1.2.0 (via fonttools) | PYSEC-2026-4322/4323 (CVE-2026-111497), fix 1.2.1 | decoder out-of-bounds write on untrusted data | upgrade | DEF-A3B-008 |
| `pyasn1` 0.6.4 (via google-auth) | CVE-2026-119194..119197, fix 0.6.5 | CPU/memory DoS on crafted ASN.1 | upgrade | DEF-A3B-008 |

**Verified controls (no known vulnerability at audit time)** on the W1/W2 server path: Django 6.1.2, djangorestframework 3.18.3, djangorestframework-simplejwt 5.5.1, PyJWT 2.15.1, cryptography 50.0.2, psycopg 3.3.6, django-cors-headers 4.9.0, celery 5.6.3, kombu 5.6.2, redis 8.1.0, whitenoise 6.12.0, gunicorn 26.2.0 (92 of 95 Python packages clean).

## 7. Findings, root cause, corrective and preventive actions

| ID | Finding | Component | Severity | Risk | Root cause | Corrective action | Preventive action |
|---|---|---|---|---|---|---|---|
| DEF-A3B-001 | UI pages without CSP / XFO / nosniff / Referrer-Policy | SvelteKit server (`vite.config.js`, `hooks.server.ts`) | Major | Medium | headers implemented only on Django, but the browser talks to SvelteKit | add headers + CSP in `handle` / kit `csp` | SC-04 + ZAP in CI |
| DEF-A3B-002 | CORS `*` on the API | `.env.docker:34` -> `settings.py:606` | Minor | Low | dev-convenience flag in the quick-start env overrides the allow-list | disable, use allow-list | refuse allow-all outside dev; SC-05 |
| DEF-A3B-003 | Google Analytics (upstream property) + Google Fonts without SRI on every CRM page | `frontend/src/app.html:5-20` | Major | Medium | SaaS template shared with the self-hosted build | remove / opt-in, self-host fonts | CI check for third-party scripts; CSP |
| DEF-A3B-005 | DB outage answered as 403 "login again" | `get_company.py:293-296` | Minor | Low | catch-all `except Exception` in the auth middleware | catch token errors only, 503 on DB errors | review rule, outage test |
| DEF-A3B-007 | Vulnerable frontend deps (kit 3.0.1, follow-redirects 1.16.0, adapter-node 6.0.0) | `frontend/pnpm-lock.yaml` | Major | Medium | no audit/update gate | upgrade | `pnpm audit --audit-level=high` in CI, Renovate |
| DEF-A3B-008 | Vulnerable backend transitive deps (pillow, brotli, pyasn1) | `backend/uv.lock` | Minor (for Leads) | Low-Medium | no audit/update gate | `uv lock --upgrade-package ...` | pip-audit in CI |
| DEF-A3B-009 | Cookie lifetimes > token lifetimes; Secure tied to NODE_ENV | login/org/hook cookie code | Minor | Low | lifetimes hard-coded separately from the token config | derive from token exp; Secure on HTTPS | SC-01/02 regression |

DEF-A3B-004 and DEF-A3B-006 (recovery / data integrity) are reported in `area3b_performance.md`. Each defect file names the product risk it belongs to; the R-ids are assigned by the team's risk register.
