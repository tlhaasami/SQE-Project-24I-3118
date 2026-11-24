# DEF-A3A-004: Edit form drops the chosen status after a refused save (no-JS / pre-hydration path); next save says "Saved." without converting

| Field | Value |
|---|---|
| Component | `frontend/src/routes/(app)/leads/[id]/edit/+page.svelte` (form state seeded only from `data.form`, ignores `result.values` returned by `+page.server.ts` `fail(400, { values, ... })`) |
| Found by | Area 3a, exploration while automating UC-02-EF1 (a click before hydration submitted natively), then reproduced deterministically with JavaScript disabled: `tests/team/e2e/specs/defects.spec.ts` (2 tests, `test.fail` with this id), 2026-11-24 |
| Requirement / rule | UC-02 minimal guarantee F1/F3 and usability: after a refusal the form must keep what the user entered (the New-lead form does: UC-01-EF1) |
| Severity | Minor (the server state stays correct; the user can be misled into believing a conversion happened) |
| Priority | Medium (P3): realistic on slow first loads (hydration took 5-20 s on the dev server) and without JS |
| Status | Open |
| Triage decision | Accept, defer: fix in the edit page by seeding the form from `result.values` when present (as the create page does) |
| Pareto category | Usability: lost user input / misleading feedback |
| Linked risk | **R-01** Conversion done wrongly (unintended, duplicate, wrongly refused or with altered data); irreversible (`docs/team/mgmt/03_risk_register.md`) |
| FR / BR | FR-09, FR-11, BR-02b, BR-03 |

## Steps to reproduce (automated: `npx playwright test specs/defects.spec.ts`)

1. Browser context with `javaScriptEnabled: false`, signed in as USER (cookie injection).
2. Lead without e-mail (status `assigned`). Open `/leads/<id>/edit`, choose Status "Converted", "Save changes".
3. The server refuses: "The server refused this change / email: This lead needs an email address before it can be converted. The contact record is created from it." (correct).
4. Observe the Status select. Enter an e-mail and "Save changes" again.

## Expected

Step 4: Status still shows "Converted"; the second save converts the lead ("Converted." with links).

## Actual (raw Playwright errors, run 2026-11-25)

* `expect(locator('#f-status')).toHaveValue("converted")` -> Received: `"assigned"`
* `expect(getByRole('status')).toContainText("Converted.")` -> Received: `"Saved. Changes to “NoJs2 0b10b3fd” are on the record.  Back to the lead"`; the lead stays `assigned` (it now has the e-mail).

## Root cause

`let form = $state(untrack(() => ({ ...data.form })))` re-seeds from the stored lead on every server render; unlike `leads/new/+page.svelte` it does not spread `result?.values`. With JS the enhanced submit keeps component state, so the bug only shows without JS / before hydration, which no test exercised.

## Corrective / preventive action

Seed with `{ ...data.form, ...(result?.values ?? {}) }`. Preventive: keep the two `defects.spec.ts` tests (they flip to "unexpected pass" once fixed) and add a no-JS project for form flows.
