# DEF-A3A-001: Lead page shows a stray "," instead of "—" for a missing e-mail / phone

| Field | Value |
|---|---|
| Component | `frontend/src/routes/(app)/leads/[id]/+page.svelte` (right rail "Reach", `<dd>` for Email and Phone, lines 552-560 at baseline) |
| Found by | Area 3a, UC-02 automation (failure screenshot of `USAB-W2`, lead without e-mail), 2026-11-24 |
| Requirement / rule | UC-02 step 2 (system shows the lead); the component's own comment: "An em dash where a field is empty ... '—' reads as a fact nobody has filled in" |
| Severity | Minor (cosmetic / content; a screen reader announces "comma" as the e-mail value) |
| Priority | Low (P3) |
| Status | Fixed (commit `fix(a11y): ...`, see `docs/team/results/area3a_a11y_fix.patch`) |
| Triage decision | Accept, fix with the one-screen accessibility fix (same screen, one-character change) |
| Pareto category | UI content / presentation |
| Linked risk | **R-10** UI not usable with keyboard / assistive technology or misleading (`docs/team/mgmt/03_risk_register.md`) |
| FR / BR | FR-11 / BR-02b context (the e-mail is the conversion precondition, so its absence must read clearly) |

## Steps to reproduce

1. Sign in as `sqe.user@example.com`; create a lead with a last name and a phone but no e-mail (`UC-01-AF1`).
2. Open `/leads/<id>` and look at "Reach" in the right rail.

## Expected

Email: "—" (as Website, Stage, Industry already show).

## Actual (before the fix)

Email: "," (and Phone: "," when no phone). Seen in `tests/team/e2e/test-results/.../test-failed-1.png` of the first `USAB-W2` run, and in the HTML: `{:else},` in the template.

## Root cause

Typo in the Svelte template: the `{:else}` branch renders a literal `,` instead of `—` (present in the upstream baseline `f63fe8cf`). No component test covers the empty state of the rail.

## Corrective / preventive action

Corrected to `{:else}—{/if}` for both fields. Preventive: a component or Playwright check of the empty-state rendering of record rails (the UC-01-AF1 lead is a ready fixture).
