# DEF-A3A-002: App shell has no `<main>` landmark; page content is outside every landmark

| Field | Value |
|---|---|
| Component | `frontend/src/routes/(app)/+layout.svelte` line 90 (`<div class="v2-main">` wraps every signed-in screen) |
| Found by | Area 3a accessibility audit: axe-core 4.14.1 `landmark-one-main` (moderate) + `region` (moderate, 16 / 8 / 15 nodes) and Lighthouse 13.6.0 `landmark-one-main` on all three key screens, 2026-11-24 |
| Requirement / rule | WCAG 2.1 SC 1.3.1 Info and Relationships, SC 2.4.1 Bypass Blocks (A); axe best practice |
| Severity | Major (keyboard / screen-reader users cannot jump to the content; every visit starts with the ~20-link sidebar) |
| Priority | High (P2): one-line fix, affects every screen of both workflows |
| Status | Fixed (commit `fix(a11y): ...`); verified by the after-scan: `landmark-one-main` and `region` gone on all three screens |
| Triage decision | Accept, fix now (part of the one-screen fix; the change sits in the shared layout so all screens benefit) |
| Pareto category | Accessibility: semantics / landmarks |
| Linked risk | **R-10** UI not usable with keyboard / assistive technology or misleading (`docs/team/mgmt/03_risk_register.md`) |
| FR / BR | All UC-01 / UC-02 screens (FR-01, FR-08, FR-10) |

## Steps to reproduce

1. `cd tests/team/e2e && A11Y_LABEL=before npx playwright test specs/a11y_axe.spec.ts` (or `node tools/lighthouse_run.mjs before`).
2. Open `docs/team/results/area3a_axe_before_detail.html`.

## Expected

Exactly one `main` landmark containing the page content; sidebar in `nav`, header in `banner`, rail in `complementary`.

## Actual (before)

`html`: "Document does not have a main landmark"; `region`: e.g. `.v2-field:nth-child(1)` ... "Some page content is not contained by landmarks" (create: 16 nodes, detail: 8, edit: 15).

## Root cause

The layout uses a styled `<div class="v2-main">` for the content column. No accessibility check (axe / Lighthouse) runs in the frontend's tests or CI, so semantic regressions are not caught.

## Corrective / preventive action

`<div class="v2-main">` -> `<main class="v2-main">` (class kept, no visual change). Preventive: run `specs/a11y_axe.spec.ts` in CI and fail on new `serious`/`critical` violations.
