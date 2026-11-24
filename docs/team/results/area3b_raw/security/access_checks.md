# Security checks verified by Playwright (access_checks)

* run_at: `2026-11-24T20:04:03.349Z`
* ui: `http://localhost:5181`
* api: `http://localhost:8000`
* zap_proxy: `http://localhost:8090`
* org: `SQE Team Org`
* accounts: `ADMIN=sqe.admin@example.com, USER=sqe.user@example.com, USER(2nd member)=sqe.user2@example.com`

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

Totals: 12 PASS / 0 FAIL of 12.
