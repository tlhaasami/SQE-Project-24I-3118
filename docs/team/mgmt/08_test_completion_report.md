# 08 Test completion report

| Item | Value |
|---|---|
| System | BottleCRM (Django-CRM) Leads, W1 create lead, W2 change status / convert; upstream `f63fe8cf`, baseline `95ab5a7` |
| Test window | 2026-11-24 20:46 to 2026-11-25 (+05:00), compressed, AI-assisted (`07_weekly_progress_reports.md`) |
| Builds tested | stack at `95ab5a7` + team scaffolding; a11y fix `36e7a6a` (UI :5190); perf app `4ffbf06`; final API run at `1b0e32b` (same test code as `7196fa9`) |
| Recommendation | **HOLD** (section 7) |

## 1. What was tested

| Level / activity | Executed | Result | Evidence |
|---|---|---|---|
| Static analysis | SonarQube 26.11 on the whole backend (69 904 ncloc) and the scope (734 ncloc); CC hand calculation of `validate_status` | scope gate OK; hand V(G) 4 = Sonar 4 | `results/area1_sonar_analysis.md`, `area1_cc_handcalc.md` |
| Unit / white-box | 247 cases (EP 84, BVA 14, decision table 75, state transition 32, MCC 33 + MC/DC 4) | 241 passed, 6 xfail (DEF-A1-001/002); 100 % stmt (239) and branch (100) | `results/area1_summary.md` |
| Mutation | mutmut 605 mutants + 17 custom BR operators | 98.51 %; 17/17; 9 survivors argued equivalent | `results/area1_mutation_analysis.md` |
| API & integration | 1181 tests (all 1041 generated EP/BVA cases, ST 30, DT 32, idempotency 9, auth 36, cross-workflow 7, weaknesses 23, reads 3; review-fix run 2026-11-25; before review fixes 863 tests, 725 of 958 generated) | 1129 passed, 52 strict xfail, 0 failed; 14/14 API coverage criteria | `results/area2_summary.md`, `area2_api_coverage_matrix.md` |
| Test-data generation | spec-driven generator, 56 unit tests; regeneration demo with 2 changed constraints | 30 cases changed, 12/12 predicted failures observed | `results/area2_regeneration_demo.md` |
| Use cases / e2e | 2 UCs x 8 flows = 16 Playwright flows + 2 usability + 3 axe + 2 defect repros, 2 full runs | 23/23 expected in both runs, 0 flaky | `results/area3a_summary.md` |
| Usability / accessibility | Lighthouse + axe on 3 key screens before/after; keyboard test | a11y 93/94/93 -> 100/100/100; axe 0 violations after | `results/area3a_a11y_compare.md` |
| Security | 12 access decisions, 5 session/header controls, ZAP passive (14 315 messages), pip-audit (95 pkgs), pnpm audit (419 pkgs) | 12/12 access; SC-04/SC-05 findings; 48 + 11 advisories | `results/area3b_summary.md` |
| Performance | k6 1 VU x2, 5 VUs x2 on `POST /api/leads/` | all 4 runs within limits | `results/area3b_raw/perf/perf_results.md` |
| Recovery | 5 test-double cases + 2 real outages (Postgres, Redis) | 6 pass, 1 strict xfail (DEF-A3B-004) | `results/area3b_raw/recovery/` |
| Traceability | all levels, 17 FR/BR | 17/17 covered, all at >= 2 levels | `05_traceability_matrix.md` |

## 2. What was not tested (and why)

| Not tested | Reason | Risk impact |
|---|---|---|
| Leads features outside W1/W2 (kanban, CSV import, public intake, interactions), other modules | out of scope (brief: two workflows in one module) | not assessed |
| Accessibility of screens other than create / detail / edit | brief requires the key screen of each use case | R-10 residual kept at Medium |
| Performance of W2 (status change / convert) and of the UI round trip | brief requires one operation; create chosen as the state-changing entry point | R-11 for W2 not measured |
| Production configuration (DEBUG off, gunicorn, HTTPS, Secure cookies) | only the documented dev deployment exists locally | perf and header results are dev-server results |
| Browsers other than Chromium | brief names Playwright with Chromium | |
| Google OAuth sign-in, e-mail delivery (Celery worker) | assumptions A3/A4 in the scope | |
| Business logic on Postgres at unit level | unit DB is SQLite (fast, upstream's test settings); varchar limits and RLS invisible there | covered at API/recovery level on Postgres (DEF-A2-001 was found there) |
| SonarQube job on the fix-PR branch | not run locally (`ci_scenarios/README.md`) | |
| **GitHub Actions runs, blocked PR, fix PR on GitHub** | **pending human step**: no remote, nothing pushed | R-17 Critical |
| **GitHub Issues** | **pending human step**: prepared (`github_issues.json`, `scripts/team/create_github_issues.sh`) | |

## 3. Deviations from the plan

1. **Compressed, AI-assisted execution** in one evening instead of a multi-week plan; the plan baseline and effort log were reconstructed (`02_estimation.md`).
2. **Accessibility "after" measured on a second dev server (:5190)** with the fix, because the shared stack's dev server did not hot-reload on the Windows bind mount and restarting it would have broken other areas' running tests. The stack (:5181) serves upstream code until restarted.
3. **Performance on an isolated stack** with its own DB but a shared host CPU (mutation testing was running, ~380-400 % CPU): explains the A/B spread (p95 441.7 vs 288.4 ms); p99 exceeded the p95 limit in WL-1 A and WL-5 A.
4. **Invalid runs repeated, not merged**: API run 3 discarded (two concurrent script copies), first custom-mutation run invalidated (`/app` shadowing), ZAP attempts 1-3 and recovery attempt 1 kept as labelled evidence only.
5. **Own OpenAPI spec instead of upstream's** (DEF-A2-013: upstream `schema.yml` and `/schema/` do not match the API).
6. Commit trailers name "Claude Opus 5.5" (the model that ran) although some briefs requested "Sonnet 5.5" (`area3a_summary.md` s.6).

## 4. Open defects at completion

30 open records (of 35; 3 fixed, 1 won't fix, 1 duplicate). Full list: `06_defect_log_and_triage.md` s.2.

| Severity | Open | Ids |
|---|---|---|
| Critical | 0 | |
| Major | 9 | DEF-A1-001 (R-01), DEF-A2-001 (R-06), DEF-A2-013 (R-14), DEF-A2-014 (R-05), DEF-A3B-001 (R-07), DEF-A3B-003 (R-13), DEF-A3B-004 (R-06), DEF-A3B-006 (R-06), DEF-A3B-007 (R-08) |
| Minor | 15 | DEF-A1-002, A1-003, A2-002, A2-003, A2-004, A2-005, A2-007, A2-009, A2-015, A2-017, A3A-004, A3B-002, A3B-005, A3B-008, A3B-009 |
| Trivial | 6 | DEF-A2-006, A2-008, A2-010, A2-011, A2-012, A2-016 |

## 5. Residual risk per risk

| Risk | Inherent | Residual | Why (evidence) |
|---|---|---|---|
| R-01 Conversion done wrongly | 20 Critical | 15 High | DEF-A1-001 open (fix ready, not merged); everything else in BR-03 passes at 4 levels |
| R-02 Access-control leak | 15 High | 5 Medium | MCC 16/16, DT-1 24/24, access 12/12, RLS on; 0 surviving mutants in `access.py` |
| R-03 Invalid data accepted | 12 High | 6 Medium | limits correct; 6 Minor/Trivial weaknesses open |
| R-04 Duplicate leads | 12 High | 4 Low | 6 concurrent creates -> 1 lead; no duplicate in recovery retries |
| R-05 HTTP 500 on malformed input | 12 High | 12 High | DEF-A2-014 open |
| R-06 Partial write / outage | 15 High | 15 High | DEF-A2-001, DEF-A3B-004, DEF-A3B-006 open; conversion path recovers correctly (3/3) |
| R-07 Security misconfiguration | 12 High | 12 High | DEF-A3B-001, DEF-A3B-002 open |
| R-08 Vulnerable dependencies | 12 High | 12 High | 5 High npm advisories (patches exist) |
| R-09 Auth / session | 9 Medium | 6 Medium | no unauthenticated access; DEF-A2-002, DEF-A3B-009 Minor |
| R-10 Accessibility | 12 High | 6 Medium | 3 screens fixed and verified; others not audited |
| R-11 Performance | 6 Medium | 3 Low | all 4 runs within limits (dev server caveat) |
| R-12 API contract | 8 Medium | 8 Medium | documented in the spec; 3 Minor/Trivial open |
| R-13 Data disclosure | 12 High | 16 Critical | GA snippet confirmed on every page (DEF-A3B-003) |
| R-14 Test basis (project) | 12 High | 6 Medium | basis verified against the API, own spec |
| R-15 Solo / compressed (project) | 20 Critical | 15 High | until the student has verified and rehearsed every artefact |
| R-16 Environment (project) | 15 High | 6 Medium | worked around, documented |
| R-17 CI not proven (project) | 16 Critical | 16 Critical | not run on GitHub (H1, H3); the team-suites stack-start gap was closed and dry-run locally on 2026-11-25 (s.8 H2) |
| R-18 Flaky evidence (project) | 9 Medium | 6 Medium | final runs stable, 0 flaky |

## 6. Inconsistencies found and corrected by test management

| # | Finding | Correction |
|---|---|---|
| 1 | `README_TEAM.md` listed the OpenAPI schema at `/api/schema/`; the running API answers 404 there. `/schema/` is the real path and needs a JWT (403 anonymous, 200 with token; checked 2026-11-25) | README fixed (also Redoc path `/api/schema/redoc/`) |
| 2 | 9 effort-log rows started before the agent was created (23:12:56 per transcript: A2 23:00 and 23:12, A3a 23:08, A3B 23:10) or ended after its last action/commit (A1 01:35 and 01:45 > 01:31; A3B 01:15 and 01:30 > 01:10; A2 01:02 > 01:01) | clamped to the transcript window, minutes reduced where the window was shorter, original values kept in the notes column |
| 3 | DEF-A3A-005 and DEF-A3B-003 describe the same Google Analytics snippet | DEF-A3A-005 closed as duplicate (status field), DEF-A3B-003 marked master |
| 4 | Defect records had text-only "linked risk" placeholders | replaced with register ids in all 35 records |
| 5 | `area1_summary.md` s.6 says no `scripts/team/ci_*.sh` existed; `scripts/team/ci_api.sh` (Area 2, commit `397649f` 23:56) does exist and would run in the `team-suites` job | sentence corrected in `area1_summary.md` |
| 6 | `area3a_summary.md` lists DEF-A3A-005 as "Open (handed to Area 3b)" | left as written by Area 3a (true at the time); the consolidated log is authoritative |

## 7. Release recommendation: HOLD

| Release criterion | Target | Actual | Result |
|---|---|---|---|
| RC-1 Functional integrity: open Critical/Major defects on the W1/W2 rule and write path (R-01, R-05, R-06) | 0 | 5 (DEF-A1-001, DEF-A2-014, DEF-A2-001, DEF-A3B-004, DEF-A3B-006) | **NOT MET** |
| RC-2 Performance: `POST /api/leads/` p95, failures, all 4 runs | <= 500 ms (1 VU), <= 1000 ms (5 VUs), < 1 % | 441.7 ms max (1 VU), 793.2 ms max (5 VUs), 0 % | **MET** |
| RC-3 Security: High advisories in runtime deps + valid Medium+ ZAP alert types | 0 and 0 | 5 and 4 | **NOT MET** |

**Justification.** Coverage and test depth are complete (17/17 requirements, 100 % branch coverage, 98.51 % mutation score, 0 unexpected failures), so the hold is not caused by missing testing: it is caused by what the tests found. Two of the three release criteria fail on measured evidence. A user can irreversibly convert a lead with a request that says "not converted" (DEF-A1-001, R-01, the highest product risk); a failed create leaves a partial lead that cannot be completed by retrying (DEF-A3B-004/006); a malformed body crashes the endpoint (DEF-A2-014); and the UI server runs a framework version with High advisories. Performance is not a reason to hold.

**Conditions for a release (re-test plan).** (1) Merge the prepared DEF-A1-001 fix PR (expected: unit + mutation gates green, already verified locally). (2) Make create/update atomic with `on_commit` side effects (DEF-A3B-004, DEF-A3B-006, DEF-A2-001) and add the body type guard (DEF-A2-014); the strict xfails will XPASS and must become normal tests. (3) Upgrade `@sveltejs/kit` >= 3.1.1, `@sveltejs/adapter-node` >= 6.0.1, axios/follow-redirects >= 1.16.2 and add CSP / X-Frame-Options / nosniff in the SvelteKit `handle` hook (DEF-A3B-007, DEF-A3B-001); remove or make the GA snippet opt-in (DEF-A3B-003). (4) Re-run `run_api_tests.sh`, `run_e2e.sh`, `run_security.sh`, `run_recovery.sh`, and the PR quality gate on GitHub. Release when RC-1 = 0 and RC-3 = 0 with RC-2 still met. Until then a **conditional internal demo** on synthetic data is acceptable; production use is not.

## 8. Pending human steps (not done; do not claim them as done)

| # | Step | Why it matters |
|---|---|---|
| H1 | Create the public GitHub repository, add it as `origin`, push `main` and the two `ci-scenario/*` branches; put the public link in the PDF | brief s.6; CI and issues depend on it |
| H2 | ~~Close the CI gap in the `team-suites` job~~ **Done 2026-11-25 (packaging)**: `scripts/team/ci_api.sh` now starts `db redis backend` itself (compose project `sqe-ci`), fails after a 600 s health timeout, seeds, and runs the full API suite; dry-run from a clean worktree passed (836 passed, 27 xfailed, 0 failed; `docs/team/ci_scenarios/README.md` s.4). Still to prove on GitHub (H3) | R-17 |
| H3 | Configure branch protection (`merge-gate` required, no bypass) and the `production` environment; run the fix PR (step 1 red, step 2 green) and the blocked PR; record run URLs and screenshots in `ci_scenarios/README.md` s.3 | EC-12, rubric "correctly blocked pull request" |
| H4 | Run `bash scripts/team/create_github_issues.sh` (after `gh auth login`); paste `github_issue_urls.tsv` into the PDF; close DEF-A1-001 after the fix PR merges | brief s.2 "Defects: GitHub Issues" |
| H5 | Verify every artefact and rehearse the viva (`09_ai_use_record.md` s.5, `10_viva_prep.md`); log that effort in `effort_log.csv` (area `HUMAN`) | brief s.7; R-15 |
| H6 | ~~Restart the stack frontend~~ **Done 2026-11-25 (packaging)**: only the `frontend` service was recreated; :5181 now serves the a11y fix, axe 0 violations on 3/3 screens, `<main>` present (`results/area3a_axe_after_frontend_restart_5181/`) | deviation 2 |
