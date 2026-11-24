# DEF-A3B-004: Creating a lead is not atomic; a failure after the INSERT leaves a partial lead and the retry is refused

| Field | Value |
|---|---|
| Component | `backend/leads/views/lead_views.py` `LeadListView.post` (lines 415-556): the INSERT is committed at lines 449-454 (`with transaction.atomic(): serializer.save(...)` is only a savepoint-sized block in autocommit mode), tags / contacts / attachment / teams / **assignees** are written afterwards (lines 472-498) outside any transaction; `_atomic_when_converting` (lines 70-94) wraps only converting requests |
| Found by | Area 3b failure-and-recovery test (test double), 2026-11-24 |
| Requirement / rule | FR-01 (lead stored with the submitted values), BR-04 (one lead per e-mail), recovery requirement (no partial record after a failed write) |
| Severity | **Major**: a request that the client sees as failed (HTTP 500) leaves a committed lead without its assignee(s) (and tags/teams/contacts/attachment); the user's natural retry is refused with 400 "Another lead in this organisation already uses that email address", so the record cannot be completed through the same action and the assignee is never notified |
| Priority | High |
| Status | Open |
| Triage decision | Accept. Reproduced automatically; kept as a strict `xfail` test until fixed |
| Pareto category | Transaction / data integrity |
| Linked risk | Product risk "failed or partial write corrupts the shared Lead record" (risk register: data integrity of the shared record; to be linked to its R-id by the test-management owner) |

## Steps to reproduce (automated)

`tests/team/perf/recovery/test_recovery_test_double.py::test_create_lead_db_down_after_insert_leaves_no_partial_record`
(`bash scripts/team/run_recovery.sh`, part 1; raw: `docs/team/results/area3b_raw/recovery/test_double_pytest_output.txt`)

1. ADMIN posts `POST /api/leads/` `{"email": "recov.create.after_insert@example.com", "status": "assigned", "assigned_to": [<admin profile id>]}`.
2. A test double makes the database fail (`OperationalError`, "server closed the connection unexpectedly") at the first step after the INSERT (`replace_visible_contacts`, line 478).
3. Read the persisted state, then retry the identical request.

## Expected

The failed request leaves nothing behind (or the whole lead with its assignees); the retry returns 200 and exactly one complete lead (assigned to the admin) exists.

## Actual (raw output)

```
RECOVERY create[after_insert]: failed=500 persisted_after_failure=[{'id': UUID('a34183c0-...'), 'status': 'assigned'}]
RECOVERY create[after_insert]: retry=400 b'{"error":true,"errors":{"email":["Another lead in this organisation already uses that email address."]}}'
RECOVERY create[after_insert]: final leads=1 assignees=[[]]
XFAIL ... DEF-A3B-004
```

No duplicate is created (BR-04 holds), but the stored lead has **no assignee** and the client was told the save failed.

## Root cause

The view relies on autocommit for the non-converting path: `serializer.save()` commits the lead row immediately, and the related writes that follow are separate autocommitted statements. The upstream author made the conversion path atomic (`_atomic_when_converting`, docstring: "Without a transaction a failure part-way left whichever of those had already been written") but left plain creation outside that transaction. The same pattern exists in `put` (line 835) for non-converting edits.

## Corrective action

Wrap the whole non-converting create in one transaction (e.g. apply `transaction.atomic()` to the entire `post` body, or set `ATOMIC_REQUESTS=True` for the API), and move the e-mail `.delay()` into `transaction.on_commit` (as the conversion branch already does at line 526), so a failure anywhere rolls back the lead and its relations together.

## Preventive action

* Keep the strict-xfail recovery test in CI; it turns green (XPASS -> fail) when the fix lands and must then be converted to a normal test.
* Code-review rule for state-changing views: one transaction per request; side effects (e-mail, webhooks) only `on_commit`.
* Add the "fail after first write" test-double pattern to every multi-statement write path (create, PUT, merge).
