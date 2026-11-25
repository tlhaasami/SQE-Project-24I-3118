# Area 3b - Performance and recovery (Leads W1: `POST /api/leads/`)

All numbers below are copied from raw files produced by the scripts; nothing is estimated.
Reproduce: `bash scripts/team/run_perf.sh` (set `PERF_OUT=.../area3b_raw/perf_rerun` for the re-run) and `bash scripts/team/run_recovery.sh`.

**Two run sets exist.** Run set 1 (`area3b_raw/perf/`, 2026-11-25 00:26-00:36) was taken while other jobs of this project (mutation testing, CI container, other agents' tests) were loading the CPU; it is kept unchanged and labelled **run set 1 (contended, superseded)**. **Run set 2** (`area3b_raw/perf_rerun/`, 2026-11-25 05:10-05:18) is the re-run on a quiet machine and is the result used for the verdict. Why: `area3b_perf_rerun_note.md`. The limits in `area3b_perf_targets.md` were not changed.

## 1. Operation and targets (set before testing)

Operation: **W1 create a lead, `POST /api/leads/`** as the regular member `sqe.user@example.com` (USER), JSON body with a unique synthetic e-mail per request. Full justification: `docs/team/results/area3b_perf_targets.md`, committed in `f612b3e` at **2026-11-24 23:22:03 +0500**, i.e. before the first load run (first k6 run started 2026-11-25 00:26:57 +0500; raw files committed in `f2e5944`).

| Workload | VUs | p95 limit | Unexpected-failure limit | Why |
|---|---|---|---|---|
| WL-1 | 1 | <= 500 ms | < 1 % | one interactive form save; half of the 1 s flow-of-thought limit for the API share |
| WL-5 | 5 concurrent, zero think time | <= 1000 ms | < 1 % | stress level for a small sales team on the development server; must stay under the 1 s "noticeable stall" boundary |

Expected 400 duplicate-e-mail rejections (BR-04) are counted separately and are not failures; anything else that is not a 200 with an id (5xx, other 4xx, timeouts, network errors) is an unexpected failure.

## 2. Method

* **Tool:** Grafana k6 OSS **v1.4.2** (`grafana/k6:1.4.2` Docker image), one script `tests/team/perf/create_lead.js`; only `VUS` changes between workloads.
* **Shape:** `ramping-vus` 0 -> N over 10 s, then N held for **70 s**. Every request is tagged `phase=ramp|steady` by its start time; p95, requests/s and failure % are computed **only for the steady window** (sub-metrics `http_req_duration{phase:steady}`, `http_reqs{phase:steady}`, `unexpected_failures{phase:steady}`; requests/s = steady requests / 70 s). The steady p95 was re-computed independently from the per-request raw points (`--out json`) by `tests/team/perf/perf_report.py`; it matches k6 to 0.1 ms for all four runs.
* **Isolation:** compose project `area3b` (`tests/team/perf/docker-compose.area3b.yml`): same backend image `repo-backend:latest` (sha256:78d56c1d...), same code (bind mount), same `.env.docker`, own Postgres 16 + Redis, API :18000. k6 runs on the same Docker network and calls `http://backend:8000`. The shared team stack never received load and its data was never touched.
* **Same starting data:** before each run `tests/team/perf/cleanup_perf_leads.py` deletes all `perf.*` leads; every run started with exactly the 3 seed leads (`leads_total_before: 3, area3b_leads_before: 0` for all four runs, `run_perf_console.txt`). After each run the number of leads created matched k6's count of 200 responses (e.g. wl5_runB: 782 iterations, 782 `perf.*` rows found and deleted), so every 200 corresponds to exactly one stored lead and nothing was lost or duplicated.
* **Order:** interleaved wl1_runA, wl5_runA, wl1_runB, wl5_runB, in both run sets (set 1: 00:26-00:36 +0500; set 2: 05:10-05:18 +0500), so slow drift of the host affects both workloads alike. In set 2 nothing else heavy was started by this project during the four runs.

### Environment (`area3b_raw/perf/environment.txt`; run set 2 is identical: same host, Docker, image sha256:78d56c1d, k6 1.4.2, Python 3.12.16 / Django 6.1.2, see `area3b_raw/perf_rerun/environment.txt`)

| Item | Value |
|---|---|
| Host | Windows 11 Home 10.0.26300, Intel Core i5-13420H (8 cores / 12 threads), 32 GB RAM (33 970 917 376 B) |
| Docker | Engine/client 29.7.2, Docker Desktop VM: 12 CPUs, 15.4 GiB, kernel 6.18.33.2-microsoft-standard-WSL2 |
| App | git `4ffbf06` (upstream baseline f63fe8cf, no app changes by this area), Python 3.12.16, Django 6.1.2, `runserver` (DEBUG=True, CONN_MAX_AGE=0), Postgres 16-alpine, Redis 7-alpine |
| k6 | v1.4.2 (go1.25.3, linux/amd64) |
| DB state | 1 org, 3 users, 3 seed leads, 0 `perf.*` leads at the start of every run |

**Run set 1 shared-machine caveat (honest; this is why set 1 is superseded):** the host was not quiet. `docker stats` snapshots taken right before each run (`<run>_docker_stats_before.txt`) show other workstreams' containers busy on the same CPU: a mutation-testing container at ~376-396 % CPU (runs A of both workloads and wl1_runB), an unrelated CI container at 28-144 %, and the shared team backend at 86-136 % (other agents' API/browser tests). The isolated stack removes interference in the *database and application process*, but not CPU contention. This is the most likely reason for the run-to-run spread (wl1: p95 441.7 vs 288.4 ms; wl5: 793.2 vs 649.8 ms). Both runs of each workload still met the limits.

## 3. Results

### 3.1 Run set 2 (quiet machine, 2026-11-25 05:10-05:18 +0500) - the result of record

Raw: `area3b_raw/perf_rerun/` (`perf_results.md/json`, `<run>_summary.json`, `<run>_points.json.gz`, `<run>_k6_stdout.txt`, `run_perf_console.txt`, `preflight_quiet_check.txt`, `<run>_host_load_before/during.txt`, `<run>_docker_stats_before/after.txt`, `environment.txt`). Limits from `area3b_perf_targets.md` (unchanged).

| Run | VUs | Steady window | Requests (steady) | Requests/s | **p95 (ms)** | Limit | Median | p99 | Max | **Unexpected failures** | Expected 400 dup. | Meets limits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WL-1 run A | 1 | 70 s | 507 | **7.24** | **163.8** | <= 500 | 132.1 | 183.7 | 267.5 | **0 %** (0/507) | 0 | **YES** |
| WL-1 run B | 1 | 70 s | 497 | **7.10** | **175.4** | <= 500 | 135.6 | 192.0 | 219.2 | **0 %** (0/497) | 0 | **YES** |
| WL-5 run A | 5 | 70 s | 1346 | **19.23** | **327.8** | <= 1000 | 255.5 | 441.8 | 492.0 | **0 %** (0/1346) | 0 | **YES** |
| WL-5 run B | 5 | 70 s | 1325 | **18.93** | **328.0** | <= 1000 | 259.4 | 435.8 | 568.0 | **0 %** (0/1325) | 0 | **YES** |

* p95 independently recomputed from the per-request points (`--out json`, linear interpolation, `perf_report.py`) equals the k6 value to 0.1 ms in all four runs, with identical request counts; all steady responses were HTTP 200.
* **Data integrity:** each run started with 3 seed leads and 0 `perf.*` leads. After each run the `perf.*` rows found and deleted equal the number of successful POSTs: wl1_runA 508 rows = 507 steady + 1 ramp POST; wl1_runB 498 = 497 + 1; wl5_runA 1467 = 1346 + 121; wl5_runB 1439 = 1325 + 114 (`all_phases_requests` is one higher because of the single setup GET). After cleanup the DB was back to 3 leads every time (`run_perf_console.txt`).
* k6 exit code 0 in all four runs (no threshold crossed).

**Run-to-run variance (A vs B, same build, machine, data):**

| Workload | p95 A / B (ms) | Spread (ms) | Spread (% of mean) | Requests/s A / B | Run set 1 p95 spread (for comparison) |
|---|---|---|---|---|---|
| WL-1 | 163.8 / 175.4 | 11.6 | 6.8 % | 7.24 / 7.10 | 153.3 ms (441.7 / 288.4) |
| WL-5 | 327.8 / 328.0 | 0.2 | 0.1 % | 19.23 / 18.93 | 143.4 ms (793.2 / 649.8) |

**Comparison with the limits:** WL-1 worst p95 175.4 ms = 35 % of the 500 ms limit; WL-5 worst p95 328.0 ms = 33 % of the 1000 ms limit; unexpected failures 0 % of 3 675 steady requests against < 1 %. **Both limits are met in all four runs with a wide margin; the p99 values (max 441.8 ms for WL-5, 192.0 ms for WL-1) are also below the respective p95 limits.**

**Environment note for run set 2 (honest):** the machine was quieter but not empty. Verified by `preflight_quiet_check.txt` and the per-run files:
* No project container of this work was running: `area1-sonarqube` had already exited; no mutmut, sqe-ci or recov containers existed. The isolated stack `area3b` (db, redis, backend) and k6 were the only workload containers.
* Running and **not stopped** (not part of this work / not mine to stop): the main team stack `repo-*` (idle: backend 1-8 %, db 0-5 %, redis < 1 %, frontend 0 % in `docker stats`) and the unrelated Supabase local stack `*_qh-erp` (0-5 % each; one 15 % snapshot of `kong` in the pre-flight check). Small but not zero.
* Host CPU (Win32_Processor LoadPercentage, one sample before and every 15 s during each run): wl1_runA 31 before, 43-56 % during; wl1_runB 44 before, 43-59 % during; wl5_runA 5 before, 65-76 % during; wl5_runB 4 before, 67-80 % during. The WL-1 runs started at 31-44 % host load from non-container host processes (pre-flight top list: `dllhost` ~22 %, `vmmemwsl` ~22 % (the Docker VM itself), Windows Defender `msmpeng` ~9 %, VS Code, browser); this background activity was present for both WL-1 runs and is part of the measurement, and the 15-second PowerShell sampling itself adds a little CPU. The WL-5 rise to 65-80 % is the test load itself (5 VUs + backend + Postgres).
* I cannot prove zero interference; what can be said is that the CPU-hungry mutation container (~380-400 % in set 1) was absent and that A and B agree to 0.2 ms (WL-5) and 11.6 ms (WL-1), versus 143-153 ms in set 1.

### 3.2 Run set 1 (contended, superseded) - kept unchanged

Raw: `area3b_raw/perf/perf_results.md`, `<run>_summary.json`, `<run>_points.json.gz` (2026-11-25 00:26-00:36 +0500; contention described in the caveat in section 2). **Superseded by run set 2**; shown for transparency only.


**Run set 1 (contended, superseded):**

| Run | VUs | Steady window | Requests (steady) | Requests/s | **p95 (ms)** | Limit | Median | p99 | Max | **Unexpected failures** | Expected 400 dup. | Meets limits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WL-1 run A | 1 | 70 s | 237 | **3.39** | **441.7** | <= 500 | 279.9 | 520.9 | 667.4 | **0 %** (0/237) | 0 | **YES** |
| WL-1 run B | 1 | 70 s | 293 | **4.19** | **288.4** | <= 500 | 241.3 | 335.7 | 527.2 | **0 %** (0/293) | 0 | **YES** |
| WL-5 run A | 5 | 70 s | 589 | **8.41** | **793.2** | <= 1000 | 586.3 | 1032.6 | 1262.7 | **0 %** (0/589) | 0 | **YES** |
| WL-5 run B | 5 | 70 s | 711 | **10.16** | **649.8** | <= 1000 | 479.8 | 794.2 | 867.5 | **0 %** (0/711) | 0 | **YES** |

All steady-window responses were HTTP 200 (`raw_status_codes`). Ramp-up requests excluded from the table: 0, 1, 45 and 71 respectively.

## 4. Interpretation against the targets

### 4.1 Run set 2 (quiet machine; the verdict)

* **All four runs meet both limits with a wide margin** (WL-1 p95 164-175 ms vs 500 ms; WL-5 p95 328 ms vs 1000 ms; 0 unexpected failures in 3 675 steady requests; no BR-04 false rejection under 5 concurrent writers).
* **Repeatability:** A and B agree closely (WL-5 0.2 ms, WL-1 11.6 ms), so the number is a property of the build rather than of luck; the large spread of set 1 (143-153 ms) was caused by CPU contention.
* **Contention in set 1 was the dominant effect:** on the quiet machine the same build gives roughly half the p95 for WL-1 (164-175 vs 288-442 ms) and for WL-5 (328 vs 650-793 ms) and 1.9-2.3x the throughput (WL-5 19 vs 8-10 req/s; WL-1 7.1-7.2 vs 3.4-4.2). Set 1 under-stated what the system can do; the PASS verdict did not change.
* **Scaling:** 5x the users gave 2.6x the throughput (7.2 -> 19.1 req/s) and about 1.9x the median (134 -> 257 ms): the single-process development server (`runserver`, GIL) with a new Postgres connection per request (`CONN_MAX_AGE=0`) and RLS `set_config` round-trips queues requests, so throughput scaling is sub-linear; latency stays far inside the limits at this load. Production-grade serving (gunicorn workers, persistent connections) was not measured and is not claimed.
* **Correctness under load:** DB row counts equal the number of successful creates in all four runs.
* **Decision for the release criterion "create-lead performance": PASS** on this build and machine (development server, one host, synthetic data). Limits of the claim: one operation (`POST /api/leads/`), 70 s windows, 2 runs per workload, residual host background load as described.

### 4.2 Run set 1 (contended, superseded) - original interpretation, kept for the record

* **All four runs meet both limits.** WL-1 p95 is 288-442 ms (limit 500 ms), WL-5 p95 650-793 ms (limit 1000 ms); 0 unexpected failures in 1 830 steady-window requests, and no duplicate-e-mail rejection (the unique-e-mail design worked).
* **Margin is thin for WL-1 run A** (441.7 ms, 88 % of the limit) and its p99 (520.9 ms) is already above 500 ms; under a busier host the single-user target could be missed. WL-5 run A's p99 (1032.6 ms) also crosses 1 s. The limits are on p95, so these are observations, not failures, but they mean ~1 % of saves already feel slow under load.
* **Scaling:** going from 1 to 5 concurrent users raised throughput only from 3.4-4.2 to 8.4-10.2 requests/s (about 2.4x for 5x the users) while the median rose from ~240-280 ms to ~480-590 ms. Requests queue in the server: the development server (`runserver`, one Python process, GIL) with a new Postgres connection per request (`CONN_MAX_AGE=0`) and the RLS `set_config` round-trips per request is the bottleneck, plus the CPU contention above. A production deployment (gunicorn with several workers, persistent connections) would be expected to do better; that was not measured and is not claimed.
* **Correctness under load:** row counts before/after every run equal the number of 200 responses; the per-org e-mail uniqueness check never produced a false rejection with 5 concurrent writers.
* **Decision for the release criterion "create-lead performance":** PASS on this build and machine, with the caveats above (shared CPU, development server).

## 5. Failure-and-recovery tests

Two complementary automated tests for the state-changing operations of W1 (create) and W2 (convert). Runner: pytest. Script: `scripts/team/run_recovery.sh`. Raw: `area3b_raw/recovery/`.

### 5.1 Test double, conversion (W2) and create (W1) - `tests/team/perf/recovery/test_recovery_test_double.py`

Method: real Django/DRF request path in-process (`APIClient`, SQLite test DB, `django_db(transaction=True)`, so writes are really committed or rolled back; no test-wrapping transaction). A `unittest.mock` test double replaces one step of the write path with a function that raises `django.db.OperationalError("server closed the connection unexpectedly")`, i.e. the database becomes unavailable **part-way through the write**. Run inside the shared backend container on SQLite, so no shared data is touched.

Assertions per case: (1) state snapshot before; (2) failing request -> HTTP 500 and the double was reached; (3) persisted state after the failure equals the snapshot (no Account/Contact/Opportunity, lead still `in process`); (4) double removed, the same request retried -> 200 "Lead Converted Successfully"; (5) exactly one Account (named after the company), one Contact (lead e-mail), one Opportunity on that account, lead `converted`, ids equal to the response; (6) a second retry -> 400 and nothing changes.

| Case | Failure injected | After failure | After restore + retry | Second retry | Result |
|---|---|---|---|---|---|
| convert, before contact write | `Contact.objects.get_or_create` (Account already written in the transaction) | 500; 0 accounts, 0 contacts, 0 deals, lead `in process` | 200; 1 account, 1 contact, 1 deal, lead `converted` | 400, unchanged | **PASS** |
| convert, before opportunity write | `Opportunity.objects.create` (Account + Contact written) | 500; nothing persisted | 200; exactly 1 / 1 / 1 | 400, unchanged | **PASS** |
| convert, before lead status write | `_move_interactions` (Account + Contact + Opportunity written) | 500; nothing persisted | 200; exactly 1 / 1 / 1 | 400, unchanged | **PASS** |
| create, DB fails on the INSERT | `LeadCreateSerializer.create` | 500; 0 leads | 200; exactly 1 lead | 400 duplicate, still 1 | **PASS** |
| create with assignee, DB fails **after** the INSERT | `replace_visible_contacts` (first step after the lead row) | **500 but 1 lead committed, without its assignee** | **400 duplicate** (cannot complete) | - | **XFAIL (strict) = defect DEF-A3B-004** |

Raw result: `4 passed, 1 xfailed` (`test_double_pytest_output.txt`, `test_double_junit.xml`). Conversion is atomic thanks to `_atomic_when_converting` (`backend/leads/views/lead_views.py:70-94`); plain creation is not (lines 449-498 run in autocommit).

### 5.2 Real dependency outage on the isolated stack - `tests/team/perf/isolated/recovery_isolated_stack.py`

Method: the real service is stopped (`docker compose -p area3b stop db|redis`) before the request, then started again (`start`); persisted state is read straight from the isolated Postgres as the superuser (RLS cannot hide rows). Host pytest 9.1.1 + requests 2.34.2.

| Case | During outage | Persisted after failure | Retry after restore | Final state | Result |
|---|---|---|---|---|---|
| Postgres stopped, `POST /api/leads/` (ADMIN, with assignee) | **403** "Organization context is required. Please login again." after 8.04 s | none | 200 in 1.56 s (DB ready 0.5 s after start) | exactly 1 lead, status `assigned`, 1 assignee; second retry 400 duplicate, unchanged | **PASS** (invariants); misleading status code = **DEF-A3B-005** |
| Redis (Celery broker) stopped, `POST /api/leads/` with assignee | **no response; client timeout after 90.01 s** | **1 complete lead already committed** (`consistent_with_response: false`) | 400 duplicate (the write had happened) | exactly 1 complete lead, no duplicate | **PASS** (invariants: no duplicate, no partial row); hang + inconsistent outcome = **DEF-A3B-006** |

Raw: `isolated_stack_pytest_output.txt` (`2 passed`), `isolated_stack_recovery_log.json`, `isolated_backend_log_tail.txt`. A first attempt (`attempt1_*`) asserted "5xx during a DB outage" and failed on the real 403; because that assertion ran before the restore step, Postgres stayed down for the second test, which therefore also saw 403s. The test was corrected to restore the dependency in a `finally` block and to assert the invariant (write refused) while recording the status code; both attempts are kept as evidence.

### 5.3 Recovery verdict

* **Conversion (W2): recovers correctly** at every injected failure point: no half-converted lead, no orphan Account/Contact/Opportunity, the retry yields exactly one of each, and a repeated retry is refused.
* **Create (W1): no duplicates in any scenario** (BR-04 holds), but **two weaknesses**: a failure after the INSERT leaves a partial lead (no assignee) that the user cannot repair by retrying (DEF-A3B-004), and a broker outage makes the save hang although it was stored (DEF-A3B-006). A DB outage is fail-closed but reported as an authentication problem (DEF-A3B-005).

## 6. Findings from this section

| ID | Title | Severity | Root cause (short) | Fix |
|---|---|---|---|---|
| DEF-A3B-004 | Create not atomic: partial lead after mid-write failure, retry refused | Major | autocommit on non-converting create; relations written after the committed INSERT | one transaction per create; side effects `on_commit` |
| DEF-A3B-005 | DB outage answered as 403 "Please login again" | Minor | `except Exception` in JWT middleware swallows `OperationalError` | catch only token errors; 503 for DB errors |
| DEF-A3B-006 | Broker outage: create hangs > 90 s although committed | Major | synchronous `.delay()` after commit, no publish timeout | publish `on_commit` with bounded retry; e-mail best-effort |
| (observation) | Run set 1 (contended, superseded): p99 above the p95 limit in WL-1 run A and WL-5 run A. Run set 2 (quiet): no p99 above a limit; sub-linear scaling (5x users, 2.6x throughput) | - | dev server, per-request DB connections; set 1 additionally shared CPU | measure on gunicorn + persistent connections before release |
