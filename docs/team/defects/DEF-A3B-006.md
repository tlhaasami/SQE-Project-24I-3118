# DEF-A3B-006: With the Celery broker (Redis) down, creating an assigned lead hangs (> 90 s, client timeout) although the lead is already committed

| Field | Value |
|---|---|
| Component | `backend/leads/views/lead_views.py` `LeadListView.post`: the lead and its assignees are committed (lines 449-498), then `send_email_to_assigned_user.delay(...)` is called directly (line 507), not via `transaction.on_commit` and without a publish timeout; the Celery broker is Redis (`backend/crm/settings.py:303`) |
| Found by | Area 3b failure-and-recovery test on the isolated stack (real Redis stopped), 2026-11-24 |
| Requirement / rule | FR-01 (create returns 200 with the id), recovery requirement (client learns the true outcome; retry yields the expected final state) |
| Severity | **Major**: the user's save blocks indefinitely and ends in a timeout although the lead was stored; the retry is refused as a duplicate (BR-04), so the user believes the save failed twice. Under load each hung request also holds a server thread |
| Priority | High |
| Status | Open |
| Triage decision | Accept. Same root family as DEF-A3B-004 (side effects and writes not ordered/atomic) |
| Pareto category | Transaction / data integrity (side effect ordering, dependency timeouts) |
| Linked risk | **R-06** Failed or partial write / dependency outage leaves an incomplete record or misleads the user (`docs/team/mgmt/03_risk_register.md`) |

## Steps to reproduce (automated)

`tests/team/perf/isolated/recovery_isolated_stack.py::test_create_lead_broker_unavailable_then_retry` (`bash scripts/team/run_recovery.sh`, part 2):
`docker compose -p area3b stop redis`, then `POST /api/leads/` with `assigned_to: [<USER profile>]` (client timeout 90 s), then `start redis`, read Postgres, retry.

## Expected

Either a fast 200 (the e-mail is queued later or dropped with a logged error) or a fast error with nothing stored. The response must match what was persisted.

## Actual (raw: `docs/team/results/area3b_raw/recovery/isolated_stack_recovery_log.json`)

```
request during outage {"status": null, "seconds": 90.01, "body": "ReadTimeout: ... Read timed out. (read timeout=90)"}
persisted after failure {"rows": [["44bf0686-...", "assigned", "1"]], "consistent_with_response": false}
retry {"status": 400, ... "Another lead in this organisation already uses that email address."}
final state {"rows": [["44bf0686-...", "assigned", "1"]]}
```

Final state is correct (exactly one complete lead with its assignee, no duplicate), but the client never received the answer. The runserver log of the isolated backend shows no response line for the hung request even after Redis was back: the last `POST /api/leads/` line is the retry at 18:43:28 UTC, and a check about one hour later (after the perf runs) still showed no completion, so the request thread stayed blocked.

## Root cause

The broker publish is synchronous inside the request and kombu keeps retrying the connection to an unavailable broker; the write it notifies about was already committed (autocommit), so the request can neither succeed quickly nor roll back.

## Corrective action

Publish after commit and never block the request on the broker: `transaction.on_commit(lambda: send_email_to_assigned_user.apply_async(args=..., retry=True, retry_policy={"max_retries": 2, "interval_start": 0, "interval_step": 0.5, "interval_max": 1}))`, catch `kombu.exceptions.OperationalError` and log it (e-mail is best-effort, the lead is the business record); set `broker_transport_options`/`broker_connection_timeout`.

## Preventive action

Outage tests for every external dependency (DB, Redis, SMTP) in CI on an isolated stack; request timeouts on the WSGI server; health check that includes the broker.
