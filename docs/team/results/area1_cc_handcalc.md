# Cyclomatic complexity by hand: `LeadCreateSerializer.validate_status`

Function: `backend/leads/serializer.py:210-250` (baseline `f63fe8cf`), rule BR-03 (a converted lead can be neither re-converted nor un-converted).

```python
210 def validate_status(self, value):
        """...docstring (211-232)..."""
233     if self.instance is None:                    # P1
234         return value
236     current = self.instance.status
237     if current not in IRREVERSIBLE_STATUSES:     # P2
238         return value
240     if value == current:                         # P3
241         raise serializers.ValidationError("This lead is already ...")
245     raise serializers.ValidationError("A converted lead cannot be changed back ...")
```

## 1. Control-flow graph

Nodes (one per basic block / decision):

| Node | Lines | Content |
|---|---|---|
| N1 | 233 | entry, decision P1 `self.instance is None` |
| N2 | 234 | `return value` (create: no prior state) |
| N3 | 236-237 | `current = self.instance.status`; decision P2 `current not in IRREVERSIBLE_STATUSES` |
| N4 | 238 | `return value` (working status: any transition allowed) |
| N5 | 240 | decision P3 `value == current` |
| N6 | 241-244 | `raise ValidationError` "already converted" (re-conversion) |
| N7 | 245-250 | `raise ValidationError` "cannot be changed back" (un-conversion) |
| N8 | - | exit (single virtual exit; returns and raises all leave the function) |

```mermaid
flowchart TD
    N1{"N1: self.instance is None? (233)"} -- True --> N2["N2: return value (234)"]
    N1 -- False --> N3{"N3: current = instance.status;<br/>current not in IRREVERSIBLE? (236-237)"}
    N3 -- True --> N4["N4: return value (238)"]
    N3 -- False --> N5{"N5: value == current? (240)"}
    N5 -- True --> N6["N6: raise 'already converted' (241)"]
    N5 -- False --> N7["N7: raise 'cannot be changed back' (245)"]
    N2 --> N8(("N8: exit"))
    N4 --> N8
    N6 --> N8
    N7 --> N8
```

ASCII version:

```
            [N1 P1]
          T /     \ F
        [N2]     [N3 P2]
          |     T /     \ F
          |   [N4]     [N5 P3]
          |     |     T /     \ F
          |     |   [N6]     [N7]
           \    |    /       /
            `--[N8 exit]----'
```

Edges: E1 N1→N2, E2 N1→N3, E3 N3→N4, E4 N3→N5, E5 N5→N6, E6 N5→N7, E7 N2→N8, E8 N4→N8, E9 N6→N8, E10 N7→N8.

## 2. V(G) three ways

| Method | Calculation | V(G) |
|---|---|---|
| Edges and nodes | E − N + 2P = 10 − 8 + 2·1 | **4** |
| Predicates | π + 1 = 3 (P1, P2, P3, all simple: no `and`/`or`) + 1 | **4** |
| Regions (planar CFG) | 3 bounded regions + 1 outer region | **4** |

## 3. Basis paths (4 = V(G)) and the tests that execute them

| Path | Nodes | Meaning | Test (tests/team/unit/test_br03_status_state_machine.py) |
|---|---|---|---|
| B1 | N1-N2-N8 | create: any status accepted | `test_dt_r1_create_accepts_every_status[*]` |
| B2 | N1-N3-N4-N8 | update of a working lead | `test_allowed_transition[*]`, `test_dt_r2_direct_call_working_status_returns_value` |
| B3 | N1-N3-N5-N6-N8 | converted → converted refused | `test_disallowed_transition_out_of_converted[X-converted->converted]` |
| B4 | N1-N3-N5-N7-N8 | converted → other refused | `test_disallowed_transition_out_of_converted[X-converted->assigned / in process / recycled / closed]` |

## 4. Comparison with SonarQube

Measured with a real SonarQube Community Build **26.11.0.134175** scan (2026-11-25, project `area1-cc-probe`). SonarQube's API has no per-function measure, so the probe project uses a quality profile with `python:FunctionComplexity` (S1541, cyclomatic) at threshold 1 and `python:S3776` (cognitive) at threshold 0: every function is then reported with its value in the issue message. Raw: `docs/team/results/area1_raw/sonar/cc_probe_issues.json`; full table: `docs/team/results/area1_sonar_function_complexity.md`.

| Function | Hand V(G) | SonarQube cyclomatic (S1541) | SonarQube cognitive (S3776) |
|---|---|---|---|
| `LeadCreateSerializer.validate_status` (serializer.py:210) | **4** | **4** ("Function has a complexity of 4 ...") | **3** |

**Cyclomatic: equal (4 = 4).** SonarQube's Python cyclomatic complexity is 1 for the function plus 1 for each `if`/`elif`, loop, `and`/`or` and comprehension `if`: 1 + 3 `if` = 4, the same as π + 1 on our CFG. `raise` and `return` add nothing (they are exits, not decisions), which is why the two `raise` blocks do not change the number.

**Cognitive: 3 (not 4).** Cognitive complexity (G. Ann Campbell, SonarSource) measures how hard the code is to *read*, not how many paths it has: +1 per break in linear flow (`if`, loops, `catch`, sequences of mixed boolean operators), plus a nesting increment for structures inside other structures, and **no +1 for the function itself**. `validate_status` has three flat guard clauses (no nesting, no boolean operators) → 1 + 1 + 1 = 3. Its cyclomatic number counts one more because it starts from 1 for the single entry path.

Where the two metrics diverge in the scope (same scan): `update_lead` cyclomatic 15 vs cognitive 22 and `convert_lead_to_account` 23 vs 29: nested `if`s inside `if "tags" in data:` / `if lead_obj.email:` and the `try/except` inside the custom-fields branch get nesting penalties, so cognitive > cyclomatic. `check_source` is 10 / 10 (one nested `if` level, several `or`/`and` sequences). S3776 is active with threshold 15 in the "Sonar way extended" / "comprehensive" profiles, so `update_lead` (22) and `convert_lead_to_account` (29) would be flagged there as hard to understand. Our main scans use the SonarQube 26 default Python profile "Sonar way core" (232 rules), in which neither S3776 nor S1541 is active (checked via `api/rules/search?activation=true`), which is also why that scan reports only 18 code smells in 69 904 lines. Test implication: these two functions needed the largest decision tables and produced 55 of the 73 surviving mutants of the first mutation run (26 + 29).

Basis-path count (4) equals the number of `validate_status` paths our state-transition tests execute (section 3), so the 25 transition tests over-cover the 4 basis paths: 20 take B2, 1 takes B3, 4 take B4, and the 5 create tests take B1.

## 5. Second hand calculation (review fix F3): `LeadDetailView.patch`

Function: `backend/leads/views/lead_views.py:994-1152` (baseline `f63fe8cf`), the W2 request handler for an edit **and** for a conversion (BR-02b, BR-03, FR-08..FR-11). It is the largest function on the workflow path that the unit scope now measures (F1) and the one the MCC decision P (`docs/team/mcc/mcc_tables.md` s.1) lives in.

### 5.1 Decisions (predicates) in source order

| # | Line | Predicate | Kind |
|---|---|---|---|
| P1 | 1004 | `not converts(params)` | if |
| P2 | 1006 | `errors is not None` | if |
| P3 | 1025 | `self.lead_obj.status in IRREVERSIBLE_STATUSES` (K) | if |
| P4 | 1046 | `serializer.is_valid()` | if |
| P5 | 1052 | `email` truthy, inside `(email or "")` | short-circuit `or` |
| P6 | 1052 | `not (...).strip()` (not E) | if |
| P7 | 1066 | `"custom_fields" in params` | if |
| P8 | 1068 | `isinstance(cf_payload, str)` | if |
| P9 | 1069-1072 | `json.loads` raises (`except (TypeError, ValueError)`) | exception edge |
| P10 | 1075 | `cf_payload` truthy, in `cf_payload or {}` | short-circuit `or` |
| P11 | 1077 | `self.lead_obj.custom_fields` truthy, in `... or {}` | short-circuit `or` |
| P12 | 1079 | `cf_errors` | if |
| P13 | 1091 | `refused` (M and not X) | if |
| P14 | 1095 | `"tags" in params` | if |
| P15 | 1097 | `tag_ids` | if |
| P16 | 1103 | `"contacts" in params` | if |
| P17 | 1108 | `"teams" in params` | if |
| P18 | 1110 | `team_ids` | if |
| P19 | 1118 | `"assigned_to" in params` | if |
| P20 | 1129 | `recipients` | if |
| P21 | 1144 | `contact` truthy, in `str(contact.id) if contact else None` | conditional expression |
| P22 | 1145 | `opportunity` truthy, in `... if opportunity else None` | conditional expression |

22 predicates, all binary: 16 `if` statements, 3 short-circuit `or`, 2 conditional expressions, 1 `try/except` exception edge. (Calls that may raise a DRF `ValidationError`, e.g. `payload_id_list`, leave the function through the framework's exception handler; like every CFG used for cyclomatic complexity, implicit exception exits of calls are not modelled as decisions.)

### 5.2 Control-flow graph

| Node | Lines | Content | Out-edges |
|---|---|---|---|
| N1 | 1000-1004 | `params = request.data`; `get_object(pk)`; **P1** | T N2, F N5 |
| N2 | 1005-1006 | `errors = update_lead(...)`; **P2** | T N3, F N4 |
| N3 | 1007-1010 | return 400 (edit refused) | N45 |
| N4 | 1011-1014 | return 200 "Lead updated Successfully" | N45 |
| N5 | 1025 | **P3** | T N6, F N7 |
| N6 | 1026-1038 | return 400 "already converted" | N45 |
| N7 | 1040-1046 | `serializer = LeadCreateSerializer(...)`; **P4** | T N9, F N8 |
| N8 | 1149-1152 | return 400 `serializer.errors` | N45 |
| N9 | 1051-1052 | `email = validated_data.get(...)`; **P5** | T N11, F N10 |
| N10 | 1052 | operand `""` | N11 |
| N11 | 1052 | **P6** | T N12, F N13 |
| N12 | 1053-1064 | return 400 "needs an email address" | N45 |
| N13 | 1065-1066 | `save_kwargs = {}`; **P7** | T N14, F N24 |
| N14 | 1067-1068 | `cf_payload = params.get(...)`; **P8** | T N15, F N17 |
| N15 | 1069-1070 | `try: cf_payload = json.loads(...)`; **P9** | ok N17, raises N16 |
| N16 | 1071-1072 | `except: cf_payload = None` | N17 |
| N17 | 1075 | **P10** | T N19, F N18 |
| N18 | 1075 | operand `{}` | N19 |
| N19 | 1077 | **P11** | T N21, F N20 |
| N20 | 1077 | operand `{}` | N21 |
| N21 | 1073-1079 | `validate_custom_fields_payload(...)`; **P12** | T N22, F N23 |
| N22 | 1080-1083 | return 400 custom_fields | N45 |
| N23 | 1084 | `save_kwargs["custom_fields"] = cleaned_cf` | N24 |
| N24 | 1086-1091 | four `payload_id_list`; `refused = _conversion_refused(...)`; **P13** | T N25, F N26 |
| N25 | 1092 | return `refused` (400) | N45 |
| N26 | 1093-1095 | `lead_obj = serializer.save(...)`; **P14** | T N27, F N29 |
| N27 | 1096-1097 | `tags.clear()`; **P15** | T N28, F N29 |
| N28 | 1098-1101 | filter tags, `tags.add` | N29 |
| N29 | 1103 | **P16** | T N30, F N31 |
| N30 | 1104-1106 | `replace_visible_contacts(...)` | N31 |
| N31 | 1108 | **P17** | T N32, F N34 |
| N32 | 1109-1110 | `teams.clear()`; **P18** | T N33, F N34 |
| N33 | 1111-1114 | filter teams, `teams.add` | N34 |
| N34 | 1118 | **P19** | T N35, F N36 |
| N35 | 1119-1123 | `assigned_to.set(...)` | N36 |
| N36 | 1125-1129 | `convert_lead_to_account(...)`; `recipients = ...`; **P20** | T N37, F N38 |
| N37 | 1131-1138 | `transaction.on_commit(...)` | N38 |
| N38 | 1144 | **P21** | T N39, F N40 |
| N39 | 1144 | `str(contact.id)` | N41 |
| N40 | 1144 | `None` | N41 |
| N41 | 1145 | **P22** | T N42, F N43 |
| N42 | 1145 | `str(opportunity.id)` | N44 |
| N43 | 1145 | `None` | N44 |
| N44 | 1139-1148 | return 200 "Lead Converted Successfully" | N45 |
| N45 | - | single virtual exit | - |

Counts: **N = 45** nodes. Edges: the 22 predicate nodes have 2 out-edges each (44), the other 22 non-exit nodes have exactly one (22: N3, N4, N6, N8, N10, N12, N16, N18, N20, N22, N23, N25, N28, N30, N33, N35, N37, N39, N40, N42, N43, N44), the exit none: **E = 66**. One connected component, **P = 1**.

```mermaid
flowchart TD
  N1{P1 not converts} -- T --> N2{P2 errors?}
  N2 -- T --> N3[400 edit] --> X((exit))
  N2 -- F --> N4[200 updated] --> X
  N1 -- F --> N5{P3 K: converted?}
  N5 -- T --> N6[400 already] --> X
  N5 -- F --> N7{P4 valid?}
  N7 -- F --> N8[400 errors] --> X
  N7 -- T --> N9{P5 email?} -- T --> N11{P6 blank?}
  N9 -- F --> N10["''"] --> N11
  N11 -- T --> N12[400 email] --> X
  N11 -- F --> N13{P7 custom_fields?}
  N13 -- T --> N14{P8 str?} -- T --> N15{P9 json raises?}
  N15 -- raises --> N16[cf=None] --> N17
  N15 -- ok --> N17{P10 cf?}
  N14 -- F --> N17
  N17 -- F --> N18["{}"] --> N19
  N17 -- T --> N19{P11 stored cf?}
  N19 -- F --> N20["{}"] --> N21
  N19 -- T --> N21{P12 cf_errors?}
  N21 -- T --> N22[400 cf] --> X
  N21 -- F --> N23[save_kwargs] --> N24
  N13 -- F --> N24{P13 refused?}
  N24 -- T --> N25[400 refused] --> X
  N24 -- F --> N26{P14 tags?}
  N26 -- T --> N27{P15 tag_ids?} -- T --> N28[add tags] --> N29
  N27 -- F --> N29
  N26 -- F --> N29{P16 contacts?}
  N29 -- T --> N30[replace contacts] --> N31
  N29 -- F --> N31{P17 teams?}
  N31 -- T --> N32{P18 team_ids?} -- T --> N33[add teams] --> N34
  N32 -- F --> N34
  N31 -- F --> N34{P19 assigned_to?}
  N34 -- T --> N35[set assignees] --> N36
  N34 -- F --> N36{P20 recipients?}
  N36 -- T --> N37[on_commit mail] --> N38
  N36 -- F --> N38{P21 contact?}
  N38 -- T --> N39[str id] --> N41
  N38 -- F --> N40[None] --> N41
  N41{P22 opportunity?} -- T --> N42[str id] --> N44
  N41 -- F --> N43[None] --> N44[200 converted] --> X
```

### 5.3 V(G) three ways

| Method | Calculation | V(G) |
|---|---|---|
| Edges and nodes | E − N + 2P = 66 − 45 + 2·1 | **23** |
| Predicates | π + 1 = 22 + 1 | **23** |
| Regions (planar CFG) | 22 bounded regions (one per predicate's join) + 1 outer | **23** |

### 5.4 Basis paths and the tests that execute them

Baseline path B0 = the successful conversion with every optional part present: N1 F, N5 F, N7 T, N9 T, N11 F, N13 T (dict), N14 F, N17 T, N19 F, N21 F, N24 F, N26 T, N27 T, N29 T, N31 T, N32 T, N34 T, N36 T, N38 T, N41 T (`test_w1_w2_views.py::test_patch_conversion_replaces_relations_and_mails_assignees` with custom fields: `test_patch_conversion_saves_custom_fields[dict]`). The other 22 basis paths each flip one predicate of B0 (McCabe's baseline method):

| Flip | Path | Test |
|---|---|---|
| P1 T / P2 T | edit refused | `test_patch_invalid_edit_is_400_and_lead_unchanged` |
| P1 T / P2 F | edit saved | `test_patch_status_edit_is_saved` |
| P3 T | already converted | `test_patch_reconvert_guard_refuses_converted_lead[*]`, MCC P09-P16 |
| P4 F | invalid body | `test_patch_conversion_with_invalid_body_is_400` |
| P5 F | stored e-mail None | `test_patch_conversion_without_email_is_refused[stored-None]` |
| P6 T | blank e-mail | same test `[stored-blank, blanked-in-body]`, MCC P01-P04 |
| P7 F | no custom_fields | `test_patch_conversion_with_empty_tag_and_team_lists_clears_them` |
| P8 T, P9 ok | JSON text | `test_patch_conversion_saves_custom_fields[json-text]` |
| P9 raises | malformed text | `...[malformed-text]` |
| P10 F | `cf_payload` falsy | `...[malformed-text]` (None -> `{}`) |
| P11 T | stored custom fields | `test_stored_custom_fields_not_sent_are_kept[patch-convert]` |
| P12 T | custom_fields error | `test_patch_conversion_custom_fields_error_is_400` |
| P13 T | account refusal | `test_patch_conversion_refused_into_inaccessible_account`, MCC P07 |
| P14 F | no tags key | MCC rows P05/P06/P08 (body `{"status": "converted"}`) |
| P15 F | empty tag list | `test_patch_conversion_with_empty_tag_and_team_lists_clears_them` |
| P16 F, P17 F, P19 F | no contacts / teams / assigned_to | MCC P05 |
| P18 F | empty team list | `test_patch_conversion_with_empty_tag_and_team_lists_clears_them` |
| P20 F | no assignees | same test (`mail_spy.calls == []`) |
| P21 F, P22 F | no contact, no deal | `test_conversion_without_contact_or_deal_answers_null_ids[patch-convert]` |

All 23 basis paths are executed; the unit suite reports 100 % statement and branch coverage of the method (`area1_coverage_scope_term.txt`).

### 5.5 Comparison with SonarQube

Measured with a real re-scan on 2026-11-25 (review fixes): SonarQube Community Build **26.11.0.134175** (image pinned by digest), project `area1-cc-probe` with `lead_views.py` added to the probe inclusions. Raw: `area1_raw/sonar/cc_probe_issues.json` (issue messages for line 994: "Function has a complexity of 22 which is greater than 1 authorized." and "... Cognitive Complexity from 44 to the 0 allowed."), table `area1_sonar_function_complexity.md`, console `area1_raw/sonar/run_sonar_console_review.txt`.

| Function | Hand V(G) | SonarQube cyclomatic (S1541) | SonarQube cognitive (S3776) |
|---|---|---|---|
| `LeadCreateSerializer.validate_status` (serializer.py:210) | 4 | 4 (re-scan: unchanged) | 3 |
| `LeadDetailView.patch` (lead_views.py:994) | **23** (22 predicates) | **22** | **44** |

**Cyclomatic: 23 by hand vs 22 by SonarQube; the difference is exactly one predicate, P9, the `try/except` exception edge.** SonarPython's cyclomatic complexity counts 1 for the function plus 1 per `if`/`elif`, loop, `and`/`or` operator and conditional expression; it does **not** count `except` clauses. Without P9 our predicate count is 16 `if` + 3 `or` + 2 conditional expressions = 21, and 21 + 1 = 22 = SonarQube. Our CFG keeps P9 because `json.loads` raising is a real alternative control path that a basis set must execute (and does: `test_patch_conversion_saves_custom_fields[malformed-text]`); counting it is the classical McCabe treatment of a handler as a decision. Both numbers are correct for their definition; the test-design consequence is that 23 basis paths are needed, one more than SonarQube's number suggests.

**Cognitive 44 vs cyclomatic 22:** `patch` nests: the custom-fields `try/except` sits inside `if isinstance(...)` inside `if "custom_fields" in params` inside `if serializer.is_valid()`, and `tag_ids` / `team_ids` tests sit inside their key tests, so nesting increments dominate (cognitive counts +1 per structure plus +1 per level of nesting, and `except` counts). With the default S3776 threshold of 15 (active in the "Sonar way extended" profiles) this method would be flagged; it is also the function with the most mutmut survivors of the review_before run after `put` (37) - the same correlation as `update_lead` / `convert_lead_to_account` in the first analysis.
