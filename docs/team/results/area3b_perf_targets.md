# Area 3b - performance targets (set BEFORE any load run)

Written and committed before the first k6 run; the commit timestamp of this file precedes every result in `docs/team/results/area3b_raw/perf/`. The targets are not changed after the runs. If the system misses them, that is reported as a result, not corrected here.

## Operation under test

**W1 "create a lead": `POST /api/leads/`** (`LeadListView.post`, `backend/leads/views/lead_views.py`), called as the regular member `sqe.user@example.com` (role USER) with a JSON body with a unique synthetic e-mail per request (`perf.<vu>.<iter>.<uuid>@example.com`), first/last name, company, `status: "assigned"`, `opportunity_amount`, `probability`.

Why this operation: it is the state-changing entry point of the shared record (the Lead that W2 later reads and converts). It is the heaviest step of W1 on the server: org-context middleware, the RLS session variable, serializer validation including the case-insensitive per-org e-mail uniqueness lookup (BR-04), lead-source lookup, the INSERT, the assignee M2M and the `on_commit` e-mail queueing. It is also the operation in the recovery test.

## Workloads and limits

| Workload | Simulated users (k6 VUs) | Think time | Measured window | p95 limit (`http_req_duration`, steady window) | Unexpected failure limit |
|---|---|---|---|---|---|
| WL-1 | 1 | none (back-to-back requests) | >= 60 s after reaching 1 VU | **p95 <= 500 ms** | **< 1 %** of requests |
| WL-5 | 5 concurrent | none (back-to-back requests) | >= 60 s after all 5 VUs are running | **p95 <= 1000 ms** | **< 1 %** of requests |

Each workload is run **twice** (WL-1 run A/B, WL-5 run A/B), same build, same machine, same starting data.

### Definitions

* **Response time** = k6 `http_req_duration` (request sent until the last response byte received), only for requests that **start** inside the steady window (tag `phase=steady`). Ramp-up requests are tagged `phase=ramp` and excluded.
* **Expected result** = HTTP 200 with `{"error": false, "id": <uuid>}`.
* **Expected rejection** (counted separately, NOT an unexpected failure) = HTTP 400 whose body names `email` "already uses that email address" (duplicate e-mail, BR-04). The workload generates unique e-mails, so the expected count is 0; any that occur are reported in their own column.
* **Unexpected failure** = any other outcome: HTTP 5xx, 401/403/404, any other 4xx, a 200 without an `id`, a network error or a k6 timeout (60 s).
* **Requests/s** = completed steady-window requests / steady-window length (s).

## Justification of the limits

* **WL-1, p95 <= 500 ms.** Creating a lead is an interactive form submit by one person (UI "Create lead" waits for this call before redirecting to the lead page). Response-time research commonly used for interactive systems (Nielsen: 0.1 s feels instant, 1 s keeps the flow of thought; the brief's own example uses 500 ms) puts a single form save comfortably under one second including the browser and SvelteKit round-trip; the API share must therefore stay at about half a second for 95 % of saves. The operation is one INSERT plus a handful of indexed lookups, so with one user and no contention 500 ms is a fair, not a lenient, limit, even on the development server.
* **WL-5, p95 <= 1000 ms.** Five members saving continuously with zero think time is far more load than a small sales team produces (a person saves a lead every tens of seconds at most), so it is a stress level for this deployment. The stack under test is the project's documented **development** deployment (Django `runserver`, `DEBUG=True`, `CONN_MAX_AGE=0` so a new Postgres connection per request, code bind-mounted from a Windows host into Docker Desktop). We allow p95 to double relative to WL-1 but keep it at the 1 s flow-of-thought boundary: above 1 s a user notices the save stalling.
* **Unexpected failures < 1 % (both workloads).** A lost or failed save of a sales lead is a lost business record. With 1 VU there is no contention, so the true expectation is 0; with 5 VUs the only plausible failure sources are database/connection errors under concurrency or the per-org e-mail uniqueness check racing. 1 % is the brief's example threshold and is the largest loss rate we consider acceptable for a write that the user must otherwise redo. Duplicate-e-mail 400s are excluded because they are correct business-rule behaviour (BR-04), not failures, and the workload is designed so they should not happen.

## Environment and comparability rules (fixed before the runs)

* **Isolated stack** (compose project `area3b`, file `tests/team/perf/docker-compose.area3b.yml`): the same backend image (`repo-backend:latest`, same code via the same bind mount, same `.env.docker`) with its **own** Postgres 16 volume and Redis, API on host port 18000. k6 runs in Docker on the same compose network and calls `http://backend:8000`. The shared team stack (ports 8000/5181/5432) is not touched, so other workstreams' activity does not write into the measured database. (The host CPU is still shared with whatever else runs on the machine; this is recorded with every run.)
* **Starting data** for every run: the team seed (`scripts/team/seed_team_data.py`: org "SQE Team Org", ADMIN/USER/USER2, 3 seed leads) with all `perf.*` leads deleted before the run (`tests/team/perf/cleanup_perf_leads.py`), so each run starts with the same rows. Lead count before/after is recorded.
* Same k6 script (`tests/team/perf/create_lead.js`) and same k6 image for all four runs; only `VUS` changes. Ramp-up 10 s, steady window 70 s (>= 60 s required), graceful stop excluded.
* Recorded per run: start/end time, k6 version, Docker version, CPU/RAM/OS, git commit of the app, DB lead counts before/after, the raw k6 summary JSON, raw k6 stdout and the per-request raw points (`--out json`).
