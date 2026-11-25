# Critical module: MCC and MC/DC on the W2 request path

**Re-anchored on 2026-11-25 (teacher review, finding F2).** The first version of this document used `leads.access.has_lead_access` as the critical decision. Re-reading the code shows that function is **not on the W1/W2 request path**: its only caller is `LeadKanbanCardSerializer.get_can_move` (`backend/leads/serializer.py:565-575`, the kanban board's drag flag). The views decide with `visible_leads_qs` (inside `LeadDetailView.get_object`) and, for conversion, with the guards in `LeadDetailView.patch` plus `services.conversion_refusal`. The two decisions below are those real decisions, derived from the code as it runs; `has_lead_access`, `may_delete_lead` and `is_org_admin` are kept as **secondary** decisions (section 3) with a note of where they are used.

Tests: `tests/team/unit/test_w2_mcc_request_path.py` (primary decisions, every MCC row is one parametrised test case with the row id as pytest id, executed as a real HTTP request: DRF `APIClient` with a real JWT through the middleware, `HasOrgContext`, the view, serializer and services, in-memory SQLite) and `tests/team/unit/test_br02_access_mcc.py` (secondary decisions, direct calls).

## 1. Decision P: conversion precondition (`LeadDetailView.patch`)

```python
# lead_views.py (baseline f63fe8cf), conversion branch of PATCH (converts(params) is True)
1025  if self.lead_obj.status in IRREVERSIBLE_STATUSES:                 # K
1026      return 400 {"status": ["This lead is already converted. ..."]}
1040  serializer = LeadCreateSerializer(data=params, instance=lead, partial=True, ...)
1046  if serializer.is_valid():                                          # (body valid: held True here)
1051      email = serializer.validated_data.get("email", self.lead_obj.email)
1052      if not (email or "").strip():                                  # not E
1053          return 400 {"email": ["This lead needs an email address ..."]}
          ...
1090      refused = _conversion_refused(request, serializer)           # -> services.conversion_refusal
1091      if refused: return refused                                   # 400 {"status": [...no access...]}
          ... save, convert_lead_to_account, 200 "Lead Converted Successfully"

# services.py:32-49
def conversion_refusal(request, lead):
    matches = Account.objects.filter(name__iexact=conversion_account_name(lead), org=...)   # M
    for account in matches:
        if not has_account_access(request.profile, account):                                  # not X
            return CONVERSION_REFUSED.format(name=account.name)
    return None
```

| Id | Atomic condition | Where |
|---|---|---|
| K | stored status is in `IRREVERSIBLE_STATUSES` (= already converted) | `lead_views.py:1025` |
| E | the e-mail the save leaves is non-blank (`validated_data` e-mail if sent, else the stored one; `.strip()`) | `lead_views.py:1051-1052` |
| M | an Account of the caller's org has the lead's conversion name, case-insensitively | `services.py:43-45` |
| X | the caller may open that Account (`accounts.access.has_account_access`: admin OR account creator OR account assignee) | `services.py:46-47` |

**accept = ¬K ∧ E ∧ (¬M ∨ X)**; every refusal is a 400 and leaves the lead, the accounts and the deals untouched. (The PATCH body is valid in every row; an invalid body is a separate 400 path covered in `test_w1_w2_views.py`. The entry decision `converts(params)` = `status == "converted"` ∨ `bool(is_converted)` is a 2-condition decision with its own decision table C1-C8 in `test_fr08_fr09_updates.py`.)

**Constructing the rows.** The caller is a USER who created the lead (so decision V is true). One Account always exists, created by an ADMIN; M sets whether its name matches the lead's company name (in another letter case, so `iexact` is exercised); X sets whether it is assigned to the caller. With M = F, X describes an account the conversion never looks at: that is how the table shows X is irrelevant there. All 16 combinations are constructible.

### 1.1 MCC table (16 rows, all executed: `test_p_mcc_patch_conversion[P01..P16]`)

| Row | K | E | M | X | accept | Response | Evaluated (K,E,M,X) |
|---|---|---|---|---|---|---|---|
| P01 | F | F | F | F | F | 400 email: needs an e-mail | F,F,-,- |
| P02 | F | F | F | T | F | 400 email: needs an e-mail | F,F,-,- |
| P03 | F | F | T | F | F | 400 email: needs an e-mail | F,F,-,- |
| P04 | F | F | T | T | F | 400 email: needs an e-mail | F,F,-,- |
| P05 | F | T | F | F | T | 200 converted (new account) | F,T,F,- |
| P06 | F | T | F | T | T | 200 converted (new account) | F,T,F,- |
| P07 | F | T | T | F | F | 400 status: account exists, no access | F,T,T,F |
| P08 | F | T | T | T | T | 200 converted (joins the account) | F,T,T,T |
| P09 | T | F | F | F | F | 400 status: already converted | T,-,-,- |
| P10 | T | F | F | T | F | 400 status: already converted | T,-,-,- |
| P11 | T | F | T | F | F | 400 status: already converted | T,-,-,- |
| P12 | T | F | T | T | F | 400 status: already converted | T,-,-,- |
| P13 | T | T | F | F | F | 400 status: already converted | T,-,-,- |
| P14 | T | T | F | T | F | 400 status: already converted | T,-,-,- |
| P15 | T | T | T | F | F | 400 status: already converted | T,-,-,- |
| P16 | T | T | T | T | F | 400 status: already converted | T,-,-,- |

Each test asserts the status code, the exact error key (and message prefix), the lead's status afterwards, the number of Opportunities (1 after an accepted conversion, 0 otherwise), whether an Account was created or joined (`account_id` = the existing account in P08) and that no Account was created on any refusal.

### 1.2 Short-circuit feasibility (proved, not assumed)

The guards are sequential early returns, so only 5 **evaluated** vectors exist: `T---`, `FF--`, `FTF-`, `FTTF`, `FTTT` (16 input rows -> 5 paths). The other 11 evaluated combinations are infeasible: e.g. E is never evaluated when K = T (the request is refused at line 1025 before the serializer exists), and X is never evaluated when M = F (the loop over matching accounts has no iteration). Each row test **measures** which conditions were evaluated with call-counting spies: `lead_views.conversion_refusal` (runs iff M is evaluated) and `services.has_account_access` (runs iff X is evaluated), and asserts them against the "Evaluated" column. All 16 rows pass these assertions, so the short-circuit column above is observed behaviour.

### 1.3 MC/DC derived from the MCC table

| Condition | Pair (rows) | K,E,M,X | Outcome | Only this condition differs |
|---|---|---|---|---|
| K | P05 / P13 | FTFF / TTFF | accept / refuse | yes |
| E | P05 / P01 | FTFF / FFFF | accept / refuse | yes |
| M | P05 / P07 | FTFF / FTTF | accept / refuse | yes |
| X | P08 / P07 | FTTT / FTTF | accept / refuse | yes |

Minimal MC/DC set: **{P01, P05, P07, P08, P13}** = N + 1 = 5 tests for N = 4 conditions; these are exactly the 5 short-circuit-feasible evaluation vectors, so unique-cause and masking MC/DC coincide. `test_p_mcdc_pairs[K|E|M|X]` re-runs each pair, asserts exactly one condition differs and that the outcomes are `[200, 400]`.

**Found by this table, the same precondition through PUT:** PUT checks K in `validate_status` and E only as "key `email` present" (`serializer.py:159-163`). `PUT {"status": "converted", "email": ""}` converts the lead without an e-mail and without a Contact: **DEF-A1-004** (`docs/team/defects/DEF-A1-004.md`, strict xfail `test_put_conversion_with_blank_email_is_refused`).

## 2. Decision V: who reaches a W2 handler (`get_object` -> `visible_leads_qs`), and the delete rule

```python
# lead_views.py:563-579 (every PATCH / PUT / DELETE starts here)
def get_object(self, pk):
    visible = access.visible_leads_qs(self.request.profile)
    ...
    return get_object_or_404(visible, id=pk)                 # hidden or foreign -> 404

# access.py:43-59
def visible_leads_qs(profile):
    qs = Lead.objects.filter(org=profile.org)                # O  (SQL)
    if is_org_admin(profile):                                # A or B (Python, permissions.py:48-53)
        return qs
    return qs.filter(Q(created_by=profile.user)              # C  (SQL)
                     | Q(pk__in=Lead.objects.filter(assigned_to=profile).values("pk")))   # D (SQL)

# lead_views.py:1168-1182
def delete(self, request, pk, **kwargs):
    self.object = self.get_object(pk)                        # V
    if access.may_delete_lead(request.profile, self.object): # A or B or C
        ... 200
    return 403
```

| Id | Atomic condition | Evaluated by |
|---|---|---|
| O | the lead belongs to the caller's org | SQL `WHERE org_id = ...`, always |
| A | `profile.role == "ADMIN"` | Python, `is_org_admin` |
| B | `profile.user.is_superuser is True` | Python, `is_org_admin`, only when A = F |
| C | `lead.created_by == profile.user` | SQL, only when A = B = F |
| D | the caller's profile is one of the lead's assignees | SQL subquery, only when A = B = F |

**V = O ∧ (A ∨ B ∨ C ∨ D)**; PATCH (a non-converting edit) answers 200 iff V, else 404. **DELETE** answers 404 iff ¬V, 200 iff V ∧ (A ∨ B ∨ C), 403 iff V ∧ ¬A ∧ ¬B ∧ ¬C (i.e. O ∧ D only: an assignee).

**Constructing the rows.** All 32 combinations are constructible with real rows: O = F with C = T is a User who is a member of the caller's org and created a lead in another org (a User may belong to several orgs; legal data); O = F with D = T is a lead of another org whose assignee list holds a profile of the caller's org (inconsistent data, built on purpose so the table shows O is not masked by D). A = T with B = T is an ADMIN-role superuser.

### 2.1 MCC table (32 rows, each executed twice: `test_v_mcc_patch[V01..V32]` and `test_v_mcc_delete[V01..V32]`)

| Row | O | A | B | C | D | V | PATCH | DELETE | Evaluated (O,A,B,C,D) |
|---|---|---|---|---|---|---|---|---|---|
| V01 | F | F | F | F | F | F | 404 | 404 | F,F,F,F,F |
| V02 | F | F | F | F | T | F | 404 | 404 | F,F,F,F,T |
| V03 | F | F | F | T | F | F | 404 | 404 | F,F,F,T,F |
| V04 | F | F | F | T | T | F | 404 | 404 | F,F,F,T,T |
| V05 | F | F | T | F | F | F | 404 | 404 | F,F,T,-,- |
| V06 | F | F | T | F | T | F | 404 | 404 | F,F,T,-,- |
| V07 | F | F | T | T | F | F | 404 | 404 | F,F,T,-,- |
| V08 | F | F | T | T | T | F | 404 | 404 | F,F,T,-,- |
| V09 | F | T | F | F | F | F | 404 | 404 | F,T,-,-,- |
| V10 | F | T | F | F | T | F | 404 | 404 | F,T,-,-,- |
| V11 | F | T | F | T | F | F | 404 | 404 | F,T,-,-,- |
| V12 | F | T | F | T | T | F | 404 | 404 | F,T,-,-,- |
| V13 | F | T | T | F | F | F | 404 | 404 | F,T,-,-,- |
| V14 | F | T | T | F | T | F | 404 | 404 | F,T,-,-,- |
| V15 | F | T | T | T | F | F | 404 | 404 | F,T,-,-,- |
| V16 | F | T | T | T | T | F | 404 | 404 | F,T,-,-,- |
| V17 | T | F | F | F | F | F | 404 | 404 | T,F,F,F,F |
| V18 | T | F | F | F | T | T | 200 | **403** | T,F,F,F,T |
| V19 | T | F | F | T | F | T | 200 | 200 | T,F,F,T,F |
| V20 | T | F | F | T | T | T | 200 | 200 | T,F,F,T,T |
| V21 | T | F | T | F | F | T | 200 | 200 | T,F,T,-,- |
| V22 | T | F | T | F | T | T | 200 | 200 | T,F,T,-,- |
| V23 | T | F | T | T | F | T | 200 | 200 | T,F,T,-,- |
| V24 | T | F | T | T | T | T | 200 | 200 | T,F,T,-,- |
| V25 | T | T | F | F | F | T | 200 | 200 | T,T,-,-,- |
| V26 | T | T | F | F | T | T | 200 | 200 | T,T,-,-,- |
| V27 | T | T | F | T | F | T | 200 | 200 | T,T,-,-,- |
| V28 | T | T | F | T | T | T | 200 | 200 | T,T,-,-,- |
| V29 | T | T | T | F | F | T | 200 | 200 | T,T,-,-,- |
| V30 | T | T | T | F | T | T | 200 | 200 | T,T,-,-,- |
| V31 | T | T | T | T | F | T | 200 | 200 | T,T,-,-,- |
| V32 | T | T | T | T | T | T | 200 | 200 | T,T,-,-,- |

The PATCH test also asserts the edit was persisted iff V; the DELETE test asserts the row still exists iff the answer was not 200.

### 2.2 Short-circuit feasibility

A and B are Python (`is_org_admin`: `if role == "ADMIN": return True`, then `is_superuser is True`); O, C and D are predicates of ONE SQL `WHERE` clause, and C/D are only **part of the query** when A = B = F. So the evaluated vectors are: A = T -> (O, A) = 2 vectors; A = F, B = T -> (O, A, B) = 2; A = B = F -> (O, A, B, C, D) = 8; **12 distinct evaluated vectors** from 32 input rows (the other 20 differ only in conditions that are never evaluated). Proof: `test_v_short_circuit_sql[...]` renders the queryset SQL and asserts the `WHERE` clause contains `org_id` always and contains `created_by_id` / `lead_assigned_to` **iff** A = B = F. (Inside the SQL WHERE the database may evaluate O, C, D in any order; that is not observable and not under the code's control, so all three are treated as evaluated.)

### 2.3 MC/DC derived from the MCC table

| Condition | Pair (rows) | O,A,B,C,D | PATCH | Only this condition differs |
|---|---|---|---|---|
| O | V02 / V18 | FFFFT / TFFFT | 404 / 200 | yes |
| A | V17 / V25 | TFFFF / TTFFF | 404 / 200 | yes |
| B | V17 / V21 | TFFFF / TFTFF | 404 / 200 | yes |
| C | V17 / V19 | TFFFF / TFFTF | 404 / 200 | yes |
| D | V17 / V18 | TFFFF / TFFFT | 404 / 200 | yes |

Minimal MC/DC set for V: **{V02, V17, V18, V19, V21, V25}** = N + 1 = 6 for N = 5. For the delete outcome inside V (200 vs 403) the pairs are A: V18/V26, B: V18/V22, C: V18/V20 (D is held T so the lead is visible; D itself never grants delete: V18 = 403). Tests: `test_v_mcdc_pairs[O|A|B|C|D]` (outcomes `[404, 200]`) and `test_delete_mcdc_pairs[A|B|C]` (outcomes `[403, 200]`).

## 3. Secondary decisions (kept, with where they are used)

| Decision | Used by | Conditions | MCC rows | Minimal MC/DC set | Tests (`test_br02_access_mcc.py`) |
|---|---|---|---|---|---|
| `has_lead_access` = A ∨ B ∨ C ∨ D (`access.py:16-33`) | only `LeadKanbanCardSerializer.get_can_move` (kanban drag flag), not W1/W2 | A, B, C, D | 16 (M01-M16), 5 evaluated vectors | {M01, M02, M03, M05, M09} | `test_has_lead_access_mcc[M01..M16]` (each row also checks `visible_leads_qs` gives the same answer), `test_has_lead_access_mcdc_pair`, `test_short_circuit_query_count` (D runs the only query) |
| `may_delete_lead` = A ∨ B ∨ C (`access.py:36-40`) | `LeadDetailView.delete` (W2, FR-13; also part of decision V's delete outcome above) and the merge view | A, B, C (D shown irrelevant) | 8 (D1-D8), 4 evaluated vectors | {D1, D2, D3, D5} | `test_may_delete_lead_mcc[D1..D8]` |
| `is_org_admin` = ¬P ∧ (A ∨ B) (`permissions.py:11-53`) | every decision above (supplies A, B) | P (profile None), A, B | 5 feasible (I1-I5; 3 infeasible: no profile) | {I1, I2, I3, I4} | `test_is_org_admin_none_profile_is_not_admin`, `test_is_org_admin_rows`, `test_is_org_admin_equivalence_classes` |
| `HasOrgContext.has_permission` (`permissions.py:95-120`) | every W1/W2 request (FR-02) | profile present, org present, profile active | decision table H1-H6 | | `test_w1_w2_views.py::test_has_org_context_decision_table` |

The full 16-row and 8-row tables of `has_lead_access` / `may_delete_lead` from the first version are unchanged and still executed (rows M01-M16, D1-D8 in the test ids).

## 4. Results (real runs, 2026-11-25)

`test_w2_mcc_request_path.py`: **95 passed, 1 xfailed** (strict, DEF-A1-004): 16 P rows, 4 P pairs, 32 V rows via PATCH, 32 V rows via DELETE, 5 V pairs, 3 delete pairs, 3 short-circuit SQL checks; plus the secondary tables in `test_br02_access_mcc.py` (all pass). Raw output: `docs/team/results/area1_raw/review_fixes/pytest_unit_after.txt`. Mutation evidence for these decisions (mutmut on `get_object`, `patch`, `delete`, `_conversion_refused`, `conversion_refusal`, `visible_leads_qs`; rule operators OP-AUTH / OP-GUARD / OP-STAT on the same lines): `docs/team/results/area1_mutation_analysis.md` section 6.
