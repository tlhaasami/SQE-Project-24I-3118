# Area 3b summary - security, performance, recovery (tables for the final PDF)

System: BottleCRM / Django-CRM, Leads module (W1 create lead, W2 change status / convert), upstream `f63fe8cf`, local Docker stack, synthetic data only. Details: `area3b_security.md`, `area3b_performance.md`, targets `area3b_perf_targets.md`; defects `docs/team/defects/DEF-A3B-001..009.md`.

## A. Access decisions verified by Playwright (final run through ZAP, 2026-11-25 01:02 +0500)

| ID | Role | Action | Expected | Observed | Result |
|---|---|---|---|---|---|
| AC-01 | USER | Create lead via UI `/leads/new` (W1) | allowed, stored with created_by = USER | redirect to `/leads/<id>`, read-back e-mail match, created_by = sqe.user | PASS |
| AC-02 | ADMIN | Open USER's lead `/leads/<id>` | allowed (200) | 200, lead shown | PASS |
| AC-03 | USER | Open ADMIN's lead | denied (404) | 404, no data | PASS |
| AC-04 | USER | Change status of own lead via UI edit (W2) | allowed, persisted | status `in process` persisted | PASS |
| AC-05 | USER (other member) | PATCH status of USER's lead | denied 404, unchanged | 404, unchanged | PASS |
| AC-06 | USER (other member) | Convert USER's lead | denied 404, not converted | 404, not converted | PASS |
| AC-07 | USER | Convert own lead via UI (W2) | allowed, converted | "Converted" panel, status `converted` | PASS |
| AC-08 | USER vs ADMIN | List leads | USER: own + assigned only; ADMIN: all | as expected | PASS |
| AC-09 | USER (assignee) | Delete ADMIN's lead | denied 403, kept | 403, kept | PASS |
| AC-10 | ADMIN | Delete USER's lead | allowed 200 | 200, then 404 | PASS |
| AC-11 | anonymous | POST /api/leads/ | denied, nothing stored | 403, nothing stored | PASS |
| AC-12 | anonymous | Open `/leads` | redirect to login | `/login` | PASS |

12 checks, all PASS. Counted from `area3b_raw/security/access_checks.json` (raw evidence unchanged): **5 allowed** (AC-01, AC-02, AC-04, AC-07, AC-10), **6 denied** (AC-03, AC-05, AC-06, AC-09, AC-11, AC-12) and **1 mixed list check** (AC-08: the same list call is allowed for both roles but filtered differently). Role decisions (an authenticated ADMIN or USER) are 10 of the 12: 5 allowed, 4 denied (AC-03, AC-05, AC-06, AC-09), 1 mixed; 5 of them through the UI (AC-01..AC-04, AC-07) and 5 through the API (AC-05, AC-06, AC-08, AC-09, AC-10). The other 2 (AC-11 API, AC-12 UI) are anonymous checks with no role at all, both denied, so they test authentication, not role-based authorisation. By channel: 6 UI (AC-01, 02, 03, 04, 07, 12) and 6 API (AC-05, 06, 08, 09, 10, 11). Earlier wording "6 allowed, 6 denied" (before review fixes) counted the mixed AC-08 as allowed and mixed the anonymous checks into the role decisions; it was wrong.

Evidence: `area3b_raw/security/access_checks.{md,json}`, `AC-*.png`, `playwright-report/`.

## B. Security controls reviewed

| Control | Observation (automated) | Source corroboration | Verdict |
|---|---|---|---|
| Session cookies | `jwt_access`/`jwt_refresh`: HttpOnly, SameSite=Lax; `org`: HttpOnly, SameSite=Strict; no Secure on http; cookie Max-Age 1 d / 365 d | `login/verify/+page.server.ts:61-74`, `org/+page.server.ts:101-121`, `settings.py:645-654` (1 h / 14 d tokens) | Present; weakness DEF-A3B-009 |
| Role checks | 10/10 role decisions (ADMIN/USER) + 2/2 anonymous checks as specified; hidden = 404 | `leads/access.py:16-59`, `lead_views.py:227,561,563-580,1168-1182`, `permissions.py:11-53,95-125` | Verified |
| Tenant isolation (RLS) | RLS enabled + forced on lead/accounts/contacts/opportunity; app role not BYPASSRLS | `rls_context.py:190-251`; `rls_policies_isolated_db.txt` | Verified |
| Security headers | API: XFO DENY, nosniff, Referrer-Policy; UI: none, no CSP | `settings.py:91-103,622`; `vite.config.js:20-29`, `hooks.server.ts:239` | Missing on UI: DEF-A3B-001 |
| CORS | foreign origin gets `ACAO: *` (no credentials) | `.env.docker:34`, `settings.py:606-612` | DEF-A3B-002 |

## C. OWASP ZAP 2.17.0 passive scan (14 315 messages, 4 734 instances, 15 alert types)

| Alert | Risk | Instances | Triage |
|---|---|---|---|
| CSP Header Not Set | Medium | 14 | Valid, DEF-A3B-001 |
| Missing Anti-clickjacking Header | Medium | 11 | Valid, DEF-A3B-001 |
| Sub Resource Integrity Attribute Missing (Google Fonts) | Medium | 24 | Valid, DEF-A3B-003 |
| Cross-Domain Misconfiguration (ACAO *) | Medium | 1 | Valid, DEF-A3B-002 |
| Absence of Anti-CSRF Tokens | Medium | 11 | False positive (SvelteKit Origin check + SameSite=Lax) |
| Cross-Domain JavaScript Source File Inclusion (Google Tag Manager) | Low | 12 | Valid, DEF-A3B-003 |
| X-Content-Type-Options Header Missing | Low | 4 474 | Valid, DEF-A3B-001 |
| Server Leaks Version Information | Low | 18 | Environment-specific (dev runserver) |
| Private IP Disclosure / Timestamp Disclosure | Low | 1 / 1 | False positive (library constants on Vite dev server) |
| Suspicious Comments | Info | 147 | False positive (dev sources) |
| Sensitive Information in URL (magic-link token, Vite token) | Info | 3 | Accepted risk (single-use token) / dev-only |
| Session Management Response Identified | Info | 4 | Informational |
| Cookie Poisoning (`org_id`) | Info | 1 | False positive (validated server-side) |
| User Controllable HTML Element Attribute | Info | 12 | False positive (Svelte escaping) |

## D. Dependency audit

| Ecosystem | Tool / version | Checked | Result |
|---|---|---|---|
| Python backend | pip-audit 2.10.1 on `uv export` of `backend/uv.lock` (uv 0.11.33) | 95 pinned packages (runtime + dev) | 48 advisories in 3 packages: pillow 12.3.0 (42, fix 13.0.0), brotli 1.2.0 (2, fix 1.2.1), pyasn1 0.6.4 (4, fix 0.6.5) -> DEF-A3B-008; W1/W2 path clean (Django 6.1.2, DRF 3.18.3, simplejwt 5.5.1, PyJWT 2.15.1, psycopg 3.3.6, cors-headers 4.9.0, celery 5.6.3, ...) |
| JS frontend | pnpm audit (pnpm 11.17.0, node 24.22.3) on `frontend/pnpm-lock.yaml` | 419 packages | 5 High + 6 Moderate: @sveltejs/kit 3.0.1 (5, fix 3.1.1), follow-redirects 1.16.0 via axios (3 High, fix 1.16.2), @sveltejs/adapter-node 6.0.0 (fix 6.0.1), glob/minimatch (build only) -> DEF-A3B-007 |

## E. Performance: `POST /api/leads/` (k6 1.4.2, isolated stack, 70 s steady window after 10 s ramp)

Targets committed before the runs (`f612b3e`, 2026-11-24 23:22, unchanged): WL-1 p95 <= 500 ms, WL-5 p95 <= 1000 ms, unexpected failures < 1 % for both.

**Run set 2 (quiet machine, re-run 2026-11-25 05:10-05:18; result of record; raw `area3b_raw/perf_rerun/`):**

| Run | VUs | p95 (ms) | Limit | Requests/s | Unexpected failures | Steady requests | Meets |
|---|---|---|---|---|---|---|---|
| WL-1 A | 1 | 163.8 | 500 | 7.24 | 0.00 % | 507 | YES |
| WL-1 B | 1 | 175.4 | 500 | 7.10 | 0.00 % | 497 | YES |
| WL-5 A | 5 | 327.8 | 1000 | 19.23 | 0.00 % | 1346 | YES |
| WL-5 B | 5 | 328.0 | 1000 | 18.93 | 0.00 % | 1325 | YES |

Run-to-run variance (A vs B p95): WL-1 11.6 ms (6.8 %), WL-5 0.2 ms (0.1 %). Worst p95 is 35 % (WL-1) and 33 % (WL-5) of the limit; DB rows created = successful POSTs in all runs; p95 recomputed from raw points matches k6 to 0.1 ms. Environment: Windows 11 Home 10.0.26300, i5-13420H 8C/12T, 32 GB, Docker 29.7.2 (VM 12 CPU / 15.4 GiB), app `4ffbf06`, Django 6.1.2 `runserver`, Postgres 16; same 3 seed leads at the start of every run. Honest note: no mutmut / Sonar / CI container ran; the idle main stack (`repo-*`, backend <= 8 % CPU) and the unrelated `qh-erp` Supabase containers (<= 5 %) were left running; host background load before the WL-1 runs was 31-44 % CPU (Windows, Docker VM, Defender, VS Code, browser), host CPU 65-80 % during WL-5 (the test itself). Why the re-run: `area3b_perf_rerun_note.md`.

**Run set 1 (contended, superseded; raw `area3b_raw/perf/`)** - taken while a mutation-testing container used ~380-400 % CPU and other jobs ran:

| Run | VUs | p95 (ms) | Limit | Requests/s | Unexpected failures | Steady requests | Meets |
|---|---|---|---|---|---|---|---|
| WL-1 A | 1 | 441.7 | 500 | 3.39 | 0.00 % | 237 | YES |
| WL-1 B | 1 | 288.4 | 500 | 4.19 | 0.00 % | 293 | YES |
| WL-5 A | 5 | 793.2 | 1000 | 8.41 | 0.00 % | 589 | YES |
| WL-5 B | 5 | 649.8 | 1000 | 10.16 | 0.00 % | 711 | YES |

Set 1 spread A vs B was 153 ms (WL-1) and 143 ms (WL-5) and p99 exceeded the p95 limit in WL-1 A (520.9 ms) and WL-5 A (1032.6 ms); on the quiet machine none of this occurs. The verdict (limits met) is the same in both sets.

## F. Recovery

| Test | Failure | Persisted after failure | After restore + retry | Result |
|---|---|---|---|---|
| Convert (W2), DB fails before contact / opportunity / lead-status write (test double, 3 cases) | `OperationalError` mid-transaction, HTTP 500 | nothing (lead `in process`, 0 account/contact/deal) | 200; exactly 1 account, 1 contact, 1 opportunity, lead converted; 2nd retry 400, no change | PASS (3/3) |
| Create (W1), DB fails on INSERT (test double) | 500 | no lead | 200, exactly 1 lead; repeat 400, still 1 | PASS |
| Create (W1) with assignee, DB fails after INSERT (test double) | 500 | **lead committed without assignee** | **400 duplicate** | strict XFAIL = DEF-A3B-004 |
| Create (W1), Postgres stopped (real, isolated stack) | 403 "login again" (8 s) | no lead | 200, exactly 1 complete lead; repeat 400 | PASS; DEF-A3B-005 |
| Create (W1) with assignee, Redis stopped (real, isolated stack) | no response, client timeout 90 s | 1 complete lead committed | 400 duplicate; final exactly 1 lead | PASS (no duplicate/partial); DEF-A3B-006 |

## G. Findings (root cause, severity, risk, fix)

| ID | Finding | Severity | Risk | Root cause | Fix |
|---|---|---|---|---|---|
| DEF-A3B-001 | UI pages without CSP / X-Frame-Options / nosniff / Referrer-Policy | Major | Medium | headers only on Django; browser talks to SvelteKit | headers + CSP in SvelteKit `handle` / kit `csp` |
| DEF-A3B-002 | API CORS `Access-Control-Allow-Origin: *` | Minor | Low | `CORS_ALLOW_ALL=True` in `.env.docker` overrides the allow-list | use the allow-list; refuse allow-all outside dev |
| DEF-A3B-003 | Google Analytics (upstream property) + Google Fonts without SRI on all CRM pages | Major | Medium | SaaS template shared with self-hosted build | remove / opt-in; self-host fonts; CSP |
| DEF-A3B-004 | Lead create not atomic: partial lead after mid-write failure, retry refused | Major | High (integrity of the shared record) | autocommit on non-converting create | one transaction per create; side effects `on_commit` |
| DEF-A3B-005 | DB outage answered as 403 "Please login again" | Minor | Low | `except Exception` in JWT middleware | catch token errors only; 503 on DB error |
| DEF-A3B-006 | Broker outage: create hangs > 90 s though committed; retry refused | Major | Medium | synchronous `.delay()` after commit, no timeout | publish `on_commit` with bounded retry; best-effort e-mail |
| DEF-A3B-007 | Frontend deps with High advisories (kit 3.0.1, follow-redirects 1.16.0) | Major | Medium | no audit/update gate | upgrade; `pnpm audit` in CI |
| DEF-A3B-008 | Backend transitive deps with advisories (pillow, brotli, pyasn1) | Minor (Leads) | Low-Medium | no audit/update gate | `uv lock --upgrade-package`; pip-audit in CI |
| DEF-A3B-009 | Cookie lifetimes > token lifetimes; Secure tied to NODE_ENV | Minor | Low | lifetimes hard-coded apart from token config | derive from token exp; Secure on HTTPS |

Pareto categories: Security configuration (001, 002, 003), Vulnerable dependency (007, 008), Transaction / data integrity (004, 006), Error handling (005), Session management (009).

## H. Evidence files

* Scripts: `scripts/team/run_security.sh`, `scripts/team/run_perf.sh`, `scripts/team/run_recovery.sh`, `docs/team/results/area3b_perf_rerun_note.md`
* Tests: `tests/team/security/` (Playwright: `access_matrix.spec.ts`, `session_controls.spec.ts`, `playwright.config.ts`, `global-setup.ts`, `lib.ts`, `zap_summary.py`), `tests/team/perf/` (`create_lead.js`, `docker-compose.area3b.yml`, `cleanup_perf_leads.py`, `perf_report.py`, `recovery/test_recovery_test_double.py`, `isolated/recovery_isolated_stack.py`)
* Security raw: `area3b_raw/security/` - `access_checks.{md,json}`, `session_controls.{md,json}`, `session_set_cookie_headers.json`, `security_headers.json`, `rls_policies_isolated_db.txt`, `AC-*.png`, `playwright-report/`, `playwright_results.json`, `playwright_console.txt`, `zap_report.{html,json,md}`, `zap_alerts.json.gz`, `zap_alerts_summary.md`, `zap_meta.json`, `zap_urls_seen.json`, `zap_passive_scanners.json`, `zap_container_log.txt`, `run_security_console.txt` (+ `attempt1..3_*` consoles of earlier attempts)
* Dependency raw: `area3b_raw/deps/` - `backend_requirements_uv_export.txt`, `backend_requirements_runtime_only.txt`, `pip_audit_backend.json`, `pip_audit_backend_stdout.txt`, `pnpm_audit_frontend.json`, `pnpm_audit_frontend_stderr.txt`, `frontend_direct_dependencies.txt`, `tool_versions.txt`
* Performance raw: `area3b_raw/perf/` (run set 1, contended, superseded) and `area3b_raw/perf_rerun/` (run set 2, quiet; additionally `preflight_quiet_check.txt`, `<run>_host_load_before/during.txt`, `<run>_docker_stats_after.txt`) - `environment.txt`, `run_perf_console.txt`, `perf_results.{md,json}`, `<run>_summary.{json,txt}`, `<run>_points.json.gz`, `<run>_k6_stdout.txt`, `<run>_docker_stats_before.txt`, `smoke/` (pre-run script check, not a measured run)
* Recovery raw: `area3b_raw/recovery/` - `test_double_pytest_output.txt`, `test_double_junit.xml`, `isolated_stack_pytest_output.txt`, `isolated_stack_junit.xml`, `isolated_stack_recovery_log.json`, `isolated_backend_log_tail.txt`, `run_recovery_console.txt`, `attempt1_*`
* Effort: `docs/team/effort_log.csv` (rows `A3B`)
