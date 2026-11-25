# Area 1: uncovered code in the business-logic scope (justification)

**Result (after the review fixes, 2026-11-25): nothing in scope is uncovered.** The unit run reports 100.00 % statement and 100.00 % branch coverage, **489 statements, 202 branches, 0 missed, 0 partial**, over the 8 in-scope files of `docs/team/00_system_and_scope.md` section 7 (`docs/team/results/area1_coverage_scope_term.txt`, raw run `area1_raw/review_fixes/pytest_unit_after.txt`). Before the review fixes the scope was smaller (7 files, 239 statements / 100 branches, also 100 %; kept in `area1_raw/review_fixes/before_review_fixes/`): the W2 rules that live in `leads/views/lead_views.py` and `HasOrgContext` were not measured (finding F1).

No `# pragma: no cover`, no `exclude_lines` inside an in-scope function and no test-only branch was added to product code. The product code is unmodified baseline code.

## The single scope config

`tests/team/unit/coverage_scope.cfg` is the only coverage configuration of the unit gate (the CI job, `scripts/team/run_all_area1.sh` and the README command all pass it). The former second file `tests/team/.coveragerc` measured whole files, so the README command built on it reported 86 % instead of reproducing the gate; it was removed. coverage.py excludes a whole `class` / `def` body (decorators included) when its header line matches an `exclude_also` regex; each regex matches exactly one out-of-scope block:

| File | Excluded blocks (whole class / function) | Why out of scope |
|---|---|---|
| `backend/leads/serializer.py` | `LeadResponderSerializer`, `LeadSerializer`, `LeadPickerSerializer`, `LeadCreateSwaggerSerializer`, `LeadPatchSwaggerSerializer`, `CreateLeadFromSiteSwaggerSerializer`, `LeadDetailEditSwaggerSerializer`, `LeadCommentEditSwaggerSerializer`, `_visible_lead_count`, `LeadStageSerializer`, `LeadPipelineSerializer`, `LeadPipelineListSerializer`, `LeadKanbanCardSerializer`, `LeadMoveSerializer` | read/list representation, OpenAPI schema stubs, kanban/pipeline board: not part of W1 (create) or W2 (status change / convert). `LeadCreateSerializer` enforces BR-01, BR-03, BR-04, FR-06, FR-07 and is in scope. |
| `backend/common/permissions.py` | `may_configure`, `may_admin`, `can_mass_import`, `IsOrgAdmin`, `IsSuperAdmin` | org-settings / import / platform-admin permissions. In scope: `is_org_admin` (BR-02a) and, since the review fixes, `HasOrgContext` (FR-02, the gate of every W1/W2 request). |
| `backend/leads/views/lead_views.py` | `lead_list_queryset`, `_choice_pairs`, `LeadUserOptionSerializer`, `LeadPipelineStageRefSerializer`, the methods `get_totals`, `_next_offset`, `get_context_data` (both views), `get` (both views), `LeadDetailView.post` (comment / attachment upload) | the read side of the module (list, totals, detail page context) and the comment / attachment upload: no W1/W2 write and no business rule of the test basis. In scope: `_atomic_when_converting`, `_conversion_refused`, `LeadListView.post`, `LeadDetailView.get_object / put / patch / delete`. |

For transparency the same coverage data is also reported per **whole file** (no exclusions) with `coverage report --rcfile=/dev/null --include=<the 8 files>`: `docs/team/results/area1_coverage_wholefile_term.txt`. The lines missed there are exactly the excluded blocks above.

## Code reachable only in a race or with a broken environment (covered with a named test double)

| Location | Branch | How it was covered |
|---|---|---|
| `lead_views.py:455-474` `except IntegrityError` (e-mail / other) | the DB constraint fires although `validate_email` passed | only reachable in a race between two creates (the serializer's duplicate check runs first). Covered by a stub of `LeadCreateSerializer.save` raising `IntegrityError` with an e-mail and a non-e-mail message (`test_w1_w2_views.py::test_post_integrity_error_is_400[email-race / other-constraint]`, `test_mutation_view_killers.py::test_integrity_error_naming_email_in_capitals_is_the_email_400`). |
| `lead_views.py:572-576` row lock for a conversion | `select_for_update` (SQLite ignores the lock) | the branch is executed by every conversion test; the locking decision itself is asserted on the queryset (`test_conversion_looks_the_lead_up_with_a_row_lock_and_edits_do_not`). A real lock race needs PostgreSQL and two concurrent requests: recorded as a concurrency test for the integration level. |
| `serializer.py:297` request without `profile` / profile with `org=None` | defensive | `test_create_does_not_default_currency[request-without-profile / profile-without-org]` with a hand-built request object. |
| `permissions.py:48` `profile is None` | no profile | views refuse earlier (`HasOrgContext`); covered by `is_org_admin(None)` (MCC row I1). The rule-operator mutant that removes this guard survives and is equivalent (the `getattr` defaults already answer False), see `area1_mutation_analysis.md` s.6. |
| `permissions.py:114-123` `HasOrgContext` branches (no profile attribute, profile None, no org attribute, org None, inactive) | partly unreachable through the middleware | decision table H1-H6 with `APIRequestFactory` / plain request objects plus real requests without a token, with a malformed token and with a deactivated profile (`test_w1_w2_views.py`). |

## Short-circuit combinations (MCC) that cannot be executed

Not a coverage gap, recorded for completeness: decision P (conversion precondition) has 16 input rows but 5 evaluated vectors; decision V (visibility as the views use it) has 32 input rows and 12 evaluated vectors; `has_lead_access` 16 / 5. All input rows are executed; the evaluated vectors are measured with spies / SQL inspection (`docs/team/mcc/mcc_tables.md` sections 1.2, 2.2, 3).
