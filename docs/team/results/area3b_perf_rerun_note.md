# Area 3b - why the performance runs were repeated

**Short version:** the first k6 runs (run set 1, 2026-11-25 00:26-00:36 +0500) were contaminated by CPU contention from other jobs of this project. They were repeated on a quiet machine (run set 2, 05:10-05:18 +0500). Run set 1 is kept unchanged and labelled **run set 1 (contended, superseded)**; run set 2 is the result of record.

## What was wrong with run set 1

The `docker stats` snapshots taken before each run (`area3b_raw/perf/<run>_docker_stats_before.txt`) show a mutation-testing container at ~376-396 % CPU during runs A of both workloads and wl1_runB, an unrelated CI container at 28-144 % and the shared team backend at 86-136 %. The isolated compose project `area3b` separated the database and application process but not the host CPU. The result was a large run-to-run spread for identical code and data (WL-1 p95 441.7 vs 288.4 ms, spread 153 ms; WL-5 793.2 vs 649.8 ms, spread 143 ms) and a p99 above the p95 limit in two runs. The numbers therefore measured the machine's load as much as the system. This was already admitted as a caveat in `area3b_performance.md`; the teachers' feedback made clear that a caveat is not enough.

## What was done

1. Checked `docker ps -a` and host CPU. No project container was running (`area1-sonarqube` had already exited; no mutmut, sqe-ci or recov containers existed), so nothing had to be stopped. Other containers (the Supabase `qh-erp` stack and the main team stack `repo-*`) were left running and untouched; their CPU was recorded (`area3b_raw/perf_rerun/preflight_quiet_check.txt`, `<run>_docker_stats_before/after.txt`). The main stack's lifecycle was not touched; `reset_db.sh` was not run.
2. Limits were not changed: `area3b_perf_targets.md` (committed in `f612b3e` before any run) is referenced as is.
3. Ran `scripts/team/run_perf.sh` (same k6 script, k6 1.4.2, ramp 10 s + 70 s steady, same order wl1 A, wl5 A, wl1 B, wl5 B, same 3 seed leads, same image) with nothing else heavy started. Only change to the script: the output folder can be set with `PERF_OUT` (here `area3b_raw/perf_rerun/`), and it additionally records host CPU % before and every 15 s during each run and `docker stats` after each run.
4. Raw outputs go to `area3b_raw/perf_rerun/`; run set 1 raw files were not edited.

## Outcome

| Workload | Run set 1 p95 A / B (ms) | Run set 2 p95 A / B (ms) | Limit |
|---|---|---|---|
| WL-1 (1 VU) | 441.7 / 288.4 | 163.8 / 175.4 | 500 |
| WL-5 (5 VUs) | 793.2 / 649.8 | 327.8 / 328.0 | 1000 |

Both limits are met in both sets; on the quiet machine with a wide margin and an A/B spread of 11.6 ms and 0.2 ms. Details, environment note (what still ran: idle main stack, unrelated qh-erp containers, 31-44 % host background CPU before the WL-1 runs) and interpretation: `area3b_performance.md` sections 3-4 and `area3b_summary.md` section E.
