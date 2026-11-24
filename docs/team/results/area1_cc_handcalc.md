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

