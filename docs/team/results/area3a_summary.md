# Area 3a summary: use cases, browser end-to-end, usability and accessibility

Owner: 24I-3118 (solo). System: BottleCRM (Django-CRM) Leads module, local Docker stack (UI :5181, API :8000), baseline `f63fe8cf`.
Everything below was executed; numbers are copied from the raw files listed in section 7.

## 1. Use cases

| ID | Name | Actor | FR / BR | Main flow | Alternative flows | Exception flows |
|---|---|---|---|---|---|---|
| UC-01 | Create a lead (W1) | USER (ADMIN alike) | FR-01, FR-03..FR-07; BR-01, BR-04 | MF: New lead -> name, company, unique e-mail -> Create -> lead page, status Assigned | AF1 minimal (last name only); AF2 fully qualified (In process, Referral, value 9999999999.99 = upper limit, owner = colleague); AF3 cancel | EF1 duplicate e-mail, other case (BR-04, server); EF2 no name (client); EF3 value -0.01 (BR-01 below, client); EF4 value 10000000000.00 (BR-01 above, server) |
| UC-02 | Change a lead's status / convert it (W2) | creator / owner USER | FR-08..FR-12; BR-02a/b, BR-03 | MF: lead -> Edit -> Assigned -> In process -> Save -> "Saved." -> pill In process | AF1 convert on the lead page; AF2 convert on the edit form; AF3 close then reopen (closed reversible) | EF1 no e-mail (BR-02b); EF2 already converted, repeat from a stale tab (BR-03 terminal); EF3 other USER's lead -> 404 (BR-02a); EF4 same-named account the USER cannot open (BR-02b) |

Full use cases (preconditions, trigger, numbered flows, branch points, resulting states, success / failure postconditions): `docs/team/usecases/use_cases.md`.

## 2. Browser end-to-end results (Playwright 1.64.0, Chromium 156, 1 worker)

Two complete runs of `scripts/team/run_e2e.sh` (raw console: `area3a_e2e_<tag>_console.txt`):

| Run | UI | Code | Tests | Expected | Unexpected | Flaky | Duration |
|---|---|---|---|---|---|---|---|
| `after_fix_5190` (2026-11-24 19:08-19:25 UTC) | :5190 | upstream + fix 36e7a6a | 23 | **23** (21 passed + 2 expected-fail DEF-A3A-004) | 0 | 0 | 826 s |
| `before_fix_5181` (2026-11-24 19:25-19:41 UTC) | :5181 (stack) | upstream | 23 | **23** (21 passed + 2 expected-fail DEF-A3A-004) | 0 | 0 | 792 s |

Per use-case flow (both runs passed every flow; no `hydration-retry` and no browser console error annotation in either run):

| Use case | Flows automated | Passed | Failed | Test ids |
|---|---|---|---|---|
| UC-01 | 1 MF + 3 AF + 4 EF = 8 | 8 | 0 | UC-01-MF (real magic-link login), AF1..AF3, EF1..EF4 |
| UC-02 | 1 MF + 3 AF + 4 EF = 8 | 8 | 0 | UC-02-MF, AF1..AF3, EF1..EF4 |
| Usability (Section 3) | 2 | 2 | 0 | USAB-W1, USAB-W2 |
| axe-core scans | 3 screens | 3 | 0 | A11Y-AXE-create/detail/edit |
| Defect repros | 2 | 2 expected-fail | 0 | DEF-A3A-004 (x2) |

Every flow test asserts the shown result (texts, pills, panels, focus, aria state) and the postcondition through the REST API with the actor's token (plus other roles where visibility is the rule) and/or a reload.

## 3. Section 3 automated usability tests

| Test | Workflow | Rejected value (rule) | Error shown (asserted) | Correction -> confirmation | Keyboard | Metrics (run after_fix_5190) |
|---|---|---|---|---|---|---|
| USAB-W1 | W1 create | e-mail already used in the org (BR-04) | `role=alert` "The server refused this lead" / "email: Another lead in this organisation already uses that email address."; values kept | new e-mail -> redirect to the lead page, heading "Kay Board ...", pill "Assigned", API read-back | Tab order asserted: f-first > f-last > f-company > f-email > f-owner > f-jobtitle > f-phone > f-website > f-status > f-source > f-source-detail > f-source-ref > f-industry > f-amount > f-notes > "Create lead"; Shift+Tab back f-notes > f-amount > f-industry; submit by Enter in a field, then Enter on the button | 199 keystrokes, 1 rejected submit, 4.3 s on task |
| USAB-W2 | W2 convert (edit form) | status Converted without e-mail (BR-02b) | "1 field still needs you" + "Converting creates a Contact, and a contact without an email cannot be reached."; `aria-invalid=true`, `aria-describedby=e-email`, focus on Email | e-mail entered -> "Converted." + View account; API: converted, 1 account, 1 contact, 1 deal | - | 1 rejected submit, 5.1 s on task |

## 4. Accessibility: Lighthouse 13.6.0 + axe-core 4.14.1, before / after

| Screen | Lighthouse accessibility before -> after | Best practices | SEO | axe violations rules / nodes before -> after | Merged unique issues before -> after (both / axe only / LH only, before) |
|---|---|---|---|---|---|
| create (UC-01 key) | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 18 -> **0 / 0** | 20 -> 2 (2 / 16 / 2) |
| **detail (UC-02 key, fixed screen)** | 94 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 12 -> **0 / 0** | 14 -> 2 (4 / 8 / 2) |
| edit (UC-02 secondary) | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 17 -> **0 / 0** | 19 -> 2 (2 / 15 / 2) |

The 2 remaining issues per screen are Lighthouse SEO audits (`meta-description`, `is-crawlable` from an intentional `noindex`), triaged in DEF-A3A-006.

**Like-for-like re-run (review fix G3, 2026-11-25).** The table above compares before on :5181 with after on the separate dev server :5190. Lighthouse and axe were re-run on **:5181** after the stack's frontend restart (which serves fix `36e7a6a`; `<main>` present: axe `landmark-one-main` + `region` pass, Lighthouse `landmark-one-main` = 1 on all three screens):

| Screen | LH accessibility before (:5181) -> after (:5181) | Best practices | SEO | axe rules / nodes |
|---|---|---|---|---|
| create | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 18 -> **0 / 0** |
| detail | 94 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 12 -> **0 / 0** |
| edit | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 17 -> **0 / 0** |

Identical to the :5190 "after" numbers, so the conclusion does not depend on the port. Raw: `area3a_after_restart_5181_review/` (README, `area3a_lighthouse_after_restart_5181_*`, `area3a_axe_after_restart_5181_*`, consoles); merged: `area3a_a11y_compare_5181_like_for_like.{md,json}`.

Merged findings (each counted once; details, user impact, fixes and prioritisation: `area3a_a11y_findings.md`):

| # | Issue | Found by | Element | Severity | Priority | Status |
|---|---|---|---|---|---|---|
| A1 | contrast 3.05:1, "next action" label | both | `.v2-next-body > .v2-label` | serious | P1 | fixed (4.99:1) |
| A2 | no main landmark | both | `html` (layout `<div class="v2-main">`) | moderate | P1 | fixed |
| A3 | content outside landmarks (16 / 8 / 15 nodes) | axe | `.v2-field`, `textarea`, `.pair` ... | moderate | P1 (same root cause as A2) | fixed |
| A4 | contrast 3.82:1, avatar initials | both | `.v2-avatar` | serious | P2 | fixed (6.54:1) |
| A5 | contrast 4.39:1, sidebar count | both | `a[aria-current="page"] > .v2-count` | serious | P2 | fixed (7.52:1) |
| S1 | no meta description | Lighthouse | `head` | SEO | P4 | deferred |
| S2 | `noindex` | Lighthouse | `meta[name=robots]` | SEO | - | won't fix (by design) |

Fix: commit `36e7a6a fix(a11y): main landmark, AA contrast and empty-value dash on the lead detail screen` (4 files, +24/-9), patch `area3a_a11y_fix.patch`.

## 5. Defects logged

| ID | Title | Severity | Priority | Status | Pareto category |
|---|---|---|---|---|---|
| DEF-A3A-001 | Lead page shows "," for missing e-mail / phone | Minor | P3 | Fixed (36e7a6a) | UI content / presentation |
| DEF-A3A-002 | No `<main>` landmark; content outside landmarks | Major | P2 | Fixed (36e7a6a) | Accessibility: semantics |
| DEF-A3A-003 | Text below 4.5:1 contrast (3 elements) | Major | P2 | Fixed (36e7a6a) | Accessibility: contrast |
| DEF-A3A-004 | Edit form drops the chosen status after a refused save (no-JS / pre-hydration); next save says "Saved." without converting | Minor | P3 | Open (2 expected-fail tests) | Usability: lost input |
| DEF-A3A-005 | Google Analytics beacons (upstream property) with record URLs on every page | Major | P2 | Open (handed to Area 3b) | Privacy / third-party script |
| DEF-A3A-006 | Lighthouse SEO 50 (meta description, noindex) | Trivial | P4 | Won't fix / deferred | SEO (n/a) |

## 6. Deviations and notes

* **Where the fix was verified.** The stack's frontend container runs the Vite dev server on a Windows bind mount; it did not pick up source edits (no file-watch events; `touch` inside the container did not help either). Restarting it would have interrupted the other workstreams' live tests, so a **second dev server of the same frontend image** was started on port 5190 (`docker compose run -d --no-deps --name sqe-a3a-fe-5190 -p 5190:5190 frontend ... vite dev --port 5190`, own Vite cache dir `/tmp/vite-a3a-cache`), same backend and DB. "before" = :5181 (upstream code), "after" = :5190 (upstream + 36e7a6a). The stack's :5181 will serve the fix after its next restart. Served HTML check: :5190 `<main class="v2-main"` true / :5181 false.
* **Hydration.** The dev server hydrates pages 5-20 s after the HTML arrives; clicks before that submit forms natively (no client checks). Tests wait for proven hydration (a reactive hint must react to typing) and reload once after 40 s without hydration (annotation `hydration-retry`). That path exposed DEF-A3A-004.
* **UC-02-EF2.** A browser reload after an enhanced (JS) conversion is a GET, not a re-POST, so the repeat conversion is triggered from a second tab opened before the conversion.
* **Lighthouse sign-in.** First attempt sent the cookies with `extraHeaders`; the second audited page ended on `/login`. Final method: cookies set in the browser over CDP (puppeteer-core) + `disableStorageReset`; every report's `finalDisplayedUrl` is checked to be the requested screen. Desktop preset. chrome-launcher needed a fixed port (9333) on this machine.
* **Commit trailer.** Commits carry `Co-Authored-By: Claude Opus 5.5` (the model that did the work) instead of the requested "Sonnet 5.5".
* Magic-link login is used in `UC-01-MF` with `sqe.user2@example.com` (upstream limit 5 links / address / hour, so the other tests use cookie injection).

## 7. Evidence files

All paths relative to the repository root.

* Use cases: `docs/team/usecases/use_cases.md`
* Tests: `tests/team/e2e/playwright.config.ts`, `global-setup.ts`, `lib/env.ts` (cookie + magic-link login, API read-back, cleanup, hydration waits), `lib/fixtures.ts`, `lib/axe-html.ts`, `specs/uc01_create_lead.spec.ts`, `specs/uc02_status_convert.spec.ts`, `specs/usability.spec.ts`, `specs/a11y_axe.spec.ts`, `specs/defects.spec.ts`, `tools/lighthouse_run.mjs`, `tools/a11y_merge.mjs`
* Runner: `scripts/team/run_e2e.sh`
* Playwright reports: `docs/team/results/area3a_playwright_{after_fix_5190,before_fix_5181}/` (`html/index.html`, `results.json`, `junit.xml`); raw consoles `area3a_e2e_{after_fix_5190,before_fix_5181}_console.txt`
* axe: `area3a_axe_{before,after}_{create,detail,edit}.{json,html}`
* Lighthouse: `area3a_lighthouse_{before,after}_{create,detail,edit}.report.{json,html}`, `area3a_lighthouse_{before,after}_summary.json`
* Merge / comparison: `area3a_a11y_compare.{json,md}`, findings `area3a_a11y_findings.md`; like for like on :5181: `area3a_a11y_compare_5181_like_for_like.{json,md}`, raw `area3a_after_restart_5181_review/` (review fix G3)
* Fix: commit `36e7a6a`, `area3a_a11y_fix.patch`
* Defects: `docs/team/defects/DEF-A3A-001.md` .. `DEF-A3A-006.md`
* Effort: `docs/team/effort_log.csv` (rows `area3a`)

Note: the `before` axe/Lighthouse files were regenerated by the `before_fix_5181` run (19:25-19:41 UTC); the numbers are identical to the first before-run committed in 588ff71.
