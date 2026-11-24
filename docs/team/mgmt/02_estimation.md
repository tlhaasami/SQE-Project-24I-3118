# 02 Estimation: three-point (PERT) estimates vs actual effort

**Read this first (honesty caveats).**
1. The estimates below are a **reconstructed planning baseline** written on 2026-11-25 by the test-management step, in **human-equivalent hours** for one student doing the work by hand. No estimate was written before execution. They were not tuned to the actuals (which are about 14x smaller), but hindsight bias cannot be excluded.
2. The work was executed by **AI agents (Claude Code) in parallel**, not by hand. The actual effort is therefore AI-agent effort, which is not comparable 1:1 with human effort. The student's own effort for reviewing, re-running and understanding every artefact (`09_ai_use_record.md`, section 5) has **not been spent yet** and is not in the actuals.
3. The effort log (`docs/team/effort_log.csv`) was **reconstructed after the fact** by each agent from command, file and commit timestamps. Rows overlap (agents worked while background runs were going), so per-area sums can exceed the elapsed time. The test-management step clamped 9 rows that started before the agent existed or ended after its last action (notes in the CSV, see `08_test_completion_report.md` s.6). The authoritative elapsed time per area is the agent's first-to-last tool call in the Claude Code session transcript.

Data: `docs/team/mgmt/02_estimates.csv` (inputs), `docs/team/mgmt/generated_metrics.json` -> `effort` (computed by `python scripts/team/build_mgmt_artifacts.py`), `docs/team/effort_log.csv`.

## 1. Three-point estimates per area and task group (hours)

PERT expected value E = (O + 4M + P) / 6, standard deviation SD = (P - O) / 6.

| Area | Task group | O | M | P | E (PERT) | SD |
|---|---|---|---|---|---|---|
| Setup | Environment, baseline, scope, FR/BR verification | 6 | 10 | 20 | 11.0 | 2.3 |
| A1 | Static analysis (SonarQube) + CC hand calculation | 3 | 5 | 9 | 5.3 | 1.0 |
| A1 | White-box unit tests, coverage, MCC/MC-DC | 10 | 16 | 28 | 17.0 | 3.0 |
| A1 | Mutation testing + custom operators + survivor analysis | 5 | 8 | 14 | 8.5 | 1.5 |
| A1 | CI quality gate + fix / blocked PR scenarios | 4 | 7 | 14 | 7.7 | 1.7 |
| A2 | OpenAPI specification | 3 | 5 | 9 | 5.3 | 1.0 |
| A2 | EP/BVA generator + its tests | 5 | 8 | 14 | 8.5 | 1.5 |
| A2 | API and integration tests + runs | 10 | 16 | 26 | 16.7 | 2.7 |
| A2 | Regeneration demo, defects, report | 3 | 5 | 8 | 5.2 | 0.8 |
| A3a | Use case specification | 2 | 4 | 6 | 4.0 | 0.7 |
| A3a | Playwright automation of all flows | 8 | 12 | 20 | 12.7 | 2.0 |
| A3a | Usability / accessibility audits + fix + re-audit | 4 | 7 | 12 | 7.3 | 1.3 |
| A3b | Security (access matrix, ZAP, dependency audit) | 5 | 8 | 14 | 8.5 | 1.5 |
| A3b | Performance (k6, 4 runs) | 3 | 5 | 10 | 5.5 | 1.2 |
| A3b | Recovery tests | 3 | 6 | 10 | 6.2 | 1.2 |
| TM | Test management documents | 6 | 10 | 16 | 10.3 | 1.7 |
| **Total** | | **80** | **132** | **230** | **139.7** | **6.7** (sqrt of summed variances) |

Rationale for the most-likely values: the brief's required depth (100 % branch coverage + MCC, EP/BVA on every input, 16 automated flows, 4 load runs, before/after audits); the pessimistic values include the known environment risk R-16 (Windows + Docker, slow network).

## 2. Actual effort per area

| Area | PERT E (h) | Logged effort (effort_log, min) | Agent elapsed, first-to-last tool call (min) | Actual (h, elapsed) | Variance actual - E (h) | Actual / E |
|---|---|---|---|---|---|---|
| Setup | 11.0 | not logged (no rows) | 122 (21:10-23:11) | 2.0 | -9.0 | 18 % |
| A1 | 38.5 | 152 (9 rows) | 139 (23:12-01:31) | 2.3 | -36.2 | 6 % |
| A2 | 35.7 | 111 (9 rows) | 108 (23:12-01:01) | 1.8 | -33.9 | 5 % |
| A3a | 24.0 | 107 (8 rows) | 90 (23:12-00:42) | 1.5 | -22.5 | 6 % |
| A3b | 20.2 | 188 (11 rows) | 117 (23:12-01:10) | 2.0 | -18.2 | 10 % |
| TM | 10.3 | 31 (4 rows) | 31 (01:32-02:03) | 0.5 | -9.8 | 5 % |
| **Total** | **139.7** | | **607** | **10.1** | **-129.6** | **7 %** |

The four area agents ran **in parallel** (all started 23:12:56), so the calendar time for areas 1-3 was 23:12 to 01:31 = 139 min, while the agent minutes add up to 454.

Evidence: agent spans from the session transcript `~/.claude/projects/b--PersonalFolder-University-SQE-SQE-Project/0a602797-a879-495c-9bb8-1d4844b5903d/subagents/agent-*.jsonl` (timestamps converted to +05:00); logged minutes from `effort_log.csv` as aggregated in `generated_metrics.json`.

### Actual by task group (logged minutes, rows mapped by their task text)

| Area | Task group | Logged min | Effort-log rows |
|---|---|---|---|
| A1 | Static analysis | 30 | SonarQube 26.11 scans ... |
| A1 | Unit + MCC | 25 | read scope/source (7), white-box suite (18) |
| A1 | Mutation | 46 | mutmut before/after + custom + 73 survivors |
| A1 | CI gate + scenarios | 50 | workflow/scripts (17), scenarios (13), fix-PR verification (20) |
| A1 | Summary | 1 | Area 1 summary |
| A2 | Spec (incl. reading, probing) | 16 | 5 + 5 + 6 |
| A2 | Generator | 8 | generator + 56 tests |
| A2 | API tests + runs | 71 | tests (13), cleanup + run 2 (19), run 3 (22), clean run 4 (17) |
| A2 | Regeneration demo, defects, RCA | 16 | run 1 in parallel with demo and defects |
| A3a | Use cases + Playwright flows | 34 | 3 + 10 + 8 + 13 |
| A3a | Accessibility audits + fix | 28 | 11 + 17 |
| A3a | Defects, full runs x2, docs | 45 | 10 + 35 |
| A3b | Security | 73 | read (2), access suite (9), dependency audit (28), ZAP (34) |
| A3b | Performance | 31 | targets (3), isolated stack + script (15), k6 runs (13) |
| A3b | Recovery | 17 | test double + real outage |
| A3b | Defect reports + documents | 67 | 35 + 32 |

## 3. Variance explanation

* **Main cause: AI execution.** Reading code, writing tests and documents is done at machine speed by the agents; the estimate assumes a human doing it. This is why every area used 5-10 % of its PERT value. It is not evidence that the estimate was wrong for a human, and it must not be read as "the student needed 2 hours for area 1".
* **What did take real time** (tool time, independent of who drives): first image build ~1.5 h on a ~50-90 KB/s link (`README_TEAM.md`, part of the setup span); SonarQube image download (wait logged as 0 effort, `effort_log.csv`); mutmut 497 s + 557 s (+ fix-PR re-run); API suite 946 s per full run, 4 runs; e2e 826 s + 792 s; SonarQube scans 4-8 min each; isolated Postgres migrations ~13 min. These overlaps are why logged minutes exceed elapsed minutes in A1 and A3b.
* **Rework that a plan should have absorbed** (all real, see `07_weekly_progress_reports.md`): invalid mutation run (unmutated `/app` imported), discarded API run 3, a flaky race check split into deterministic + timing tests, 4 ZAP attempts, recovery attempt 1 that left the DB stopped, Lighthouse sign-in rework.
* **Not yet spent:** human verification, viva preparation, pushing to GitHub, real CI runs, creating GitHub issues. A realistic human-verification budget is part of the most-likely estimate's spirit but is outside the actuals; the student should log it in `effort_log.csv` (area `HUMAN`) when doing it.

**Lesson for estimation.** With AI assistance the human cost moves from *producing* artefacts to *checking and understanding* them; a future plan should estimate review/understanding effort per artefact (e.g. per test file, per defect) rather than authoring effort.
