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

RESULTS_PLACEHOLDER

## 3. Section 3 automated usability tests

USAB_PLACEHOLDER

## 4. Accessibility: Lighthouse 13.6.0 + axe-core 4.14.1, before / after

| Screen | Lighthouse accessibility before -> after | Best practices | SEO | axe violations rules / nodes before -> after | Merged unique issues before -> after (both / axe only / LH only, before) |
|---|---|---|---|---|---|
| create (UC-01 key) | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 18 -> **0 / 0** | 20 -> 2 (2 / 16 / 2) |
| **detail (UC-02 key, fixed screen)** | 94 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 12 -> **0 / 0** | 14 -> 2 (4 / 8 / 2) |
| edit (UC-02 secondary) | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 17 -> **0 / 0** | 19 -> 2 (2 / 15 / 2) |

The 2 remaining issues per screen are Lighthouse SEO audits (`meta-description`, `is-crawlable` from an intentional `noindex`), triaged in DEF-A3A-006.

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

EVIDENCE_PLACEHOLDER
