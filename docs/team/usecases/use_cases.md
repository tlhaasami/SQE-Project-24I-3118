# Use cases (browser end-to-end), Area 3a

Owner: 24I-3118 (solo team, so the two use cases "per member" are the two below, one per workflow).
Basis: requirements and business rules in `docs/team/00_system_and_scope.md` (FR-01..FR-13, BR-01..BR-04), endpoint and UI notes in `docs/team/01_endpoints.md`, and the behaviour of the running UI (http://localhost:5181) observed with Playwright before the flows were written. Every message quoted below is the exact text the UI showed; each one is asserted by the automated test of that flow.

Automation: `tests/team/e2e/specs/uc01_create_lead.spec.ts` and `tests/team/e2e/specs/uc02_status_convert.spec.ts`. Test titles start with the flow id (`UC-01-MF`, `UC-01-AF1`, ..., `UC-02-EF4`). Every test checks (a) the result shown in the browser and (b) the postcondition read back through the REST API with the actor's own token (and another role's token when the rule is about who can see what), plus a page reload where the result must survive one.

**Document history (honest order).** This specification was first committed in `588ff71` (2026-11-24 23:51 +05:00), **after** the UC-01 flows had been automated in `d24dc2d` (23:32); the UC-02 flows were committed together with it. The flows were not written as a separate specification before automation: the Area 3a agent derived both the specification and the tests from the requirements in `00_system_and_scope.md` and the observed UI, as its brief instructed (`docs/team/mgmt/prompts/04_area3a_brief.md`, task 1: flows "derived from the requirements and the real UI behaviour"; task 2: automate every flow). The flow-to-test mapping below was checked against the committed specs; the specification therefore documents the tested behaviour rather than preceding it.

Actors (seeded, synthetic): **USER** `sqe.user@example.com`, **USER2** `sqe.user2@example.com` (role USER), **ADMIN** `sqe.admin@example.com`, org "SQE Team Org".

---

## UC-01 Create a lead (workflow W1)

| Item | Content |
|---|---|
| ID / name | UC-01 Create a lead |
| Primary actor | Sales member with role USER (ADMIN can do the same) |
| Stakeholders | Sales member (wants the lead recorded once, quickly); org ADMIN (sees every lead); colleague who is set as owner (must be able to open it) |
| Linked requirements | FR-01 (create, created_by = caller), FR-03 (visibility), FR-04 / BR-01 (numeric limits), FR-05 / BR-04 (unique e-mail per org, case-insensitive), FR-06 (status choices), FR-07 (source keys) |
| Preconditions | P1 The actor is signed in as a member of "SQE Team Org" (magic link, or JWT cookies). P2 No lead in the org uses the e-mail the actor is going to enter. |
| Trigger | The actor selects "New lead" on the Leads list (`/leads`). |
| Success postconditions | S1 Exactly one new lead row exists with the entered values, `created_by` = actor, status = the chosen status (default `assigned`), owner (`assigned_to`) = the chosen owner (default the actor). S2 The browser shows the new lead's page `/leads/<id>`. S3 The actor and every ADMIN can open it; another USER who is neither creator nor owner gets 404; the owner can open it. |
| Minimal guarantees (failure) | F1 No lead row is created when the form is refused or abandoned. F2 What the actor typed is kept on the form after a server refusal. F3 The refusal names the field and what is wrong. |

### Main flow (UC-01-MF)

1. The actor signs in and opens Leads, then selects **New lead**.
2. The system shows the "New lead" form with Status preset to **Assigned** and Owner preset to the actor.
3. The actor enters first name, last name, company and an e-mail address not used in the org.
4. The actor selects **Create lead**.
5. The system checks the input (client side: a name, e-mail format, phone pattern, non-negative value; server side: all FR-04..FR-07 rules), stores the lead with `created_by` = actor and redirects to `/leads/<id>`.
6. The system shows the lead page: heading with the full name, status pill **Assigned**, the e-mail as a link in "Reach".

Test: `UC-01-MF` (uses the **real magic-link sign-in** as USER2: `/login` -> "Continue with email" -> token read from the local DB -> `/login/verify` -> "Continue to BottleCRM" -> org picker). Asserts the defaults, the lead page, API read-back (values, `created_by`, `assigned_to`), exactly one lead with that e-mail, ADMIN 200 / other USER 404, reload.

### Alternative flows

| ID | Branch point | Flow | Resulting state |
|---|---|---|---|
| UC-01-AF1 Minimal lead | Step 3 | The actor enters only a last name (no e-mail, no company) and continues at step 4. At step 6 the lead page additionally shows the headline **"Cannot reach"** and the **Convert lead** button is disabled with the visible reason "Add an email address first. The contact record is created from it." | Lead stored with `email` = null, status `assigned`; 1 lead with that name. |
| UC-01-AF2 Fully qualified lead | Step 3 | The actor also sets Owner = a colleague (USER2), Status = **In process**, Source = **Referral**, Estimated value = **9999999999.99** (BR-01 upper limit, exactly at the limit) and continues at step 4. | Lead stored with status `in process`, source `referral`, amount `9999999999.99`, `assigned_to` = USER2, `created_by` = USER; page shows "In process", "Referral", "9,999,999,999.99"; USER2 (the owner) can open it (200). |
| UC-01-AF3 Actor cancels | Step 4 | Instead of Create the actor selects **Cancel**. The system returns to `/leads`. The use case ends. | Nothing stored (0 leads with that name). |

### Exception flows

| ID | Branch point | Flow | Resulting state |
|---|---|---|---|
| UC-01-EF1 Duplicate e-mail (BR-04) | Step 5 (server) | The e-mail is already used by another member's lead in the org, typed in a different case. The server refuses; the form stays on `/leads/new` with the alert **"The server refused this lead"** / **"email: Another lead in this organisation already uses that email address."** All typed values are kept. The actor can correct the e-mail and resume at step 4 (this recovery is automated in `USAB-W1`). | No second lead: exactly 1 lead with that e-mail, 0 with the new name. |
| UC-01-EF2 No name | Step 5 (client) | Neither first nor last name is filled. The form shows **"1 field still needs you"** / "Nothing has been saved." and under Last name **"A lead needs a name to be findable. First or last will do."**; the field gets `aria-invalid="true"` and keyboard focus. No request is sent. Resume at step 3. | 0 leads with that e-mail; 0 POST requests sent. |
| UC-01-EF3 Value below lower limit (BR-01, -0.01) | Step 5 (client) | Estimated value = -0.01 (just below 0.00). The form shows "1 field still needs you" and **"Estimated value cannot be negative."**, focus moves to the field. Resume at step 3. | Nothing stored. |
| UC-01-EF4 Value above upper limit (BR-01, 10000000000.00) | Step 5 (server) | Estimated value = 10000000000.00 (just above 9999999999.99). The client check passes; the server refuses: **"The server refused this lead"** / **"opportunity_amount: Ensure that there are no more than 10 digits before the decimal point."** Resume at step 3. | Nothing stored. |

---

## UC-02 Change a lead's status / convert it (workflow W2)

| Item | Content |
|---|---|
| ID / name | UC-02 Change a lead's status or convert it |
| Primary actor | Sales member with role USER who created the lead or is its owner (ADMIN may act on every lead) |
| Stakeholders | Sales member; ADMIN; whoever later works the Account / Contact / Deal created by conversion |
| Linked requirements | FR-08 (status changes), FR-09 (refused update leaves lead unchanged), FR-10 (conversion, terminal), FR-11 (conversion refusals), FR-12 (only ADMIN / creator / owner, else 404); BR-02 (a: access decision, b: conversion precondition), BR-03 (state machine; `closed` reversible, `converted` terminal) |
| Preconditions | P1 The actor is signed in. P2 A lead exists that the actor may open (creator or owner). P3 Its status is `assigned`, `in process`, `recycled` or `closed` (not `converted`). P4 For conversion: the lead has an e-mail and no same-named Account exists that the actor cannot open. |
| Trigger | The actor opens the lead's page `/leads/<id>`. |
| Success postconditions | S1 Status change: the new status is stored, all other fields unchanged, the page shows the new status pill. S2 Conversion: lead status `converted`; one Account (name = company), one Contact (the lead's e-mail) and exactly one Deal (Opportunity) on that Account exist; the lead no longer appears in the open/closed lists; the page shows "Already converted" and the Convert button is gone; the status control is locked. |
| Minimal guarantees (failure) | F1 A refused change leaves the lead's status and fields unchanged. F2 No Account / Contact / Deal is created by a refused conversion; a repeated conversion never creates a second deal. F3 A lead the actor may not open is not revealed (404, same as a missing record). |

### Main flow (UC-02-MF): change the status on the edit form

1. The actor opens the lead page.
2. The system shows the lead with its status pill (e.g. **Assigned**) and the Convert panel.
3. The actor selects **Edit**.
4. The system shows the edit form with the current status selected.
5. The actor selects a new non-terminal status, **In process**. The system shows the transition hint **"Assigned → In process"**.
6. The actor selects **Save changes**.
7. The system validates and stores the change (PATCH) and shows **"Saved."** / **"Changes to “<name>” are on the record."**
8. The actor selects **Back to the lead**; the system shows the status pill **In process**.

Test: `UC-02-MF` (API read-back: status `in process`, e-mail and company unchanged; reload).

### Alternative flows

| ID | Branch point | Flow | Resulting state |
|---|---|---|---|
| UC-02-AF1 Convert from the lead page | Step 3 | The actor selects **Convert lead** instead of Edit. The system converts and shows the panel **"Converted"** / **"The account, contact and deal are ready."** with links **View account**, **View contact**, **View deal**. On the next visit the page shows **"Already converted"**, pill **Converted**, no Convert button. | Lead `converted`; Account (name = company, id = the "View account" link), Contact (lead's e-mail) and exactly 1 Deal exist; lead absent from the lists. |
| UC-02-AF2 Convert on the edit form | Step 5 | The actor selects status **Converted**. The system shows the consequence **"Converting creates three records"** and marks Email **"required to convert"**. At step 7 the system shows **"Converted."** with View account / View deal links. On the edit form the status select is now disabled and labelled **"Settled"**. | Same as AF1. |
| UC-02-AF3 Close, then reopen | Step 5 | The actor selects **Closed**; hint **"Assigned → Closed · reversible, nothing is created"**; saves ("Saved."). The actor edits again, selects **Recycled** (hint "Closed → Recycled") and saves. | Status `closed` after the first save, `recycled` after the second (closed is reversible, BR-03); pill shows Closed then Recycled. |

### Exception flows

| ID | Branch point | Flow | Resulting state |
|---|---|---|---|
| UC-02-EF1 No e-mail (BR-02b) | Step 3 (AF1) / step 6 (AF2) | The lead has no e-mail. On the lead page **Convert lead** is disabled and the reason is shown as text: "Add an email address first. The contact record is created from it." On the edit form, saving with status Converted is refused before sending: **"1 field still needs you"** and under Email **"Converting creates a Contact, and a contact without an email cannot be reached."**; focus moves to Email. The actor can add an e-mail and resume (automated in `USAB-W2`). | Status unchanged (`assigned`), no Account created. |
| UC-02-EF2 Already converted (BR-03 terminal) | Step 3, after a conversion | The lead was converted meanwhile (here: in another tab of the same actor; same situation as a colleague converting it). From the page that was opened before the conversion, the actor selects **Convert lead** again. The system shows **"status: This lead is already converted. Converting it again would create a second opportunity against the same account."** The edit form's status select is disabled with **"This lead has already been converted"**. | Still `converted`; still exactly 1 Deal on the Account. |
| UC-02-EF3 Not permitted (BR-02a, FR-12) | Step 1 | A USER opens a lead created by another USER and not assigned to them. The system answers **HTTP 404** with **"That record is not here"**; no Convert button; the edit URL is also 404; a direct API PATCH is 404 too. | Lead unchanged for its owner (`assigned`). |
| UC-02-EF4 Same-named account the USER cannot open (BR-02b) | Step 3 (AF1) | An ADMIN-owned Account with the lead's company name exists. **Convert lead** is refused: **"status: An account named '<company>' already exists and you don't have access to it. Ask an admin to convert this lead or give you access."** The Convert button stays available (an ADMIN may convert). | Lead still `in process`; still exactly 1 Account with that name and 0 Deals on it. |

---

## Flow-to-test traceability

| Flow | Test (Playwright title prefix) | FR / BR | Shown result asserted | Postcondition asserted (API / reload) |
|---|---|---|---|---|
| UC-01-MF | UC-01-MF | FR-01, FR-03 | defaults, redirect, heading, pill, e-mail link | values, created_by, assigned_to, 1 row, ADMIN 200, USER 404, reload |
| UC-01-AF1 | UC-01-AF1 | FR-01 | "Cannot reach", Convert disabled + reason | email null, status assigned, 1 row, reload |
| UC-01-AF2 | UC-01-AF2 | FR-01, FR-03, FR-06, FR-07, BR-01 (at limit) | pill, source, value | status, source, amount, assigned_to, owner 200 |
| UC-01-AF3 | UC-01-AF3 | F1 | back on /leads, no row shown | 0 rows |
| UC-01-EF1 | UC-01-EF1 | FR-05, BR-04 | server alert text, values kept | 1 row with e-mail, 0 with new name |
| UC-01-EF2 | UC-01-EF2 | (UI rule: a name) | alert, field error, aria-invalid, focus | 0 POSTs, 0 rows |
| UC-01-EF3 | UC-01-EF3 | FR-04, BR-01 (below) | field error, focus | 0 rows |
| UC-01-EF4 | UC-01-EF4 | FR-04, BR-01 (above) | server alert text | 0 rows |
| UC-02-MF | UC-02-MF | FR-08, BR-03 | hint, "Saved.", pill | status, other fields, reload |
| UC-02-AF1 | UC-02-AF1 | FR-10, BR-03 | Converted panel + 3 links, "Already converted" | converted, account/contact/1 deal, left lists |
| UC-02-AF2 | UC-02-AF2 | FR-10, BR-03 | consequence, "required to convert", "Converted.", Settled | as AF1 |
| UC-02-AF3 | UC-02-AF3 | FR-08, BR-03 (closed reversible) | hints, "Saved." x2, pills | closed then recycled |
| UC-02-EF1 | UC-02-EF1 | FR-11, BR-02b | disabled + reason; field error, focus | status unchanged, no account |
| UC-02-EF2 | UC-02-EF2 | FR-10, BR-03 (terminal) | refusal text, locked select | converted, 1 deal |
| UC-02-EF3 | UC-02-EF3 | FR-12, BR-02a | 404 "That record is not here" (view + edit) | unchanged, API PATCH 404 |
| UC-02-EF4 | UC-02-EF4 | FR-11, BR-02b | refusal text, button still enabled | in process, 1 account, 0 deals |

Section 3 usability tests reuse these flows: `USAB-W1` (UC-01: keyboard-only, EF1 then MF) and `USAB-W2` (UC-02: EF1 on the edit form then AF2), see `tests/team/e2e/specs/usability.spec.ts`.
