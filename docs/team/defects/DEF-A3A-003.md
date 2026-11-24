# DEF-A3A-003: Text below the WCAG AA contrast ratio (nav count, avatar initials, "next action" label)

| Field | Value |
|---|---|
| Component | `frontend/src/lib/v2/styles/v2.css` (`.v2-link .v2-count`, `.v2-avatar`), `frontend/src/lib/v2/components/NextAction.svelte` (label colour) |
| Found by | Area 3a accessibility audit: axe-core `color-contrast` (serious) and Lighthouse `color-contrast`, 2026-11-24 |
| Requirement / rule | WCAG 2.1 SC 1.4.3 Contrast (Minimum), AA: 4.5:1 for normal-size text |
| Severity | Major (axe impact "serious"; low-vision users cannot read the lead count, the avatar initials and the headline label "Waiting for a reply" on the UC-02 key screen) |
| Priority | High (P2) for the lead detail screen (3 nodes), Medium for the count badge (all screens, 4.39 vs 4.5) |
| Status | Fixed (commit `fix(a11y): ...`), verified by the after-scan (`color-contrast` 0 nodes on all three screens) |
| Triage decision | Accept, fix now with token-based colours so dark mode keeps working |
| Pareto category | Accessibility: colour contrast |
| Linked risk | **R-10** UI not usable with keyboard / assistive technology or misleading (`docs/team/mgmt/03_risk_register.md`) |
| FR / BR | UC-02 key screen (FR-08, FR-10) |

## Measured (before, axe-core 4.14.1)

| Element | Colours | Ratio | Needed |
|---|---|---|---|
| `a[aria-current="page"] > .v2-count` (sidebar lead count, 11px) | #78716c on #f5f5f4 | 4.39:1 | 4.5:1 |
| `.v2-avatar` (lead initials in the header, 16px) | #78716c on #e7e5e4 | 3.82:1 | 4.5:1 |
| `.v2-next-body > .v2-label` "Waiting for a reply" (10px) | #ea580c on #f9ebe4 | 3.05:1 | 4.5:1 |

## Root cause

Secondary text uses the `--v2-slate` / `--v2-ember` tokens directly on tinted backgrounds; the tokens were only checked against the white/paper canvas (slate on paper is 4.6:1, just passing), not against the tints they are actually rendered on.

## Corrective action

Colours derived from the same tokens, pulled toward `--v2-ink`: `color-mix(in srgb, var(--v2-slate) 60%, var(--v2-ink))` for count and avatar (computed 7.5:1 and 6.5:1), `color-mix(in srgb, var(--v2-ember) 70%, var(--v2-ink))` for the ember label (4.99:1). Dark mode uses the dark tokens, so the mix moves toward the light ink there and contrast also rises.

## Preventive action

axe `color-contrast` in CI (see DEF-A3A-002); check new tokens against every background they are placed on.
