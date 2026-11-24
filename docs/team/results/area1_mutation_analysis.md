# Area 1: mutation testing of the business-rule module

## 1. Setup (as run)

| Item | Value |
|---|---|
| Tool | mutmut 3.8.1 (`tools/mutation/Dockerfile`: `repo-backend` image + `uv pip install mutmut==3.8.1`), Python 3.12.16, Linux container (mutmut needs `fork()`; the host is Windows) |
| Config | `tools/mutation/mutmut_setup.cfg` (copied as `setup.cfg` into a throw-away workspace = copy of `backend/` + `tests/team/{conftest.py,pytest.ini,unit}`), `use_git_change_detection=false`, test selection `tests/team/unit` |
| Runner | `tools/mutation/run_mutmut.sh <label>` (`--tmpfs /app` hides the backend baked into the image, so only the mutated copy is importable; the running API container and `backend/` are never touched) |
| Mutated code | functions of `leads/workflow.py`, `leads/access.py`, `leads/source_rules.py`, `leads/updates.py`, `leads/services.py`, the methods of `LeadCreateSerializer`, and `common.permissions.is_org_admin` (mutant-name patterns in `run_mutmut.sh`) |
| Not mutated by mutmut | module-level constants (mutmut 3 mutates only inside functions): `workflow.py` sets, the serializer's field limits (`min_value`/`max_value`). These are exactly what the **custom operators** cover (section 4). |
| Out-of-scope mutants | mutmut also generates mutants for the other functions of `serializer.py` / `permissions.py`; they are reported as `not checked` (154) and excluded from the score |
| Score | (killed + timeout) / (mutants run); `no tests` and `survived` count as not detected (`tools/mutation/check_score.py`) |
| Raw output | `docs/team/results/area1_raw/mutation/` (`mutmut_<label>.log`, `_results.txt`, `_cicd_stats.json`, `_survivors.diff`, `custom_<label>.json/.txt`, timing files) |

Commands: `bash tools/mutation/run_mutmut.sh before|after` and `MUTATION_IMAGE=area1-mutmut bash tools/mutation/run_custom.sh before|after` (from the repo root).

## 2. Scores

| Run | Date (local) | Mutants run | Killed | Survived | No tests / timeout | Not checked (out of scope) | **Score** | Duration |
|---|---|---|---|---|---|---|---|---|
| before (`mutmut_before_*`) | 2026-11-24 23:54 | 605 | 532 | 73 | 0 / 0 | 154 | **87.93 %** | 497 s |
| after (`mutmut_after_*`, + `test_mutation_survivor_killers.py`) | 2026-11-25 00:21 | 605 | 596 | 9 | 0 / 0 | 154 | **98.51 %** | 557 s |
| after, excluding the 9 argued-equivalent mutants | | 596 | 596 | 0 | | | **100 %** | |

Survivors by function (before → after): `update_lead` 26 → 1, `convert_lead_to_account` 29 → 5, `validate_status` 7 → 0, `_move_interactions` 3 → 0, `conversion_refusal` 2 → 1, `__init__` 2 → 1, `validate_source` 2 → 0, `check_source` 1 → 0, `is_org_admin` 1 → 1, `has_lead_access` / `may_delete_lead` / `visible_leads_qs` 0 → 0.

Custom operators: 17/17 killed in both runs (100 %). Gate (`tools/mutation/check_score.py --min 98 --custom-min 100`): before **FAIL** (87.93 %), after **PASS** (98.51 %), raw: `gate_before.txt`, `gate_after.txt`.

The suite grew from 221 + 6 xfail to 241 + 6 xfail tests; statement/branch coverage was already 100 % before, so every one of the 64 kills came from tests that *check more*, not from tests that *run more*. That is the point of mutation analysis on top of coverage.

## 3. Surviving mutants of the first run: classification (all 73)

Classes: **E** = equivalent (no observable behaviour differs for any valid input, or only performance / exception type differs), **MT** = missing test (behaviour never exercised), **WA** = weak assertion (exercised, outcome not asserted). "Killed by" = test added in `tests/team/unit/test_mutation_survivor_killers.py` (KILLERS) unless stated.

| # | Mutant (mutmut id) | Change | Class | Reasoning / action |
|---|---|---|---|---|
| 1 | `is_org_admin__mutmut_24` | `getattr(user, "is_superuser", False)` → default `None` | E | The default only matters when the attribute is missing; `None is True` and `False is True` are both False. No input can tell them apart. |
| 2 | `LeadCreateSerializer.__init__ _4` | `kwargs.pop("request_obj", None)` → no default | E | Without `request_obj` the original fails one line later (`None.profile` → AttributeError); the mutant fails with KeyError. Both crash; every caller passes `request_obj`. Only the exception type differs. |
| 3 | `__init__ _7` | `super().__init__(*args, **kwargs)` → drops `*args` | MT | Nobody passed the instance positionally. KILLERS `test_positional_instance_argument_is_honoured`. |
| 4 | `validate_source _4` | `self.legacy_phone` → `None` | MT | Legacy flag only checked as an attribute, never through `validate_source`. KILLERS `test_legacy_phone_source_alias_applied_through_serializer`. |
| 5 | `validate_source _8` | legacy argument dropped | MT | Same test as #4. |
| 6 | `validate_status _6` | message text "create a second ..." → "XX...XX" | WA | Test only checked `"second opportunity" in msg`. KILLERS `test_terminal_state_messages_are_exact` (full text). |
| 7-12 | `validate_status _9, _10, _11, _12, _13, _14` | parts of the "cannot be changed back" message upper-cased / wrapped in XX | WA | Test only checked `startswith(...)`. Same KILLERS test asserts the whole message. (The message is user-facing: the UI shows it as the field error.) |
| 13 | `conversion_refusal _2` | `.prefetch_related("assigned_to")` → `prefetch_related(None)` | E | Only removes a prefetch: same rows, same answer. At most one account can match (unique name per org), so the query count is equal too. Performance-only. |
| 14 | `conversion_refusal _5` | name filter removed: every account of the org is checked | MT | All refusal tests had either no account or only the same-named one. KILLERS `test_refusal_only_considers_same_named_account`. |
| 15 | `_move_interactions _21` | `updated_at=timezone.now()` dropped | WA | KILLERS `test_move_interactions_touches_only_lead_homed_rows_of_the_org` asserts `updated_at` advanced. |
| 16 | `_move_interactions _26` | `org_id=` filter dropped | MT | Defence-in-depth tenant filter; killed with a (deliberately inconsistent) interaction of another org pointing at the lead: same KILLERS test. |
| 17 | `_move_interactions _28` | `home="lead"` filter dropped | MT | An interaction of the lead already homed on an account would be re-homed. Same KILLERS test. |
| 18 | `convert_lead_to_account _16` | `name__iexact=` dropped from `get_or_create` | MT | With any unrelated account in the org the lead was filed under it. KILLERS `test_conversion_creates_new_account_when_only_other_accounts_exist`. |
| 19 | `_33` | new account `is_active` True → False | WA | Same KILLERS test asserts `is_active is True`. |
| 20 | `_54` | comments: `object_id=account.id` dropped from update | WA | Old test asserted only the comment's content type. KILLERS `test_conversion_moves_only_this_leads_comments_and_attachments`. |
| 21 | `_58` | comments: `content_type=lead_ct` dropped from the filter | E | Comments are matched by `object_id` = the lead's UUID4 as well; a row of another model with the same UUID does not occur (UUID collision). Equivalent for all realistic data. |
| 22 | `_59` | comments: `object_id=lead.id` dropped from filter | MT | Every lead comment of the org would move. Same KILLERS test (another lead's comment must stay). |
| 23 | `_60` | comments: `org=` dropped | E | A comment with this lead's UUID in another org cannot exist (UUID + the lead belongs to one org). |
| 24 | `_63` | attachments: `content_type=account_ct` dropped from update | WA | Old test asserted only `object_id`. Same KILLERS test asserts both. |
| 25 | `_68` | attachments: `content_type` filter dropped | E | As #21. |
| 26 | `_69` | attachments: `object_id` filter dropped | MT | As #22, same KILLERS test. |
| 27 | `_70` | attachments: `org` filter dropped | E | As #23. |
| 28 | `_81` | contact `first_name or ""` → `and ""` | WA | Contact fields were never asserted. KILLERS `test_contact_created_from_lead_fields[all-present]`. |
| 29 | `_82` | `first_name or ""` → `or "XXXX"` | MT | Lead without first name never converted with an e-mail. `[all-missing]`. |
| 30 | `_86` | `last_name or ""` → `or "XXXX"` | MT | `[all-missing]`. |
| 31 | `_94` | `source or ""` → `or "XXXX"` | MT | `[all-missing]`. |
| 32 | `_101` | `company_name or ""` → `and ""` | WA | `[all-present]`. |
| 33 | `_102` | `company_name or ""` → `or "XXXX"` | MT | `[all-missing]`. |
| 34 | `_130` | `contact.save(update_fields=["account"])` → `update_fields=None` | E | Saves every field of a contact that was just loaded and not otherwise changed: same row afterwards. Differs only under a concurrent write to the same contact (lost update), which a unit test cannot provoke deterministically. Recorded as equivalent-for-unit-level; a candidate for an integration/race test. |
| 35-46 | `_169, _172, _173, _176, _178, _181, _184, _185, _186, _187, _188, _190` | deal's `account`, `closed_on`, `lead_source`, `source_detail`, `source_ref`, `description`, `created_by` set to None / dropped | WA | The opportunity's copied fields were never asserted (only name/amount/probability). KILLERS `test_opportunity_copies_lead_fields`. |
| 47-49 | `update_lead _18, _22, _23` | `partial=True` → None / dropped / False | MT | With a JSON dict the result is the same (all fields optional), so the existing tests could not see it. With a **form/multipart** body (`QueryDict`) a non-partial serializer reads an absent boolean as False: a title-only PATCH would set `is_active=False`. KILLERS `test_form_encoded_partial_update_keeps_unsent_fields`. |
| 50 | `update_lead _35` | malformed JSON → `cf_payload = ""` instead of `None` | E | Next line uses `cf_payload or {}`: `""` and `None` both become `{}`. |
| 51-53 | `update_lead _40, _44, _49` | `existing=lead.custom_fields or {}` → None / dropped / `and {}` | MT | Stored custom fields not sent in the PATCH would be erased. KILLERS `test_custom_fields_not_sent_are_kept`. |
| 54-65 | `update_lead _57, _63, _64, _67, _73, _74, _77, _83, _84, _87, _93, _94` | field-name argument of `payload_id_list` → None / "XX..XX" / upper-case | WA | Old test only expected *a* ValidationError. KILLERS `test_malformed_id_list_error_names_the_field[tags|contacts|teams|assigned_to]` asserts the exact error body. |
| 66 | `update_lead _103` | tags: `org=` filter dropped | MT | Another org's tag could be attached. KILLERS `test_only_active_same_org_tags_and_same_org_teams_are_linked`. |
| 67 | `update_lead _104` | tags: `is_active=True` dropped | MT | Same KILLERS test (inactive tag). |
| 68 | `update_lead _121` | teams: `org=` filter dropped | MT | Same KILLERS test (foreign team). |
| 69 | `update_lead _125` | `assigned_by(request.profile)` → `assigned_by(None)` | MT | The assigner would alert themselves and the alert would have no actor. KILLERS `test_assigner_is_not_alerted_and_is_named_as_actor`. |
| 70-72 | `update_lead _152, _154, _162` | `on_commit(..., robust=True)` → None / dropped / False | MT | A broker outage after commit would raise into the request. KILLERS `test_assignment_mail_failure_does_not_break_the_update` (task double raises `ConnectionError`). |
| 73 | `check_source _1` | default `legacy_phone=False` → True | MT | Every test passed the flag explicitly. KILLERS `test_check_source_default_is_not_legacy`. |

Totals: 73 survivors = **9 equivalent** (#1, 2, 13, 21, 23, 25, 27, 34, 50), **27 missing test**, **37 weak assertion**. All 64 killable ones got a test.

Notable findings from the analysis (beyond the score):
* #47-49 shows a real latent risk: if `partial=True` were ever lost, form-encoded PATCHes would silently deactivate leads. The new test now guards it.
* #34 is the only equivalent mutant with a behavioural difference (concurrency); noted for the integration level.
* No surviving mutant was in `access.py` or `workflow.py`: the MCC/MC/DC and state-transition suites already killed every mutant there.

## 4. Custom business-rule operators

`tools/mutation/custom_mutants.py` defines 17 operators (≥ 2 required), each a plausible wrong implementation of one rule, applied to a fresh copy of `backend/`, then the whole unit suite runs with `-x`:

| Id | Rule | Fault injected (file) | Before | After | First failing test (after) |
|---|---|---|---|---|---|
| CM-01 | BR-01 | probability upper bound 100 -> 101 (`leads/serializer.py`) | killed | killed | `unit/test_br01_br04_create_serializer.py::test_probability_bva[P-hi-above]` |
| CM-02 | BR-01 | probability lower bound 0 -> -1 (`leads/serializer.py`) | killed | killed | `unit/test_br01_br04_create_serializer.py::test_probability_bva[P-lo-below]` |
| CM-03 | BR-01 | amount floor removed (`leads/serializer.py`) | killed | killed | `unit/test_br01_br04_create_serializer.py::test_opportunity_amount_bva[A-lo-below]` |
| CM-04 | BR-03 | converted is no longer terminal (`leads/workflow.py`) | killed | killed | `unit/test_br03_status_state_machine.py::test_workflow_sets_are_exactly_the_documented_ones` |
| CM-05 | BR-03 | closed becomes terminal (`leads/workflow.py`) | killed | killed | `unit/test_br03_status_state_machine.py::test_workflow_sets_are_exactly_the_documented_ones` |
| CM-06 | BR-03 | guard checks target instead of source state (`leads/serializer.py`) | killed | killed | `unit/test_br03_status_state_machine.py::test_allowed_transition[T-assigned->converted]` |
| CM-07 | BR-02 | creator compared by Profile id instead of User id (access) (`leads/access.py`) | killed | killed | `unit/test_br02_access_mcc.py::test_has_lead_access_mcc[M03]` |
| CM-08 | BR-02 | swap admin/creator: delete needs admin AND creator (`leads/access.py`) | killed | killed | `unit/test_br02_access_mcc.py::test_may_delete_lead_mcc[D2]` |
| CM-09 | BR-02 | assignee may delete (`leads/access.py`) | killed | killed | `unit/test_br02_access_mcc.py::test_may_delete_lead_mcc[D1]` |
| CM-10 | BR-02 | superuser flag: truthy instead of literally True (`common/permissions.py`) | killed | killed | `unit/test_br02_access_mcc.py::test_is_org_admin_equivalence_classes[flag-int-1]` |
| CM-11 | FR-06 | e-mail no longer required when creating as converted (`leads/serializer.py`) | killed | killed | `unit/test_br01_br04_create_serializer.py::test_init_email_required_only_when_creating_as_converted[I3-converted]` |
| CM-12 | BR-04 | e-mail uniqueness case-sensitive (`leads/serializer.py`) | killed | killed | `unit/test_br01_br04_create_serializer.py::test_dt_e3_duplicate_email_rejected_case_insensitive[E3-upper]` |
| CM-13 | BR-04 | update does not exclude the lead itself (`leads/serializer.py`) | killed | killed | `unit/test_br01_br04_create_serializer.py::test_dt_e4_update_keeps_its_own_email` |
| CM-14 | BR-04 | uniqueness checked across all orgs (`leads/serializer.py`) | killed | killed | `unit/test_br01_br04_create_serializer.py::test_same_email_in_another_org_is_allowed` |
| CM-15 | FR-10 | is_converted flag ignored by converts() (`leads/updates.py`) | killed | killed | `unit/test_def_a1_001_is_converted_text.py::test_multipart_patch_with_is_converted_false_does_not_convert` |
| CM-16 | BR-02 | conversion refusal ignores case of account name (`leads/services.py`) | killed | killed | `unit/test_fr10_fr11_services.py::test_refusal_r3_matching_account_not_accessible` |
| CM-17 | FR-07 | legacy aliases not applied (`leads/source_rules.py`) | killed | killed | `unit/test_fr07_source_rules.py::test_check_source_accepts[S07]` |

Score: 17/17 = 100 % before and after (`custom_before.json`, `custom_after.json`).

Observations (the runner stops at the first failure, `-x`, so only the first killing test is recorded): CM-04/CM-05 are first detected by `test_workflow_sets_are_exactly_the_documented_ones`, a direct assertion on the rule set; whether the behavioural transition tests would also catch them alone was not measured. CM-15 is first detected by the strict-xfail DEF-A1-001 regression test turning into an XPASS (the mutant happens to make `converts()` ignore the text flag); by inspection `test_converts_decision_table[C3]` (`is_converted: True` must convert) fails on it too.

## 5. Threshold used by the CI gate

* **mutmut score >= 98 %** on the in-scope functions (`MUTATION_MIN` in `.github/workflows/pr-quality-gate.yml`). Evidence: the after-run reached 596/605 = 98.51 %, and every remaining survivor was argued equivalent, so 98.51 % is the practical ceiling of this code. 98 % (rounded down) means a pull request may add at most ~3 undetected mutants per ~600 before the gate blocks; a PR that removes or weakens a single assertion typically re-opens several (e.g. the message test alone covers 7). The before-run (87.93 %) would have been blocked.
* **custom operators: 100 % killed** (`--custom-min 100`) and 0 operator errors: each operator is a business-rule fault we decided must always be detected. An operator whose pattern no longer matches is an *error*, which also fails the gate, so a refactor of a rule forces the operator to be updated with it (the fix-PR scenario does exactly that for CM-15).
