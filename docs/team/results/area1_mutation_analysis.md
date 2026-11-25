# Area 1: mutation testing of the business-rule module

> **Review fixes (2026-11-25, finding F4).** Sections 1-5 are the original analysis, kept as **before review fixes** with corrections marked inline: five mutants classified as equivalent in section 3 were killable and are now killed (#2, #21, #23, #25, #27) and #34 is not equivalent (killed by a deterministic interleaving test). The '17 custom operators' of section 4 are now called **targeted mutants** (one hand-written fault each); the **parametric custom operators** (5 AST operators that generate mutants automatically), the re-run of mutmut on the expanded unit scope (incl. the W1/W2 view methods), the analysis of all 159 new survivors and the re-justified gate thresholds are in **section 6**.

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
| 2 | `LeadCreateSerializer.__init__ _4` | `kwargs.pop("request_obj", None)` → no default | ~~E~~ **MT (corrected)**: the exception type is observable (AttributeError vs KeyError); killed by `test_mutation_review_killers.py::test_serializer_without_request_obj_raises_attribute_error_not_key_error`. Original reasoning: | Without `request_obj` the original fails one line later (`None.profile` → AttributeError); the mutant fails with KeyError. Both crash; every caller passes `request_obj`. Only the exception type differs. |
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
| 21 | `_58` | comments: `content_type=lead_ct` dropped from the filter | ~~E~~ **MT (corrected)**: a comment of another model carrying the lead's UUID is constructible (duplicate-UUID technique); killed by `test_conversion_does_not_move_other_models_rows_sharing_the_lead_uuid`. Original reasoning: | Comments are matched by `object_id` = the lead's UUID4 as well; a row of another model with the same UUID does not occur (UUID collision). Equivalent for all realistic data. |
| 22 | `_59` | comments: `object_id=lead.id` dropped from filter | MT | Every lead comment of the org would move. Same KILLERS test (another lead's comment must stay). |
| 23 | `_60` | comments: `org=` dropped | ~~E~~ **MT (corrected)**: killed as #16 with deliberately inconsistent cross-org data (comment created consistent, re-homed to another org by UPDATE since `Comment.save()` refuses it); `test_conversion_does_not_move_another_orgs_rows_pointing_at_the_lead`. Original reasoning: | A comment with this lead's UUID in another org cannot exist (UUID + the lead belongs to one org). |
| 24 | `_63` | attachments: `content_type=account_ct` dropped from update | WA | Old test asserted only `object_id`. Same KILLERS test asserts both. |
| 25 | `_68` | attachments: `content_type` filter dropped | ~~E~~ **MT (corrected)**, same test as #21. Original: | As #21. |
| 26 | `_69` | attachments: `object_id` filter dropped | MT | As #22, same KILLERS test. |
| 27 | `_70` | attachments: `org` filter dropped | ~~E~~ **MT (corrected)**, same test as #23. Original: | As #23. |
| 28 | `_81` | contact `first_name or ""` → `and ""` | WA | Contact fields were never asserted. KILLERS `test_contact_created_from_lead_fields[all-present]`. |
| 29 | `_82` | `first_name or ""` → `or "XXXX"` | MT | Lead without first name never converted with an e-mail. `[all-missing]`. |
| 30 | `_86` | `last_name or ""` → `or "XXXX"` | MT | `[all-missing]`. |
| 31 | `_94` | `source or ""` → `or "XXXX"` | MT | `[all-missing]`. |
| 32 | `_101` | `company_name or ""` → `and ""` | WA | `[all-present]`. |
| 33 | `_102` | `company_name or ""` → `or "XXXX"` | MT | `[all-missing]`. |
| 34 | `_130` | `contact.save(update_fields=["account"])` → `update_fields=None` | ~~E~~ **MT (corrected)**: a lost update is a behavioural difference; killed deterministically by simulating the concurrent writer at the one call-out between load and save (`has_contact_access` spy updates the row, then returns): `test_linking_existing_contact_does_not_overwrite_a_concurrent_change`. Original reasoning: | Saves every field of a contact that was just loaded and not otherwise changed: same row afterwards. Differs only under a concurrent write to the same contact (lost update), which a unit test cannot provoke deterministically. Recorded as equivalent-for-unit-level; a candidate for an integration/race test. |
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

Totals (before review): 73 survivors = 9 equivalent (#1, 2, 13, 21, 23, 25, 27, 34, 50), 27 missing test, 37 weak assertion. **Corrected (review F4): 3 equivalent (#1, #13, #50), 33 missing test, 37 weak assertion; all 70 killable ones are killed** (the 6 extra by `tests/team/unit/test_mutation_review_killers.py`; confirmed by the re-run in section 6, where none of them survives).

Notable findings from the analysis (beyond the score):
* #47-49 shows a real latent risk: if `partial=True` were ever lost, form-encoded PATCHes would silently deactivate leads. The new test now guards it.
* #34 was called "equivalent with a behavioural difference" before the review; it is a real lost-update fault and is now killed by a deterministic interleaving test.
* No surviving mutant was in `access.py` or `workflow.py`: the MCC/MC/DC and state-transition suites already killed every mutant there.

## 4. Targeted business-rule mutants (before the review called "custom operators")

`tools/mutation/custom_mutants.py` defines 17 **targeted mutants**: each is ONE hand-written find/replace at ONE site (it does not generate mutants by itself, so it is not an operator in the strict sense; the parametric operators are in section 6.3), each a plausible wrong implementation of one rule, applied to a fresh copy of `backend/`, then the whole unit suite runs with `-x`:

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

## 5. Threshold used by the CI gate (before review fixes; superseded by section 6.6)

* **mutmut score >= 98 %** on the in-scope functions (`MUTATION_MIN` in `.github/workflows/pr-quality-gate.yml`). Evidence: the after-run reached 596/605 = 98.51 %, and every remaining survivor was argued equivalent, so 98.51 % is the practical ceiling of this code. 98 % (rounded down) means a pull request may add at most ~3 undetected mutants per ~600 before the gate blocks; a PR that removes or weakens a single assertion typically re-opens several (e.g. the message test alone covers 7). The before-run (87.93 %) would have been blocked.
* **custom operators: 100 % killed** (`--custom-min 100`) and 0 operator errors: each operator is a business-rule fault we decided must always be detected. An operator whose pattern no longer matches is an *error*, which also fails the gate, so a refactor of a rule forces the operator to be updated with it (the fix-PR scenario does exactly that for CM-15).

## 6. Review fixes (F4): re-run on the expanded scope, parametric operators, new thresholds

### 6.1 What changed in the setup

| Item | Before review | After review |
|---|---|---|
| Unit scope mutated by mutmut | 7 files (workflow, access, source_rules, updates, services, `LeadCreateSerializer`, `is_org_admin`) | + `HasOrgContext.has_permission`, and in `leads/views/lead_views.py`: `_atomic_when_converting`, `_conversion_refused`, `LeadListView.post`, `LeadDetailView.get_object / put / patch / delete` (patterns in `tools/mutation/run_mutmut.sh`) |
| Decorated view methods | n/a | mutmut 3.8.1 **never mutates a decorated function** (`mutmut/mutation/file_mutation.py`: "ignore decorated functions"); post/put/patch/delete carry `@extend_schema` and `@_atomic_when_converting`. `tools/mutation/lift_decorators.py` rewrites the throw-away workspace copy only: removes those decorator lines and re-applies the same decorators in the same order at module end (`A(B(f))` = `@A @B def f`), so behaviour is unchanged (mutmut's clean run of the whole suite passed on the lifted copy) and the bodies become mutable |
| Tests | 241 + 6 xfail | 433 + 7 xfail (`test_w1_w2_views.py`, `test_w2_mcc_request_path.py`, `test_mutation_review_killers.py`, `test_mutation_view_killers.py`) |
| Custom mutation | 17 single-site find/replace "operators" | **17 targeted mutants** (unchanged, renamed) **+ 5 parametric AST operators** (`tools/mutation/rule_operators.py`, runner `tools/mutation/run_operators.sh`) |
| Gate | mutmut >= 98 %, custom 100 % | mutmut >= `MUTATION_MIN`, targeted 100 %, operators >= `OPERATORS_MIN` (`tools/mutation/check_score.py --operators`), section 6.6 |

### 6.2 mutmut scores (Linux container, mutmut 3.8.1, 8 children)

| Run | Tests | Mutants run | Killed | Survived | Not checked (out of scope) | **Score** | Duration | Raw |
|---|---|---|---|---|---|---|---|---|
| after (section 2, old scope, before review) | 241 | 605 | 596 | 9 | 154 | 98.51 % | 557 s | `mutmut_after_*` |
| **review_before** (new scope, new F1/F2 tests + review killers) | 396 | 1 506 | 1 347 | 159 | 716 | **89.44 %** | 639 s | `mutmut_review_before_{results.txt,survivors.diff,cicd_stats.json}`, `.log` |
| **review_after** (+ `test_mutation_view_killers.py`) | 433 | 1 506 | 1 483 | 23 | 716 | **98.47 %** | 683 s | `mutmut_review_after_*` |

The 6 first-run mutants that were wrongly called equivalent (#2, 21, 23, 25, 27, 34) are killed in both review runs. Survivors of `review_before` by function: `LeadDetailView.put` 66, `LeadListView.post` 46, `LeadDetailView.patch` 37, `get_object` 5, `delete` 2, and the three old ones (`is_org_admin` 1, `conversion_refusal` 1, `update_lead` 1).

### 6.3 Parametric custom mutation operators (AST)

`tools/mutation/rule_operators.py` parses every in-scope function (same scope as the coverage gate) and applies five RULES; each rule matches every site of its pattern automatically and generates one or more mutants per site (spliced into the source by AST position; a non-compiling mutant is an error, never a kill). Generated now: 109 mutants from 5 operators.

| Operator | Rule (what it matches, mutants per site) | Generated | review_before killed / survived | **review_after killed / survived** |
|---|---|---|---|---|
| OP-BND BoundaryFlip | every `<`/`<=`/`>`/`>=` (flip strictness) and every int limit keyword (`min_value`, `max_value`, `max_digits`, `decimal_places`, `max_length`) -> k+1 and k-1 | 10 | 10 / 0 | **10 / 0** |
| OP-CASE CaseSensitivity | every `*__iexact` / `*__icontains` lookup -> case-sensitive, every `.lower()` / `.strip()` on a compared value dropped | 5 | 4 / 1 | **5 / 0** |
| OP-AUTH RoleCondition | every authorization predicate (calls of `is_org_admin` / `has_*_access` / `may_delete_lead`, role / superuser / creator / assignee comparisons, request profile / org / is_active checks) -> True and -> False; every `or`/`and` and Q `|`/`&` combining them -> the other connective | 39 | 39 / 0 | **39 / 0** |
| OP-STAT StatusTerminalRule | every comparison with a status literal: literal swapped (converted <-> closed) and `==` <-> `!=`; every `in`/`not in` a workflow status set negated and swapped for `CLOSING_STATUSES`; workflow.py set literals: drop each member, add each missing status | 35 | 34 / 1 | **35 / 0** |
| OP-GUARD RefusalGuardDrop (incl. EmailRuleDrop) | every `if` whose own body refuses (4xx `Response`, error dict, `serializer.errors`, `raise ValidationError`, `return False`, `return refused`) -> condition `False` | 20 | 19 / 1 | **19 / 1** |
| **Total** | | **109** | 106 / 3 = 97.25 % (429 s) | **108 / 1 = 99.08 %** (404 s) |

Raw: `area1_raw/mutation/operators_review_before.{json,txt}`, `operators_review_after.{json,txt}` (per mutant: file, line, function, original, replacement, status, first failing test). Survivors of the operator runs:

| Mutant | Change | Class | Action |
|---|---|---|---|
| OP-CASE (lead_views.py:456) | `"email" in str(e).lower()` -> `"email" in str(e)` | MT | the IntegrityError branch was only tested with lower-case driver messages. Killed by `test_integrity_error_naming_email_in_capitals_is_the_email_400` |
| OP-STAT (lead_views.py:915) | PUT `params.get("status") != "converted"` -> `!= "closed"` | MT | the conversion PUT never had a NEW assignee, so the extra "newly assigned" mail on conversion was invisible. Killed by `test_put_conversion_with_new_assignee_mails_once_after_commit` |
| OP-GUARD (permissions.py:48) | `if profile is None: return False` -> `if False:` | **E** | with `profile = None` the next lines evaluate `getattr(None, "role", None) == "ADMIN"` -> False, `user = getattr(None, "user", None)` -> None, `getattr(None, "is_superuser", False) is True` -> False: the function returns False either way, for every input. The guard is redundant code; no input can tell the two apart (exceptions included: `getattr` with a default never raises for a missing attribute). |

The 17 **targeted mutants** were re-run on the final suite: **17/17 killed** (`custom_review_after.{json,txt}`).

### 6.4 Analysis of the 159 survivors of the mutmut review_before run

Classes as in section 3 (E equivalent, MT missing test, WA weak assertion). Ids are mutmut ids of the `review_before` run (`mutmut_review_before_survivors.diff` has every diff). Killing tests are in `tests/team/unit/test_mutation_view_killers.py` unless stated.

| # | Mutants | Change | Class | Reasoning / killing test |
|---|---|---|---|---|
| 1 | post _29/_30/_31, put _49/_50/_51, patch _118/_119/_120 (9) | `"error": True` key renamed / value False in the custom_fields 400 | WA | tests checked only the `custom_fields` key. `test_custom_fields_error_body_is_exact[post|put|patch-convert]` |
| 2 | put _252/_253/_254, patch _266/_267/_268 (6) | same for the invalid-body 400 envelope | WA | `test_invalid_body_error_envelope_is_exact` |
| 3 | post _38/_44/_45/_48/_54/_55/_58/_64/_65/_68/_74/_75, put _61/_67/_68/_71/_77/_78/_81/_87/_88/_91/_97/_98, patch _130/_136/_137/_140/_146/_147/_150/_156/_157/_160/_166/_167 (36) | field-name argument of `payload_id_list` -> None / "XX..XX" / upper case | WA | the 400 for a malformed id list must name the field: `test_malformed_id_list_names_the_field_and_writes_nothing` (4 fields x 3 verbs, exact body, nothing written) |
| 4 | post _46/_47/_51/_52/_53/_138, put _69/_70/_74/_75/_76/_136 (12) | contacts id list not read from `contacts` / not passed to `replace_visible_contacts` | MT | no create / PUT test sent `contacts`. `test_only_sent_active_same_org_relations_are_linked` |
| 5 | post _133/_134/_135/_158/_159/_165/_166, put _119/_120/_121/_144/_145/_151/_152, patch _182/_201/_210/_211 (18) | tag / team / assignee filter loses `id__in`, `org=` or `is_active=True` | MT | tests had only valid, same-org, active ids. Same test sends an inactive tag, a foreign tag, an unsent tag, a foreign team, an unsent team, an inactive and a foreign profile |
| 6 | post _76/_77/_78/_79, put _99/_100/_101/_102 (8) | `validate_attachment(...)` before the first write checks nothing | MT | `create_attachment` checks again but after the lead is saved (partial write). `test_oversized_attachment_is_refused_before_anything_is_written` (limit patched to 4 bytes; asserts no lead written / changed) |
| 7 | put _35/_39/_44, patch _104/_108/_113 (6) | `existing=self.lead_obj.custom_fields or {}` -> None / dropped / `and {}` | MT | stored custom fields not sent would be erased. `test_stored_custom_fields_not_sent_are_kept[put|patch-convert]` |
| 8 | put _175/_176/_178/_179/_180 (5) | new-assignee mail loses lead id / org id | WA | only the recipients were asserted. `test_put_edit_mails_new_assignee_with_lead_and_org` |
| 9 | put _154/_155/_156/_158/_159 (5) | `params.get("status") != "converted"` broken: the "newly assigned" mail is also sent on conversion | MT | `test_put_conversion_with_new_assignee_mails_once_after_commit` (no mail before commit, exactly one after) |
| 10 | post _224/_225/_226/_242/_247, put _215/_216/_217/_223/_224/_225/_230/_231/_232/_233/_235, patch _243/_254/_256/_259/_261 (21) | keys / values of the "Lead Converted Successfully" body (`error`, `account_id`, ids replaced by `str(None)`, ternaries forced False) | WA | ids were only checked for not-None. `test_conversion_response_names_the_created_records` (exact body with the real Account / Contact / Opportunity ids) |
| 11 | post _241/_246, put _229/_234, patch _255/_260 (6) | `str(x.id) if (x) or True else None` (crash on a missing contact / deal) | MT | no conversion without contact or deal was tested. `test_conversion_without_contact_or_deal_answers_null_ids` (e-mail of a contact the converter may not open, Deals module off) |
| 12 | get_object _3/_9/_10/_11 (4) | the row lock is never taken (`getattr(None, ...)`, misspelled attribute) or always taken (default True) | MT | SQLite ignores `select_for_update`, so no outcome differed. `test_conversion_looks_the_lead_up_with_a_row_lock_and_edits_do_not` asserts the locking decision on the queryset passed to `get_object_or_404` (converting PATCH: locked; edit: not) |
| 13 | post _221/_223/_249/_251, put _212/_214/_237/_239, patch _24/_26/_238/_240, delete _8/_10 (14) | `status=status.HTTP_200_OK` -> `status=None` / argument dropped | **E** | `rest_framework.response.Response(data, status=None)` passes `status=None` to Django's `HttpResponseBase`, which keeps its class default `status_code = 200` when `status is None`. Same status line, headers and body for every request. |
| 14 | post _13, put _30, patch _99, update_lead _35 (4) | malformed custom_fields text -> `cf_payload = ""` instead of `None` | **E** | the only use is `cf_payload or {}` on the next statement; `""` and `None` are both falsy, so the validator receives `{}` in both cases. |
| 15 | post _92/_95 (2) | `serializer.save(created_by=request.profile.user)` -> `created_by=None` / dropped | **E** (in a request) | `common.base.BaseModel.save` (lines 104-115) overwrites `created_by` with the request user (`crum.get_current_user()`) on every INSERT made inside a request, whatever the caller passed; `LeadListView.post` only runs inside a request. Outside a request (shell, task) the view is not reachable. |
| 16 | get_object _5 (1) | `getattr(self, "_lock_for_conversion", False)` -> default `None` | **E** | the attribute is only ever set to `True` (`_atomic_when_converting`); when absent, `None` and `False` are both falsy, so the same branch is taken for every request. |
| 17 | is_org_admin _24 (1) | `getattr(user, "is_superuser", False) is True` -> default `None` | **E** | as section 3 #1: `None is True` and `False is True` are both False. |
| 18 | conversion_refusal _2 (1) | `.prefetch_related("assigned_to")` -> `prefetch_related(None)` | **E** (functional) | the query returns the same rows; at most ONE account can match because `unique_account_name_per_org` is `UniqueConstraint(Lower("name"), "org")` and the filter is `name__iexact` + `org`, so the prefetch cannot prevent an N+1 and the refusal is identical for every input. Only the number of SQL queries can differ (the original is never cheaper), which is not a requirement of the test basis; asserting it would test the ORM, not the rule. |

Totals: **159 survivors = 23 equivalent (rows 13-18), 59 missing test, 77 weak assertion; all 136 killable ones are killed** (review_after: exactly the 23 equivalent mutants survive, ids identical to rows 13-18; checked against `mutmut_review_after_results.txt`). Of the >= 15 analysed survivors the brief asks for, all 159 are classified.

Notable findings beyond the score:
* rows 6 and 9 are real latent risks: a refactor that dropped the early attachment check would leave half-written leads on a 400, and a broken status test in PUT would send a second e-mail on every conversion.
* row 12: the conversion lock (the fix for duplicate deals under concurrent conversions) had no test at all, because SQLite silently ignores it; the new test pins the decision, a PostgreSQL race test remains an integration-level item.
* the MCC/MC/DC request-path tests (`test_w2_mcc_request_path.py`) killed every mutant of `delete` except the two `status=None` equivalents and every `OP-AUTH` mutant of the access decisions.

### 6.5 Mutation score summary

| | Before review fixes | After review fixes |
|---|---|---|
| mutmut (in-scope) | 596/605 = 98.51 % (old scope) | review_before 1347/1506 = 89.44 % -> **review_after 1483/1506 = 98.47 %** (new scope) |
| mutmut excluding argued-equivalent | 596/596 (9 argued, 6 of them wrongly) | **1483/1483** (23 equivalent, each argued in 6.4 rows 13-18) |
| targeted mutants | 17/17 | **17/17** |
| parametric operators | (did not exist) | review_before 106/109 = 97.25 % -> **review_after 108/109 = 99.08 %** (1 equivalent) |

### 6.6 Gate thresholds re-justified from the new evidence

* **`MUTATION_MIN = 98`** (was 98). Measured 98.47 % on the new scope; every remaining survivor is argued equivalent in 6.4 (rows 13-18). The threshold is the measured value **rounded down**, not a claimed ceiling: two of the equivalence arguments (row 15, `BaseModel.save` overriding `created_by`, and row 18, the redundant prefetch) depend on the surrounding framework code and would become killable if that code changed. 98 % of 1 506 = 1 476 detections, so a PR may leave at most 7 more mutants undetected before the gate blocks; removing one exact-body assertion re-opens 3-12 mutants (rows 1-3, 10), so weakening a test is blocked. The review_before state (89.44 %) would have been blocked.
* **`OPERATORS_MIN = 99`**. Measured 108/109 = 99.08 % with the single survivor proven equivalent (6.3). 99 % tolerates **zero** new surviving operator mutants at today's 109 (one more survivor = 98.17 %): every operator mutant encodes a business-rule fault (boundary, case, role, terminal status, refusal guard) that the brief requires to be detected. The operators are parametric, so new rule code automatically adds new mutants to this gate.
* **targeted mutants = 100 %** (unchanged) and 0 errors: a targeted mutant whose site no longer exists is an error and fails the gate.

Commands: `bash tools/mutation/run_mutmut.sh review_after`, `MUTATION_IMAGE=area1-mutmut bash tools/mutation/run_operators.sh review_after`, `MUTATION_IMAGE=area1-mutmut bash tools/mutation/run_custom.sh review_after`, then `python tools/mutation/check_score.py --mutmut .../mutmut_review_after_results.txt --custom .../custom_review_after.json --operators .../operators_review_after.json --min 98 --custom-min 100 --operators-min 99` (output `area1_raw/mutation/gate_review_after.txt`).
