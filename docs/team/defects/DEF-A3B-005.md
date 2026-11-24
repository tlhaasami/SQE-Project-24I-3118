# DEF-A3B-005: A database outage is reported as 403 "Organization context is required. Please login again."

| Field | Value |
|---|---|
| Component | `backend/common/middleware/get_company.py` `GetProfileAndOrg._process_jwt_auth` (lines 239-296): the broad `except Exception` at lines 293-296 also swallows `django.db.OperationalError` raised by the profile lookup (lines 265-267); `request.profile` stays `None` and `HasOrgContext` (`backend/common/permissions.py:95-125`) answers 403 |
| Found by | Area 3b failure-and-recovery test on the isolated stack (real Postgres stopped), 2026-11-24 |
| Requirement / rule | FR-02 (403 is the documented answer for a *missing/invalid credential*, not for a server fault); recovery/observability requirement |
| Severity | **Minor** (fail-closed: nothing is written, so no integrity or confidentiality impact) |
| Priority | Medium |
| Status | Open |
| Triage decision | Accept; fix with the error-handling clean-up. Not a security hole (access is denied), but it hides outages |
| Pareto category | Error handling / observability |
| Linked risk | **R-06** Failed or partial write / dependency outage leaves an incomplete record or misleads the user (`docs/team/mgmt/03_risk_register.md`) |

## Steps to reproduce (automated)

`tests/team/perf/isolated/recovery_isolated_stack.py::test_create_lead_postgres_unavailable_then_retry` (`bash scripts/team/run_recovery.sh`, part 2):
`docker compose -p area3b stop db`, then `POST http://localhost:18000/api/leads/` with a valid ADMIN JWT.

## Expected

A server-side error that tells the client the service is temporarily unavailable (HTTP 503, or 500), so that the client retries later and monitoring counts a 5xx.

## Actual (raw: `docs/team/results/area3b_raw/recovery/isolated_stack_recovery_log.json`)

```
request during outage {"status": 403, "seconds": 8.04, "body": "{\"detail\": \"Organization context is required. Please login again.\"}"}
```

The UI would send the user to sign in again although their session is valid; error-rate monitoring that alerts on 5xx sees nothing. After `start db` the retry succeeds (200) and exactly one lead exists (the recovery invariant holds).

## Root cause

The middleware treats every exception during JWT processing as "invalid token, let DRF decide" (comment at line 294). That is right for token errors (`TokenError`, `InvalidToken`) but not for infrastructure errors; the catch-all was written for the first case and silently covers the second.

## Corrective action

Catch only token/validation exceptions (`rest_framework_simplejwt.exceptions.TokenError`, `InvalidToken`, `KeyError`, `IndexError`) in `_process_jwt_auth`; let `DatabaseError` propagate (Django returns 500) or map it to 503 with `Retry-After`.

## Preventive action

Keep the isolated-stack outage test; add a lint/review rule against bare `except Exception` in authentication paths; alert on authentication-failure spikes as well as on 5xx.
