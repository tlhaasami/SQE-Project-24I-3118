# Area 1: uncovered code in the business-logic scope (justification)

**Result: nothing in scope is uncovered.** The final unit run reports 100.00 % statement and 100.00 % branch coverage (239 statements, 100 branches, 0 missed, 0 partial) for the business-logic module defined in `docs/team/00_system_and_scope.md` section 7 (`docs/team/results/area1_coverage_scope_term.txt`).

No `# pragma: no cover`, no `exclude_lines` inside an in-scope function and no test-only branch was added to product code. The product code is unmodified baseline code.

## What is excluded, and why (scope, not convenience)

`tests/team/unit/coverage_scope.cfg` measures the same 7 files as the shared `tests/team/.coveragerc`, and additionally removes the blocks that the scope document puts **outside** the business-logic module. coverage.py excludes a whole `class` / `def` body when its header line matches an `exclude_also` regex; each regex matches exactly one out-of-scope top-level block:

| File | Excluded blocks (whole class / function) | Why out of scope |
|---|---|---|
| `backend/leads/serializer.py` | `LeadResponderSerializer`, `LeadSerializer`, `LeadPickerSerializer`, `LeadCreateSwaggerSerializer`, `LeadPatchSwaggerSerializer`, `CreateLeadFromSiteSwaggerSerializer`, `LeadDetailEditSwaggerSerializer`, `LeadCommentEditSwaggerSerializer`, `_visible_lead_count`, `LeadStageSerializer`, `LeadPipelineSerializer`, `LeadPipelineListSerializer`, `LeadKanbanCardSerializer`, `LeadMoveSerializer` | Read/list representation, OpenAPI schema stubs and the kanban/pipeline board: not part of W1 (create) or W2 (status change / convert). Only `LeadCreateSerializer` (lines 143-299) enforces BR-01, BR-03, BR-04, FR-06, FR-07. |
| `backend/common/permissions.py` | `may_configure`, `may_admin`, `can_mass_import`, `HasOrgContext`, `IsOrgAdmin`, `IsSuperAdmin` | Org-settings / import / platform-admin permissions and DRF permission classes. Only `is_org_admin` (lines 11-53) is an input of BR-02. `HasOrgContext` (FR-02, 403 without token) is verified at the API level. |

For transparency the same suite is also reported with the shared whole-file config (`tests/team/.coveragerc`, no exclusions): `docs/team/results/area1_coverage_wholefile_term.txt`. The lines missed there are exactly the excluded blocks above.

## Code that is reachable only in theory (covered anyway)

| Location | Branch | How it was covered |
|---|---|---|
| `serializer.py:297` `if request and hasattr(request, "profile") and request.profile.org` | request without `profile`, profile with `org=None` | Both views always pass a request whose profile has an org, so these are defensive. Covered by `test_create_does_not_default_currency[request-without-profile / profile-without-org]` with a hand-built request object. |
| `services.py:218-222` `opp_name_parts` empty -> `"Opportunity <id>"` | lead with an amount but no first name, last name or company | Reachable through the API (all name fields optional); covered by `O4-amount-only`. |
| `permissions.py:48` `profile is None` | no profile | Views reject a request without org context earlier (`HasOrgContext`); covered by calling `is_org_admin(None)` directly (MCC row I1). |
| `updates.py:68-71` malformed custom_fields JSON text | `json.loads` raises | Covered by `test_update_custom_fields_saved[malformed-text]`. |

## Short-circuit combinations (MCC) that cannot be executed

Not a coverage gap but recorded here for completeness: of the 16 MCC rows of `has_lead_access`, all 16 input combinations are executed, but only 5 distinct *evaluated* condition vectors exist because `or` short-circuits (details and proof by query counting: `docs/team/mcc/mcc_tables.md` section 2).
