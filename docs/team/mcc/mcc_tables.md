# Critical module: MCC and MC/DC for `leads.access`

Module: `backend/leads/access.py` (baseline `f63fe8cf`), with `common.permissions.is_org_admin` (`backend/common/permissions.py:11-53`) inlined because it supplies two of the atomic conditions.
Tests: `tests/team/unit/test_br02_access_mcc.py`. Each MCC row is one parametrised test case whose pytest id is the row id (`M01`..`M16`, `D1`..`D8`, `I1`..`I5`).

## 1. Decisions and atomic conditions

```python
# permissions.py:48-53
def is_org_admin(profile):
    if profile is None:                                   # P
        return False
    if getattr(profile, "role", None) == "ADMIN":         # A
        return True
    user = getattr(profile, "user", None)
    return getattr(user, "is_superuser", False) is True   # B

# access.py:16-33
def has_lead_access(profile, lead):
    if is_org_admin(profile):                             # (A or B)
        return True
    if profile.user_id == lead.created_by_id:             # C
        return True
    return profile.id in {a.id for a in lead.assigned_to.all()}   # D

# access.py:36-40
def may_delete_lead(profile, lead):
    return is_org_admin(profile) or profile.user_id == lead.created_by_id   # (A or B) or C
```

| Id | Atomic condition | Where |
|---|---|---|
| P | `profile is None` | permissions.py:48 |
| A | `profile.role == "ADMIN"` | permissions.py:50 |
| B | `profile.user.is_superuser is True` (literally `True`) | permissions.py:53 |
| C | `profile.user_id == lead.created_by_id` (actor created the lead) | access.py:31 / 40 |
| D | `profile.id` is among the lead's assignees | access.py:33 |

Decision 1 (read / update / convert, BR-02a, FR-03, FR-12): `has_lead_access = A ∨ B ∨ C ∨ D`
Decision 2 (delete, FR-13): `may_delete_lead = A ∨ B ∨ C`

P is not a condition of decisions 1 and 2 in practice: `has_lead_access(None, lead)` would raise `AttributeError` at `profile.user_id` (line 31) after `is_org_admin(None)` returned False. Every caller passes `request.profile`, which `HasOrgContext` guarantees is set (views are `permission_classes = (IsAuthenticated, HasOrgContext)`), so P = True is infeasible for these decisions and is analysed only for `is_org_admin` (table 4).

All 16 input combinations of A, B, C, D are **constructible** with real rows (an ADMIN-role superuser who created the lead and is also assigned to it is legal data), so MCC is complete on the inputs. Python's `or` / early `return` short-circuit, so the conditions actually *evaluated* differ per row; the last column shows them (`-` = not evaluated). Rows with the same evaluated vector exercise the same path; we still run every row because MCC is defined on the input combinations, and running them proves the outcome does not depend on the masked conditions.

## 2. MCC table, decision 1: `has_lead_access` (16 rows)

| Row | A | B | C | D | Outcome | Evaluated (A,B,C,D) | Path |
|---|---|---|---|---|---|---|---|
| M01 | F | F | F | F | **False** | F,F,F,F | line 33 False |
| M02 | F | F | F | T | True | F,F,F,T | line 33 True |
| M03 | F | F | T | F | True | F,F,T,- | line 32 |
| M04 | F | F | T | T | True | F,F,T,- | line 32 (= M03) |
| M05 | F | T | F | F | True | F,T,-,- | line 30 |
| M06 | F | T | F | T | True | F,T,-,- | (= M05) |
| M07 | F | T | T | F | True | F,T,-,- | (= M05) |
| M08 | F | T | T | T | True | F,T,-,- | (= M05) |
| M09 | T | F | F | F | True | T,-,-,- | line 30 via A |
| M10 | T | F | F | T | True | T,-,-,- | (= M09) |
| M11 | T | F | T | F | True | T,-,-,- | (= M09) |
| M12 | T | F | T | T | True | T,-,-,- | (= M09) |
| M13 | T | T | F | F | True | T,-,-,- | (= M09) |
| M14 | T | T | F | T | True | T,-,-,- | (= M09) |
| M15 | T | T | T | F | True | T,-,-,- | (= M09) |
| M16 | T | T | T | T | True | T,-,-,- | (= M09) |

16 input rows → 5 distinct evaluated vectors: `T---`, `FT--`, `FFT-`, `FFFT`, `FFFF`. That is the "short-circuit MCC" (5 feasible evaluation combinations; the other 11 combinations of *evaluated* values, e.g. A=T with B evaluated, are infeasible because B is never evaluated after A = True).

Each row additionally asserts `visible_leads_qs(actor).filter(pk=lead.pk).exists()` gives the same answer, so the queryset form of the rule (`access.py:43-59`) is checked against the same 16 rows.

**Short-circuit evidence** (`test_short_circuit_query_count`): A, B and C read already loaded attributes; D runs one SQL query (`lead.assigned_to.all()`). With `django_assert_num_queries`: A=T → 0 queries, A=F,B=T → 0, A=F,B=F,C=T → 0, all False → 1 query. So D is evaluated only on the last path, as the table states.

## 3. MCC table, decision 2: `may_delete_lead` (8 rows)

Every row is run with the actor **also assigned** to the lead (D = T), which shows D is not an input of the delete rule (FR-13: an assignee may edit but not delete).

| Row | A | B | C | Outcome | Evaluated |
|---|---|---|---|---|---|
| D1 | F | F | F | **False** | F,F,F |
| D2 | F | F | T | True | F,F,T |
| D3 | F | T | F | True | F,T,- |
| D4 | F | T | T | True | F,T,- |
| D5 | T | F | F | True | T,-,- |
| D6 | T | F | T | True | T,-,- |
| D7 | T | T | F | True | T,-,- |
| D8 | T | T | T | True | T,-,- |

8 input rows → 4 distinct evaluated vectors.

## 4. MCC table, `is_org_admin` (sub-decision, P, A, B)

| Row | P (None) | A | B | Outcome | Evaluated | Test id |
|---|---|---|---|---|---|---|
| I1 | T | - | - | False | T,-,- | `test_is_org_admin_none_profile_is_not_admin` |
| I2 | F | F | F | False | F,F,F | `I2-user` |
| I3 | F | F | T | True | F,F,T | `I3-superuser` |
| I4 | F | T | F | True | F,T,- | `I4-admin` |
| I5 | F | T | T | True | F,T,- | `I5-admin-superuser` |

P = T makes A and B meaningless (there is no profile), so the 4 combinations (P=T, A, B ∈ {T,F}²) collapse into I1: 3 of the 8 nominal combinations are infeasible. Equivalence classes for B (`is True` vs truthy): `test_is_org_admin_equivalence_classes` (is_superuser = 1, "True", missing attribute, `user=None` → not admin; only literal `True` → admin; role `"admin"` lower-case → not admin).

## 5. MC/DC derived from the MCC table

For an OR decision a condition X independently affects the outcome when all other conditions are False: flipping X flips the outcome. The independence pair is therefore (all-False row, only-X-True row). Taken from table 2:

| Condition | Pair (rows) | Values A,B,C,D | Outcome | Only X differs |
|---|---|---|---|---|
| A | M01 / M09 | FFFF / TFFF | False / True | yes |
| B | M01 / M05 | FFFF / FTFF | False / True | yes |
| C | M01 / M03 | FFFF / FFTF | False / True | yes |
| D | M01 / M02 | FFFF / FFFT | False / True | yes |

Minimal MC/DC test set for decision 1: **{M01, M02, M03, M05, M09}** = N + 1 = 5 tests for N = 4 conditions. These are exactly the 5 short-circuit-feasible evaluation vectors of section 2, so unique-cause MC/DC and short-circuit (masking) MC/DC coincide here. No other pairs exist for an OR: with any second condition True the outcome is True regardless of X (X is masked).

Decision 2 (`may_delete_lead`): pairs A: D1/D5, B: D1/D3, C: D1/D2 → minimal set **{D1, D2, D3, D5}** (N + 1 = 4).

`is_org_admin` (decision `¬P ∧ (A ∨ B)`): P: I1/I4 (P=T → False, P=F with A=T → True; A is not evaluated when P=T, so this is a masking-MC/DC pair, the only kind possible for a guard clause), A: I2/I4, B: I2/I3 → minimal set **{I1, I2, I3, I4}**.

`test_has_lead_access_mcdc_pair` re-runs each pair of decision 1 and asserts the outcomes are `[False, True]` and that exactly one condition differs.

## 6. Results (real run)

All 16 + 8 + 5 MCC rows, 4 MC/DC pair tests, 4 short-circuit tests and 7 EP tests pass. Raw output: `docs/team/results/area1_pytest_full.txt` (section `test_br02_access_mcc.py`). Mutation evidence for this module (custom operator "swap admin/creator", "drop assignee half", "`is True` -> truthy"): `docs/team/results/area1_mutation_analysis.md`.
