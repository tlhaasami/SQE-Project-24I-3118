# Area 3a: accessibility and usability findings (Lighthouse + axe-core, merged)

Screens (signed in as USER `sqe.user@example.com`):

| Key | Screen | Use case | URL |
|---|---|---|---|
| create | New lead form | UC-01 key screen | `/leads/new` |
| detail | Lead detail (status pill, Convert) | UC-02 key screen | `/leads/<id>` |
| edit | Edit lead (status select) | UC-02 secondary screen | `/leads/<id>/edit` |

Tools and runs (all raw reports kept in this folder):

| Tool | Version | How it was run | Raw output |
|---|---|---|---|
| axe-core via `@axe-core/playwright` | 4.14.1 | `tests/team/e2e/specs/a11y_axe.spec.ts`, tags `wcag2a, wcag2aa, wcag21a, wcag21aa, best-practice`, after hydration, Chromium 156 (Playwright 1.64.0) | `area3a_axe_{before,after}_{create,detail,edit}.json` + `.html` |
| Lighthouse (Node API) | 13.6.0 | `tests/team/e2e/tools/lighthouse_run.mjs`, categories accessibility / best-practices / SEO, desktop preset, Playwright's Chromium, JWT cookies set in the browser over CDP, `disableStorageReset` | `area3a_lighthouse_{before,after}_{create,detail,edit}.report.{json,html}`, `..._summary.json` |
| Merge | own script | `tests/team/e2e/tools/a11y_merge.mjs` (same rule id + same element = one issue) | `area3a_a11y_compare.{json,md}` |

"before" = upstream frontend served by the stack (http://localhost:5181, 2026-11-24 ~23:40 PKT). "after" = the same source plus commit `36e7a6a fix(a11y): ...`, served by a second dev server of the same frontend image on http://localhost:5190 (same backend, same DB; see `area3a_summary.md`, "Deviations").

## 1. Merged findings (each issue counted once)

Counting rule (brief: "count an issue found by both tools once"): Lighthouse's accessibility audits are axe-core rules, so an issue reported by both tools for the same element is one issue. Across the three screens the tools reported **7 distinct issues** before the fix (5 accessibility, 2 SEO); the nav count badge appears on every screen but is one element of the shared sidebar and is counted once.

| # | Issue (rule) | Found by | Element(s) | Screens | User impact | Proposed fix | Severity (axe impact) | Priority | Status |
|---|---|---|---|---|---|---|---|---|---|
| A1 | Text contrast below 4.5:1, "next action" label (`color-contrast`) | both | `.v2-next-body > .v2-label` "Waiting for a reply" (#ea580c on #f9ebe4, **3.05:1**, 10px) | detail | Low-vision users cannot read the one line that tells them what the lead needs next | Darker ember for text: `color-mix(ember 70%, ink)` = 4.99:1 | Serious | **P1** | Fixed (DEF-A3A-003) |
| A2 | No main landmark (`landmark-one-main`) | both | `html` (content column is a `<div>`) | create, detail, edit | Screen-reader / keyboard users cannot jump to the content; every page starts with ~20 sidebar links (WCAG 2.4.1, 1.3.1) | `<div class="v2-main">` -> `<main class="v2-main">` in the app layout | Moderate (both tools fail the audit on every screen) | **P1** (all screens, one line) | Fixed (DEF-A3A-002) |
| A3 | Content outside landmarks (`region`, best practice) | axe only | 16 / 8 / 15 nodes, e.g. `.v2-field:nth-child(1)`, `textarea`, `.pair:nth-child(2)` | create, detail, edit | Same as A2: content not reachable by landmark navigation | Same root cause as A2; fixed by the same change | Moderate | P1 (with A2) | Fixed (DEF-A3A-002) |
| A4 | Text contrast, avatar initials (`color-contrast`) | both | `.v2-avatar` in the record header (#78716c on #e7e5e4, **3.82:1**, 16px) | detail | Initials hard to read for low-vision users (decorative, `aria-hidden`, but visible text) | `color-mix(slate 60%, ink)` = 6.54:1 | Serious | P2 | Fixed (DEF-A3A-003) |
| A5 | Text contrast, sidebar count of the active item (`color-contrast`) | both | `a[aria-current="page"] > .v2-count` (#78716c on #f5f5f4, **4.39:1**, 11px) | create, detail, edit | Count of leads barely below AA; readable for most, fails AA | Same mix: 7.52:1 | Serious | P2 (small gap, but on every screen) | Fixed (DEF-A3A-003) |
| S1 | No meta description (`meta-description`) | Lighthouse only | `head` | all | None for signed-in users (page is not indexed) | Add `<meta name="description">` in `app.html` | n/a (SEO) | P4 | Deferred (DEF-A3A-006) |
| S2 | Page blocked from indexing (`is-crawlable`) | Lighthouse only | `<meta name="robots" content="noindex">` | all | None: authenticated CRM records must not be indexed | None, intentional | n/a (SEO) | - | Won't fix, by design (DEF-A3A-006) |

Best practices: 100 on all screens before and after (no finding). Note: Lighthouse did not flag the Google Analytics beacons the app sends to a third party on every page (found in the Playwright request log instead: DEF-A3A-005).

Prioritisation used: (1) axe impact (serious > moderate), (2) whether the element is on a use case's key screen and carries task information (A1 is the task headline), (3) reach (how many screens), (4) fix effort. A1-A5 were fixed in one commit; S1/S2 are not accessibility issues.

## 2. Findings from the automated usability tests and source review (not reported by either tool)

| # | Finding | Evidence | User impact | Proposed fix | Severity / priority | Status |
|---|---|---|---|---|---|---|
| U1 | Empty e-mail / phone shown as "," | `USAB-W2` failure screenshot; template `{:else},` | Screen reader reads "comma"; sighted users see a stray mark | Render "—" | Minor / P3 | Fixed (DEF-A3A-001) |
| U2 | Edit form forgets the chosen status after a refused save without JS / before hydration | `specs/defects.spec.ts` (2 expected-fail tests) | User adds the missing e-mail, sees "Saved." and believes the lead was converted | Seed the edit form from `result.values` | Minor / P3 | Open (DEF-A3A-004) |
| U3 | Positive: keyboard order and error messaging on the New-lead form are correct | `USAB-W1`: Tab order = DOM order of the 15 fields + "Create lead"; Shift+Tab walks back; Enter submits; server refusal is a `role="alert"` naming the field; values kept | - | - | - | Verified |
| U4 | Positive: client-side refusals move focus to the field and link the message | `UC-01-EF2/EF3`, `USAB-W2`: `aria-invalid="true"`, `aria-describedby="e-email"`, focus on the field | - | - | - | Verified |

## 3. Before / after (from `area3a_a11y_compare.md`)

| Screen | Lighthouse accessibility before -> after | Best practices | SEO | axe violations (rules / nodes) before -> after | Merged unique issues before -> after |
|---|---|---|---|---|---|
| create | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 18 -> **0 / 0** | 20 -> 2 (SEO only) |
| **detail (fixed screen)** | 94 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 12 -> **0 / 0** | 14 -> 2 (SEO only) |
| edit | 93 -> **100** | 100 -> 100 | 50 -> 50 | 3 / 17 -> **0 / 0** | 19 -> 2 (SEO only) |

Contrast measured by axe after the fix (`area3a_axe_after_detail.json`, passes): `.v2-next-body > .v2-label` #ac450f on #f9ebe4 **4.99:1**; `.v2-avatar` #534e4a on #e7e5e4 **6.54:1**; active `.v2-count` #534e4a on #f5f5f4 **7.52:1**. `landmark-one-main` and `region` are in `passes`.
