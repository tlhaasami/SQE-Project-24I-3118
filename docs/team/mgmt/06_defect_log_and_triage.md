# 06 Defect log, triage, Pareto and root cause analysis

All 35 defect records found by the four areas (A1: 3, A2: 17, A3a: 6, A3b: 9) are consolidated here. Source records: `docs/team/defects/DEF-*.md` (one file per defect, with steps, expected/actual, raw evidence, root cause and fix). Machine-readable log: `06_defect_log.csv`; numbers: `generated_metrics.json`; both produced by `python scripts/team/build_mgmt_artifacts.py`.

**GitHub Issues.** The brief asks for defects as GitHub Issues. The repository has not been pushed yet (no remote), so the issues are **prepared, not created**: `github_issues.json` / `.csv` (title, labels `severity:*`, `priority:*`, `status:*`, `area:*`, `risk:R-xx`, body = the defect record) and `scripts/team/create_github_issues.sh` (uses `gh label create`, `gh issue create`, `gh issue close`; `DRY_RUN=1` prints the commands). **Pending human step**: push, `gh auth login`, run the script, then put the issue URLs (written to `github_issue_urls.tsv`) into the PDF.

## 1. Lifecycle and triage policy

| State | Meaning | Entered when |
|---|---|---|
| New | recorded with reproduction and evidence | the test that found it is saved (strict `xfail` or failing check) |
| Triaged: Accepted / Deferred / Rejected / Duplicate | decision recorded in the `Triage decision` field | triage (below) |
| Open | accepted, not fixed | after triage |
| Fixed (verified) | fix committed and the finding test/scan re-run green | re-test passes (e.g. after-fix axe/Lighthouse) |
| Closed | fixed and verified, or Won't fix / Duplicate with reason | |
| Reopened | a Fixed defect fails its re-test again | counted in the reopen rate |

Triage rules: **Severity** = impact on the user/data (Critical: irreversible loss or cross-tenant leak with no workaround; Major: wrong/lost business data, crash of a valid request, missing security control; Minor: rule weakness or degraded behaviour with a workaround; Trivial: cosmetic/consistency). **Priority** = fix order from severity x risk level x fix cost (High: before release; Medium: next iteration; Low: backlog). **Decision**: Accept-and-fix (High priority, in scope), Accept-defer (needs a product decision or off the W1/W2 path), Reject/Won't fix (by design), Duplicate (same root cause and same symptom as an earlier record). Every open defect with an automated reproduction is kept as a **strict xfail**, so a fix turns the run red (XPASS) and forces the record to be updated.

Test-management triage decisions taken in this step: **DEF-A3A-005 closed as Duplicate of DEF-A3B-003** (the same Google Analytics snippet in `frontend/src/app.html`; Area 3a handed it to Area 3b, which logged it together with the Google Fonts SRI finding). Each record's text-only "linked risk" was replaced by its register id (R-01..R-14).

## 2. Consolidated defect log

| ID | Title | Sev. | Prio. | Status | Triage decision | Category (normalised) | Risk | FR/BR | Area | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| DEF-A1-001 | PATCH with is_converted=false (text) converts the lead | Major | High | Open | Accept: fix in the scoped module via a pull request (the "documented fix" scenario); test kept as strict ... | Input validation & error handling | R-01 | BR-03 FR-08 FR-10 | A1 | [DEF-A1-001.md](../defects/DEF-A1-001.md) |
| DEF-A1-002 | blank or null status is accepted on create | Minor | Low | Open | Deferred: needs a product decision (upstream may intend "no status yet" as a valid state; then FR-06 / ... | Business rule / state / data mapping | R-03 | BR-03 FR-06 | A1 | [DEF-A1-002.md](../defects/DEF-A1-002.md) |
| DEF-A1-003 | a lead's 0 % probability becomes 25 % on the converted deal | Minor | Medium | Open | Deferred to product owner: either carry 0 through (pass None only when the lead had no value) or document ... | Business rule / state / data mapping | R-01 | BR-01 FR-10 | A1 | [DEF-A1-003.md](../defects/DEF-A1-003.md) |
| DEF-A2-001 | A first + last name longer than 255 characters in total gives HTTP 500. On PATCH the change is still saved, and the lead can no longer be deleted. | Major | High | Open | Accept and fix. Truncate in get_entity_name ([:255], as cases/ callers already do) or validate the ... | Input validation & error handling | R-06 | FR-01 FR-04 FR-09 FR-13 | A2 | [DEF-A2-001.md](../defects/DEF-A2-001.md) |
| DEF-A2-002 | A request with no token or a malformed token gets 403 instead of 401, and no WWW-Authenticate header | Minor | Medium | Open | Accept as a weakness, defer the fix. Clients and the frontend cannot tell "log in again" (401) apart from ... | API consistency / HTTP semantics / messages | R-09 | FR-02 | A2 | [DEF-A2-002.md](../defects/DEF-A2-002.md) |
| DEF-A2-003 | An unknown or foreign assignee id in assigned_to is silently dropped (200) | Minor | Medium | Open | Accept as a weakness, defer the fix. The client believes the lead is assigned, but the assignee never gets ... | Input validation & error handling | R-02 | BR-02 FR-12 | A2 | [DEF-A2-003.md](../defects/DEF-A2-003.md) |
| DEF-A2-004 | An empty JSON body {} creates an anonymous lead (no name, e-mail, company or title) | Minor | Low | Open | Accept as a weakness, defer the fix. The upstream UI requires a name, but the API does not, so empty rows ... | Input validation & error handling | R-03 | FR-01 | A2 | [DEF-A2-004.md](../defects/DEF-A2-004.md) |
| DEF-A2-005 | Error responses use five different JSON shapes | Minor | Low | Open | Accept as a weakness. Clients need special cases for each shape. Documented in openapi/leads_api.yaml ... | API consistency / HTTP semantics / messages | R-12 | FR-02 FR-09 | A2 | [DEF-A2-005.md](../defects/DEF-A2-005.md) |
| DEF-A2-006 | A non-UUID lead id returns Django's HTML 404 page instead of JSON | Trivial | Low | Open | Accept as a weakness, won't fix in scope. With DEBUG on, the page also lists the URL patterns (DEF-A2-017). | API consistency / HTTP semantics / messages | R-12 | FR-12 | A2 | [DEF-A2-006.md](../defects/DEF-A2-006.md) |
| DEF-A2-007 | Upstream API docs say 403 for a same-org lead the caller may not open; the API returns 404 | Minor | Low | Open | Accept: documentation defect. The code behaviour (404, which hides the lead's existence) is the safer ... | Documentation / spec mismatch | R-14 | BR-02 FR-12 | A2 | [DEF-A2-007.md](../defects/DEF-A2-007.md) |
| DEF-A2-008 | website accepts any text, not only URLs | Trivial | Low | Open | Accept as a weakness, defer the fix. | Input validation & error handling | R-03 | FR-01 | A2 | [DEF-A2-008.md](../defects/DEF-A2-008.md) |
| DEF-A2-009 | PUT conversion needs email in the body even when the lead already has one, and the error message is misleading | Minor | Low | Open | Accept as a weakness. PATCH and PUT apply BR-02b differently. | API consistency / HTTP semantics / messages | R-01 | BR-02 FR-10 FR-11 | A2 | [DEF-A2-009.md](../defects/DEF-A2-009.md) |
| DEF-A2-010 | Invalid limit / offset values are silently replaced by defaults | Trivial | Low | Open | Accept as a weakness, won't fix. The clamping is documented in code. Recorded because a client bug ... | Input validation & error handling | R-03 | FR-03 | A2 | [DEF-A2-010.md](../defects/DEF-A2-010.md) |
| DEF-A2-011 | "" is accepted for opportunity_amount (stored as null) but refused for probability | Trivial | Low | Open | Accept as a weakness. The spec documents both behaviours (x-blank). | API consistency / HTTP semantics / messages | R-12 | BR-01 FR-04 | A2 | [DEF-A2-011.md](../defects/DEF-A2-011.md) |
| DEF-A2-012 | custom_fields of any type or with unknown keys is accepted silently | Trivial | Low | Open | Accept as a weakness. The team org defines no custom fields, so the property is excluded from generation ... | Input validation & error handling | R-03 | FR-01 | A2 | [DEF-A2-012.md](../defects/DEF-A2-012.md) |
| DEF-A2-013 | Upstream OpenAPI documents (schema.yml and the live /schema/) do not match the API: wrong limits, missing PATCH, no error responses | Major | Medium | Open | Accept. Upstream should generate the schema from the real serializer (LeadCreateSerializer with min_value ... | Documentation / spec mismatch | R-14 | BR-01 BR-03 BR-04 FR-02 FR-06 FR-10 FR-13 | A2 | [DEF-A2-013.md](../defects/DEF-A2-013.md) |
| DEF-A2-014 | A JSON array body gives HTTP 500 (AttributeError) on POST, PATCH and PUT | Major | High | Open | Accept and fix: check isinstance(request.data, dict) (return 400) before converts(). The failure is ... | Input validation & error handling | R-05 | FR-01 FR-09 | A2 | [DEF-A2-014.md](../defects/DEF-A2-014.md) |
| DEF-A2-015 | status can be blanked or nulled on update, which puts the lead in a state outside the BR-03 state machine | Minor | Medium | Open | Accept: same root cause as DEF-A1-002 (create), which this record extends with API evidence for updates. ... | Business rule / state / data mapping | R-03 | BR-03 FR-08 | A2 | [DEF-A2-015.md](../defects/DEF-A2-015.md) |
| DEF-A2-016 | The same duplicate-e-mail rule gives two different messages, and phone errors repeat themselves | Trivial | Low | Open | Accept as a weakness (message quality). No duplicate is ever stored (verified by the concurrency test). | API consistency / HTTP semantics / messages | R-04 | BR-04 FR-05 | A2 | [DEF-A2-016.md](../defects/DEF-A2-016.md) |
| DEF-A2-017 | 500 errors return Django debug pages (stack trace, settings, URL patterns) in the local stack | Minor | Low | Open | Accept: environment configuration of the team's Docker stack (DEBUG on), not upstream's production default ... | Security configuration & privacy | R-13 | FR-02 | A2 | [DEF-A2-017.md](../defects/DEF-A2-017.md) |
| DEF-A3A-001 | Lead page shows a stray "," instead of "—" for a missing e-mail / phone | Minor | Low | Fixed | Accept, fix with the one-screen accessibility fix (same screen, one-character change) | Accessibility & usability (UI) | R-10 | BR-02 FR-11 | A3A | [DEF-A3A-001.md](../defects/DEF-A3A-001.md) |
| DEF-A3A-002 | App shell has no <main> landmark; page content is outside every landmark | Major | High | Fixed | Accept, fix now (part of the one-screen fix; the change sits in the shared layout so all screens benefit) | Accessibility & usability (UI) | R-10 | FR-01 FR-08 FR-10 | A3A | [DEF-A3A-002.md](../defects/DEF-A3A-002.md) |
| DEF-A3A-003 | Text below the WCAG AA contrast ratio (nav count, avatar initials, "next action" label) | Major | High | Fixed | Accept, fix now with token-based colours so dark mode keeps working | Accessibility & usability (UI) | R-10 | FR-08 FR-10 | A3A | [DEF-A3A-003.md](../defects/DEF-A3A-003.md) |
| DEF-A3A-004 | Edit form drops the chosen status after a refused save (no-JS / pre-hydration path); next save says "Saved." without converting | Minor | Medium | Open | Accept, defer: fix in the edit page by seeding the form from result.values when present (as the create ... | Accessibility & usability (UI) | R-01 | BR-02 BR-03 FR-09 FR-11 | A3A | [DEF-A3A-004.md](../defects/DEF-A3A-004.md) |
| DEF-A3A-005 | Every signed-in page sends Google Analytics beacons (upstream property) with record URLs | Major | Medium | Closed (duplicate) | Accept; proposed fix: remove the snippet or load it only when an operator-provided env var (e.g. ... | Security configuration & privacy | R-13 | - | A3A | [DEF-A3A-005.md](../defects/DEF-A3A-005.md) |
| DEF-A3A-006 | Lighthouse SEO 50: no meta description; pages blocked from indexing (noindex) | Trivial | Low | Closed (won't fix) | Rejected as a product defect for is-crawlable: the screens are authenticated CRM records and must not be ... | Accessibility & usability (UI) | R-10 | - | A3A | [DEF-A3A-006.md](../defects/DEF-A3A-006.md) |
| DEF-A3B-001 | UI pages of both workflows are served without CSP, X-Frame-Options and X-Content-Type-Options | Major | Medium | Open | Accept; fix in the frontend server hook (no business-logic change) | Security configuration & privacy | R-07 | - | A3B | [DEF-A3B-001.md](../defects/DEF-A3B-001.md) |
| DEF-A3B-002 | API answers any Origin with Access-Control-Allow-Origin:  (CORS allow-all in the shipped Docker env) | Minor | Low | Open | Accept for the deployment config; keep for local dev only with a warning | Security configuration & privacy | R-07 | - | A3B | [DEF-A3B-002.md](../defects/DEF-A3B-002.md) |
| DEF-A3B-003 | Every CRM page loads Google Analytics (upstream property G-JNWHD22PPN) and Google Fonts without SRI | Major | Medium | Open | Accept; remove or make opt-in by configuration. Master record for the Google Analytics finding: ... | Security configuration & privacy | R-13 | - | A3B | [DEF-A3B-003.md](../defects/DEF-A3B-003.md) |
| DEF-A3B-004 | Creating a lead is not atomic; a failure after the INSERT leaves a partial lead and the retry is refused | Major | High | Open | Accept. Reproduced automatically; kept as a strict xfail test until fixed | Transaction / data integrity | R-06 | BR-04 FR-01 | A3B | [DEF-A3B-004.md](../defects/DEF-A3B-004.md) |
| DEF-A3B-005 | A database outage is reported as 403 "Organization context is required. Please login again." | Minor | Medium | Open | Accept; fix with the error-handling clean-up. Not a security hole (access is denied), but it hides outages | API consistency / HTTP semantics / messages | R-06 | FR-02 | A3B | [DEF-A3B-005.md](../defects/DEF-A3B-005.md) |
| DEF-A3B-006 | With the Celery broker (Redis) down, creating an assigned lead hangs (> 90 s, client timeout) although the lead is already committed | Major | High | Open | Accept. Same root family as DEF-A3B-004 (side effects and writes not ordered/atomic) | Transaction / data integrity | R-06 | FR-01 | A3B | [DEF-A3B-006.md](../defects/DEF-A3B-006.md) |
| DEF-A3B-007 | Frontend ships dependencies with known advisories (@sveltejs/kit 3.0.1, follow-redirects 1.16.0 via axios, @sveltejs/adapter-node 6.0.0) | Major | High | Open | Accept: upgrade in a dependency PR; no code change expected | Vulnerable dependency | R-08 | - | A3B | [DEF-A3B-007.md](../defects/DEF-A3B-007.md) |
| DEF-A3B-008 | Backend lockfile pins vulnerable transitive packages (pillow 12.3.0, brotli 1.2.0, pyasn1 0.6.4) | Minor | Medium | Open | Accept: bump in a dependency PR (uv lock --upgrade-package pillow --upgrade-package brotli ... | Vulnerable dependency | R-08 | - | A3B | [DEF-A3B-008.md](../defects/DEF-A3B-008.md) |
| DEF-A3B-009 | Session cookies outlive the tokens they carry (refresh cookie 365 days vs 14-day token; access cookie 1 day vs 1-hour token); Secure only when NODE_ENV=production | Minor | Low | Open | Accept; align in the next frontend change | Session management | R-09 | - | A3B | [DEF-A3B-009.md](../defects/DEF-A3B-009.md) |

Counts (`generated_metrics.json`): 35 records, 34 unique (1 duplicate). Unique by severity: Major 11, Minor 16, Trivial 7, Critical 0. Status: Open 30, Fixed 3 (DEF-A3A-001/002/003, commit `36e7a6a`, verified by the after-fix scans), Closed won't fix 1 (DEF-A3A-006), Closed duplicate 1 (DEF-A3A-005). **Open Major (9)**: DEF-A1-001, DEF-A2-001, DEF-A2-013, DEF-A2-014, DEF-A3B-001, DEF-A3B-003, DEF-A3B-004, DEF-A3B-006, DEF-A3B-007.

## 3. Pareto analysis by category

The areas named categories slightly differently; they were normalised to 9 categories (mapping `CATEGORY` in `scripts/team/build_mgmt_artifacts.py`; each record's original category is kept in `06_defect_log.csv`). Unique records (34).

| # | Category | Defects | % | Cumulative % | Defect ids |
|---|---|---|---|---|---|
| 1 | Input validation & error handling | 8 | 23.5 | 23.5 | A1-001, A2-001, A2-003, A2-004, A2-008, A2-010, A2-012, A2-014 |
| 2 | API consistency / HTTP semantics / messages | 7 | 20.6 | 44.1 | A2-002, A2-005, A2-006, A2-009, A2-011, A2-016, A3B-005 |
| 3 | Accessibility & usability (UI) | 5 | 14.7 | 58.8 | A3A-001, A3A-002, A3A-003, A3A-004, A3A-006 |
| 4 | Security configuration & privacy | 4 | 11.8 | 70.6 | A2-017, A3B-001, A3B-002, A3B-003 |
| 5 | Business rule / state / data mapping | 3 | 8.8 | 79.4 | A1-002, A1-003, A2-015 |
| 6 | Documentation / spec mismatch | 2 | 5.9 | 85.3 | A2-007, A2-013 |
| 7 | Transaction / data integrity | 2 | 5.9 | 91.2 | A3B-004, A3B-006 |
| 8 | Vulnerable dependency | 2 | 5.9 | 97.1 | A3B-007, A3B-008 |
| 9 | Session management | 1 | 2.9 | 100.0 | A3B-009 |

![Pareto chart](img/pareto_defects.png)

Reading: the first five categories hold 79.4 % of the defects; input validation / error handling and API consistency alone hold 44 %. Most of these are cheap to fix in one place (a type guard before `converts()`, one exception handler, one error envelope), so the Pareto points fix effort at the request-handling edge of `LeadListView` / `LeadDetailView`. By **severity** the picture differs: 4 of the 9 open Majors sit in the small categories transaction/data integrity (2) and security configuration (2), plus one vulnerable dependency. That is why release criteria RC-1 and RC-3 are not driven by the Pareto head alone.

## 4. Defect metrics

| Metric | Value | Computation / evidence |
|---|---|---|
| Defect density, business-logic scope | **12.3 defects / KLOC** | 9 defects located in the 7 scope files (DEF-A1-001/002/003, A2-004/009/011/014/015/016) / 734 ncloc (SonarQube project `sqe-crm-leads-scope`, `results/area1_sonar_metrics.json`) |
| Defect density, Leads backend module | **2.4 defects / KLOC** | 15 defects located in `backend/leads/**` / 6 280 ncloc (sum over `backend/leads/` files in `results/area1_raw/sonar/measures_tree_sqe-crm-backend.json`) |
| Defects per FR | **3.15 FR links per FR** (41 links / 13 FRs); 27 of 34 unique defects trace to at least one FR | `FR / BR` of each record; highest FR-01 (8), FR-10 (6), FR-02 (5); FR-07 has 0 |
| Reopen rate | **0 %** (0 reopened / 4 resolved) | only 3 fixes were made (one a11y commit, re-scanned once) + 1 won't fix: too small a sample to say much about process quality |
| Fix rate | 4 / 34 unique resolved (12 %) | the project tested, it did not own the product backlog; fixes were limited to the one-screen a11y fix and the prepared DEF-A1-001 PR |
| Detection by area | A1 3, A2 17, A3a 6, A3b 9 | record ids |

The scope density is high because it counts weaknesses found by EP/BVA and state-transition tests aimed exactly at those 734 lines (the most intensively tested code); it is not comparable with industry figures based on field defects.

## 5. Root cause analysis (5 Whys + fishbone) of major defects

Four major defects are analysed: two below (from Areas 1 and 3b) and two from Area 2 in `results/area2_rca.md` (summarised in 5.3). Fishbone images are generated by `build_mgmt_artifacts.py` (`img/fishbone_<id>.png`).

### 5.1 DEF-A1-001 (Major, R-01): `PATCH` with `is_converted=false` sent as form text converts the lead

**5 Whys**
1. Why is the lead converted? `LeadDetailView.patch` took the conversion path because `converts(request.data)` returned True (`backend/leads/updates.py:28-33`).
2. Why did `converts()` return True for "false"? It evaluates `bool(data.get("is_converted"))`, and any non-empty string, including "false", "False" and "0", is truthy in Python.
3. Why is the value a string? The endpoint accepts DRF's default `FormParser` / `MultiPartParser`; form bodies carry every value as text. Only JSON delivers a real boolean.
4. Why was the text not parsed as a boolean? `converts()` runs before any serializer (the view uses it to decide whether to open the conversion transaction), so DRF's `BooleanField` parsing never applies to this flag.
5. Why was this not caught? Upstream tests send JSON only; no equivalence class "boolean as text" exists, and nothing double-guards an irreversible action (BR-03 makes conversion terminal).

**Fishbone** (text; image below): *Method*: flag parsed with `bool()`; edit vs convert decided before validation. *Machine/framework*: DRF accepts form and multipart; form values are strings. *Material/data*: "false"/"0" are truthy strings; JSON clients send a real false. *Measurement*: tests use JSON only; no EP class for text booleans. *People*: assumption that only JSON/UI clients exist; irreversible path not double-guarded. *Environment/process*: no review rule for irreversible actions; no mutation testing upstream.

![Fishbone DEF-A1-001](img/fishbone_DEF-A1-001.png)

**Corrective action**: parse the flag like DRF's `BooleanField` ("false", "0", "no", "off", "" -> False): patch `ci_scenarios/fix_pr/0002-*.patch`, verified locally (step 1: 7 failed; step 2: 255 passed, coverage 100 %, mutation 98.52 %; `ci_scenarios/local_verification.txt`). Close the record with the PR link after the GitHub run. **Preventive actions**: (1) EP class "boolean as text" for every boolean input in the generator and unit suite; (2) rule: an irreversible state change requires an explicit, validated signal (serializer-validated `status == "converted"`), never a truthiness check; (3) custom mutation operator CM-15 (`is_converted` ignored) stays in the CI mutation gate.

### 5.2 DEF-A3B-004 (Major, R-06): creating a lead is not atomic

**5 Whys**
1. Why does a failed create leave a lead behind? The INSERT is already committed when a later statement (assignees, tags, contacts) fails, so the 500 does not roll it back (`backend/leads/views/lead_views.py` `LeadListView.post`, lines 449-498).
2. Why is the INSERT committed early? The non-converting path runs in autocommit; `with transaction.atomic(): serializer.save(...)` wraps only the INSERT, and the related writes follow outside it.
3. Why only the INSERT? `_atomic_when_converting` (lines 70-94) opens a transaction only for converting requests; its docstring shows upstream fixed partial writes for conversion and did not extend it to plain creation. `ATOMIC_REQUESTS` is off.
4. Why can the user not repair it by retrying? The retry hits BR-04 (e-mail unique per org) and is refused with 400 "already uses that email address", so the lead stays without its assignee and the assignee is never notified.
5. Why was it not found before? No failure-injection tests exist upstream; failure handling was only considered for conversion; DB/broker outages were never rehearsed.

**Fishbone** (text; image below): *Method*: autocommit on the non-converting path; related writes after the INSERT outside a transaction. *Machine/framework*: `ATOMIC_REQUESTS` off; `atomic()` block ends before tags/assignees. *Material/data*: assignees/tags/contacts written separately; e-mail `.delay()` not `on_commit` (same family as DEF-A3B-006). *Measurement*: no failure-injection tests; only conversion was made atomic. *People*: fix applied to conversion only; retry refused as duplicate not foreseen. *Environment/process*: no "one transaction per request" review rule; outages not rehearsed.

![Fishbone DEF-A3B-004](img/fishbone_DEF-A3B-004.png)

**Corrective action**: wrap the whole non-converting create (and `put`) in one transaction (`transaction.atomic()` around the `post` body, or `ATOMIC_REQUESTS=True` for the API) and publish the e-mail task in `transaction.on_commit` with a bounded retry (also fixes DEF-A3B-006). **Preventive actions**: (1) the strict-xfail recovery test `test_create_lead_db_down_after_insert_leaves_no_partial_record` stays in CI and becomes a normal regression test once it XPASSes; (2) the "fail after first write" test-double pattern for every multi-statement write path (create, PUT, merge); (3) review rule: one transaction per state-changing request, side effects only `on_commit`.

### 5.3 Area 2 major defects (full 5 Whys and fishbones in `results/area2_rca.md`)

| Defect | Root cause (last why) | Corrective | Preventive | Fishbone |
|---|---|---|---|---|
| DEF-A2-001 (Major, R-06): first + last name > 255 chars -> 500, PATCH committed, lead undeletable | derived `Activity.entity_name` (up to 511 chars) written untruncated in a post_save signal after validation; update path not atomic; no combined-boundary tests; the unit DB (SQLite) does not enforce varchar | truncate in `get_entity_name` (`[:255]`); atomic update/delete; repair stored rows | combined-field BVA in the generator; API tests on Postgres; review rule for derived values written to fixed-length columns | `img/fishbone_DEF-A2-001.png` |
| DEF-A2-014 (Major, R-05): JSON array body -> 500 | `converts()` reads `request.data.get` in a decorator before the serializer's "Expected a dictionary" check; malformed shapes never tested | type guard -> 400 before `converts()` | generator class "wrong JSON type" for every object body; coding rule: no logic on `request.data` before validation without a type guard | `img/fishbone_DEF-A2-014.png` |
| DEF-A2-013 (Major, R-14): upstream OpenAPI does not match the API | schema generated from swagger-only serializers; rules in `validate_*`/views invisible; `schema.yml` never regenerated, no contract test | generate from the real serializer, add 4xx responses, regenerate | CI `spectacular --validate` + diff; contract tests (`check_contract`) in the pipeline | text in `area2_rca.md` |

![Fishbone DEF-A2-001](img/fishbone_DEF-A2-001.png)

![Fishbone DEF-A2-014](img/fishbone_DEF-A2-014.png)

**Common root cause across the four**: logic that runs *outside* the validated, transactional core of a request (a pre-validation decorator, a post-save signal, writes after a short `atomic()` block). One systemic preventive action covers all of them: validate first, then perform every write and side effect of a request in one transaction, with `on_commit` for external effects.

## 6. Link to the risk register

Every API, accessibility, security and performance finding has severity, risk id and fix in its record and in the log above; risk-level summary in `03_risk_register.md` s.3. API findings map to R-01, R-03, R-04, R-05, R-06, R-12, R-13, R-14; accessibility to R-10 (and R-01 for DEF-A3A-004); security to R-06 (DEF-A3B-005), R-07, R-08, R-09, R-13; performance: no defect (R-11 met its targets).
