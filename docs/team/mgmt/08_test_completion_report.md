# 08 Test completion report

| Item | Value |
|---|---|
| System | BottleCRM (Django-CRM) Leads, W1 create lead, W2 change status / convert; upstream `f63fe8cf`, baseline `95ab5a7` |
| Test window | 2026-11-24 20:46 to 2026-11-25 (+05:00), compressed, AI-assisted (`07_weekly_progress_reports.md`) |
| Builds tested | stack at `95ab5a7` + team scaffolding; a11y fix `36e7a6a` (UI :5190, then :5181 after the frontend restart); perf run set 1 app `4ffbf06`, run set 2 (quiet machine) 2026-11-25 05:10-05:18; final API runs at `f6a7ec0` (+ conftest guard), unit/mutation review runs up to `016a43a` |
| Recommendation | **HOLD** (section 7) |

## 1. What was tested

| Level / activity | Executed | Result | Evidence |
|---|---|---|---|
| Static analysis | SonarQube 26.11 on the whole backend (69 904 ncloc: 18 bugs, 160 vulnerabilities, reliability C, security D, maintainability A, coverage 31.6 %, gate OK) and the scope (8 files, 1 685 ncloc: 0 bugs, 0 vulnerabilities, 0 hotspots, ratings A, coverage 76.4 %, gate OK); CC hand calculations of `validate_status` and `LeadDetailView.patch` | hand V(G) 4 = Sonar 4; `patch` hand 23 vs Sonar 22 (the `except` edge, explained) | `results/area1_sonar_analysis.md`, `area1_cc_handcalc.md` |
| Unit / white-box | 440 cases (before the review fixes 247), incl. the W1/W2 view tests (56) and the MCC/MC-DC of P and V on the request path (96) | 433 passed, 7 strict xfail (DEF-A1-001 x4, DEF-A1-002 x2, DEF-A1-004 x1); 100 % statement (489) and branch (202) on the 8-file scope | `results/area1_summary.md`, `area1_review_fixes.md` |
| Mutation | mutmut on the new scope (1506 checked mutants) + 17 targeted mutants + 5 parametric rule operators (109 mutants) | mutmut 98.47 % (1483/1506, 23 survivors argued equivalent); targeted 17/17; operators 99.08 % (108/109); gate PASS | `results/area1_mutation_analysis.md` s.6 |
| API & integration | 1181 tests (all 1041 generated EP/BVA cases, ST 30, DT 32, idempotency 9, auth 36, cross-workflow 7, weaknesses 23, reads 3; review-fix run 2026-11-25; before review fixes 863 tests, 725 of 958 generated) | 1129 passed, 52 strict xfail, 0 failed; 14/14 API coverage criteria | `results/area2_summary.md`, `area2_api_coverage_matrix.md` |
| Test-data generation | spec-driven generator (incl. `is_converted` and `custom_fields` classes), 60 unit tests; regeneration demo with 2 changed constraints | 30 of 1041 cases changed, 12/12 predicted failures observed | `results/area2_regeneration_demo.md` |
| Use cases / e2e | 2 UCs x 8 flows = 16 Playwright flows + 2 usability + 3 axe + 2 defect repros, 2 full runs | 23/23 expected in both runs, 0 flaky | `results/area3a_summary.md` |
| Usability / accessibility | Lighthouse + axe on 3 key screens before/after (after on :5190 and like-for-like on :5181); keyboard test | a11y 93/94/93 -> 100/100/100; axe 0 violations after | `results/area3a_a11y_compare_5181_like_for_like.md` |
| Security | 12 access checks (10 role decisions + 2 anonymous), 5 session/header controls, ZAP passive (14 315 messages), pip-audit (95 pkgs), pnpm audit (419 pkgs) | 12/12 PASS: 5 allowed, 6 denied, 1 mixed; SC-04/SC-05 findings; 48 + 11 advisories | `results/area3b_summary.md` |
| Performance | k6 1 VU x2, 5 VUs x2 on `POST /api/leads/`; repeated on a quiet machine (run set 2) | run set 2: p95 163.8 / 175.4 ms (limit 500), 327.8 / 328.0 ms (limit 1000), 0 % failures; run set 1 (contended, superseded) also within limits | `results/area3b_raw/perf_rerun/perf_results.md`, `area3b_perf_rerun_note.md` |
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
| SonarQube job and mutation gate on the fix-PR branch with the new scope | not run (the unit gate was re-verified on the new scope; old-scope mutation evidence in `fix_pr/mutation_evidence/`) | |
| A real PostgreSQL concurrency test of the conversion lock / lost update | unit tests pin the decisions deterministically; an integration-level test remains open | R-01 |
| **GitHub Actions runs, blocked PR, fix PR on GitHub** | **done 2026-11-29** (https://github.com/tlhaasami/SQE-Project-24I-3118): fix PR #36 RED -> GREEN and merged, blocked PR #21 RED and refused by branch protection; one first-run portability fix (`ci_scenarios/README.md` s.3, s.6) | R-17 residual 4 Low |
| **GitHub Issues** | **done 2026-11-29**: 37 issues (https://github.com/tlhaasami/SQE-Project-24I-3118/issues), labels severity / priority / status / category / area / risk; fixed / duplicate / won't-fix records closed with a triage comment; DEF-A1-001 (#1) closed by PR #36 (`mgmt/github_issue_urls.tsv`) | |

## 3. Deviations from the plan

1. **Compressed, AI-assisted execution** in one evening instead of a multi-week plan; the plan baseline and effort log were reconstructed (`02_estimation.md`).
2. **Accessibility "after" measured on a second dev server (:5190)** with the fix, because the shared stack's dev server did not hot-reload on the Windows bind mount and restarting it would have broken other areas' running tests. The stack (:5181) serves upstream code until restarted.
3. **Performance run set 1 was contended**: isolated stack with its own DB but a shared host CPU (a mutation container at ~376-396 % CPU): A/B spread 441.7 vs 288.4 ms, p99 above the p95 limit in two runs. This violated suspension criterion S4; after the teacher reviews the 4 runs were **repeated on a quiet machine** (run set 2, A/B spread 11.6 ms and 0.2 ms), which is the result of record; set 1 is kept, labelled superseded.
4. **Invalid runs repeated, not merged**: API run 3 discarded (two concurrent script copies), first custom-mutation run invalidated (`/app` shadowing), ZAP attempts 1-3 and recovery attempt 1 kept as labelled evidence only.
5. **Own OpenAPI spec instead of upstream's** (DEF-A2-013: upstream `schema.yml` and `/schema/` do not match the API).
6. Commit trailers do not reliably name the model that ran: 43 of 56 commits carry `Co-Authored-By: Claude Sonnet 5.5` (the trailer the harness reminder prescribed), 13 carry `Claude Opus 5.5`, while most agents ran on Claude Opus 5.5 (`09_ai_use_record.md` s.1).
7. **Unplanned review round**: three teacher-agent reviews (lenient 111/120, moderate about 91/120, strict about 76/120) led to fixes in unit scope, MCC, mutation, CI, API generation, accessibility, access counts and performance (`results/area1_review_fixes.md`, `area2_review_fixes.md`, `area3b_perf_rerun_note.md`); two new defects were found (DEF-A1-004, DEF-A2-018).
8. **Retrospective management documents**: plan, estimates, risk register, exit criteria and progress reports were written after execution and are labelled as such.

## 4. Open defects at completion

32 open records (of 37; 3 fixed, 1 won't fix, 1 duplicate). Full list: `06_defect_log_and_triage.md` s.2.

| Severity | Open | Ids |
|---|---|---|
| Critical | 0 | |
| Major | 10 | DEF-A1-001 (R-01), DEF-A1-004 (R-01), DEF-A2-001 (R-06), DEF-A2-013 (R-14), DEF-A2-014 (R-05), DEF-A3B-001 (R-07), DEF-A3B-003 (R-13), DEF-A3B-004 (R-06), DEF-A3B-006 (R-06), DEF-A3B-007 (R-08) |
| Minor | 16 | DEF-A1-002, A1-003, A2-002, A2-003, A2-004, A2-005, A2-007, A2-009, A2-015, A2-017, A2-018, A3A-004, A3B-002, A3B-005, A3B-008, A3B-009 |
| Trivial | 6 | DEF-A2-006, A2-008, A2-010, A2-011, A2-012, A2-016 |

## 5. Residual risk per risk

| Risk | Inherent | Residual | Why (evidence) |
|---|---|---|---|
| R-01 Conversion done wrongly | 20 Critical | 20 Critical | DEF-A1-001 fixed and closed 2026-11-29 (PR #36: text and invalid values no longer convert) and DEF-A1-004 open (PUT converts without e-mail/Contact); everything else in BR-03 passes at 4 levels |
| R-02 Access-control leak | 15 High | 5 Medium | MCC of V 32 rows x PATCH/DELETE, DT-1 24/24, access 12/12, RLS on, OP-AUTH 39/39 killed; gap: no ADMIN denial in the access matrix (EC-5 Partly) |
| R-03 Invalid data accepted | 12 High | 6 Medium | limits correct; 7 Minor/Trivial weaknesses open (incl. DEF-A2-018) |
| R-04 Duplicate leads | 12 High | 4 Low | 6 concurrent creates -> 1 lead; no duplicate in recovery retries |
| R-05 HTTP 500 on malformed input | 12 High | 12 High | DEF-A2-014 open |
| R-06 Partial write / outage | 15 High | 15 High | DEF-A2-001, DEF-A3B-004, DEF-A3B-006 open; conversion path recovers correctly (3/3) |
| R-07 Security misconfiguration | 12 High | 12 High | DEF-A3B-001, DEF-A3B-002 open |
| R-08 Vulnerable dependencies | 12 High | 12 High | 5 High npm advisories (patches exist) |
| R-09 Auth / session | 9 Medium | 6 Medium | no unauthenticated access; DEF-A2-002, DEF-A3B-009 Minor |
| R-10 Accessibility | 12 High | 6 Medium | 3 screens fixed and verified; others not audited |
| R-11 Performance | 6 Medium | 3 Low | run set 2 (quiet): max p95 175.4 / 328.0 ms vs 500 / 1000; dev server caveat |
| R-12 API contract | 8 Medium | 8 Medium | documented in the spec; 3 Minor/Trivial open |
| R-13 Data disclosure | 12 High | 16 Critical | GA snippet confirmed on every page (DEF-A3B-003) |
| R-14 Test basis (project) | 12 High | 6 Medium | basis verified against the API, own spec |
| R-15 Solo / compressed (project) | 20 Critical | 15 High | until the student has verified and rehearsed every artefact |
| R-16 Environment (project) | 15 High | 6 Medium | worked around, documented; contended perf runs repeated |
| R-17 CI not proven (project) | 16 Critical | 4 Low | proven on GitHub 2026-11-29: first run found one portability defect (fixed), fix PR red -> green, blocked PR refused (`ci_scenarios/README.md` s.3, s.6) |
| R-18 Flaky evidence (project) | 9 Medium | 6 Medium | final runs stable, 0 flaky; two identical full API runs |

## 6. Inconsistencies found and corrected by test management

| # | Finding | Correction |
|---|---|---|
| 1 | `README_TEAM.md` listed the OpenAPI schema at `/api/schema/`; the running API answers 404 there. `/schema/` is the real path and needs a JWT (403 anonymous, 200 with token; checked 2026-11-25) | README fixed (also Redoc path `/api/schema/redoc/`) |
| 2 | 9 effort-log rows started before the agent was created (23:12:56 per transcript: A2 23:00 and 23:12, A3a 23:08, A3B 23:10) or ended after its last action/commit (A1 01:35 and 01:45 > 01:31; A3B 01:15 and 01:30 > 01:10; A2 01:02 > 01:01) | clamped to the transcript window, minutes reduced where the window was shorter, original values kept in the notes column |
| 3 | DEF-A3A-005 and DEF-A3B-003 describe the same Google Analytics snippet | DEF-A3A-005 closed as duplicate (status field), DEF-A3B-003 marked master |
| 4 | Defect records had text-only "linked risk" placeholders | replaced with register ids in all 35 records of that time (the 2 later records carry ids from the start) |
| 7 | (final pass) `build_mgmt_artifacts.py` crashed on DEF-A1-004 (no Pareto category) and stripped every `*` from titles (DEF-A3B-002 lost "Origin: *") | category added (business rule / state), titles keep a literal `*`; all generated files rebuilt |
| 8 | (final pass) the traceability build still read perf run set 1 | now reads run set 2 (`area3b_raw/perf_rerun/`) |
| 9 | (final pass) stale counts in mgmt documents (35 records, 247 unit tests, 98.51 %, 734 ncloc, p95 441.7 ms, open Majors 9, "set before the tests") | regenerated or rewritten from the current result files; consistency check `scripts/team/check_report_consistency.py` |
| 5 | `area1_summary.md` s.6 says no `scripts/team/ci_*.sh` existed; `scripts/team/ci_api.sh` (Area 2, commit `397649f` 23:56) does exist and would run in the `team-suites` job | sentence corrected in `area1_summary.md` |
| 6 | `area3a_summary.md` lists DEF-A3A-005 as "Open (handed to Area 3b)" | left as written by Area 3a (true at the time); the consolidated log is authoritative |

## 7. Release recommendation: HOLD

| Release criterion | Target | Actual | Result |
|---|---|---|---|
| RC-1 Functional integrity: open Critical/Major defects on the W1/W2 rule and write path (R-01, R-05, R-06) | 0 | 5 (DEF-A1-001 closed 2026-11-29; DEF-A1-004, DEF-A2-001, DEF-A2-014, DEF-A3B-004, DEF-A3B-006) | **NOT MET** |
| RC-2 Performance: `POST /api/leads/` p95, failures, all 4 runs (run set 2, quiet machine) | <= 500 ms (1 VU), <= 1000 ms (5 VUs), < 1 % | 175.4 ms max (1 VU), 328.0 ms max (5 VUs), 0 % | **MET** |
| RC-3 Security: High advisories in runtime deps + valid Medium+ ZAP alert types | 0 and 0 | 5 and 4 | **NOT MET** |

**Justification.** Coverage and test depth are complete (17/17 requirements, 100 % statement and branch coverage on the 8-file scope, mutmut 98.47 %, 0 unexpected failures), so the hold is not caused by missing testing: it is caused by what the tests found. Two of the three release criteria fail on measured evidence. A user can irreversibly convert a lead with a request that says "not converted", from a form or a JSON client (DEF-A1-001, R-01, the highest product risk), and a PUT can convert a lead without the e-mail the rule requires (DEF-A1-004); a failed create leaves a partial lead that cannot be completed by retrying (DEF-A3B-004/006); a malformed body crashes the endpoint (DEF-A2-014); and the UI server runs a framework version with High advisories. Performance is not a reason to hold.

**Conditions for a release (re-test plan).** (1) ~~Merge the DEF-A1-001 fix PR~~ done 2026-11-29 (PR #36, all gates green); apply the PATCH after-save e-mail check to PUT (DEF-A1-004). (2) Make create/update atomic with `on_commit` side effects (DEF-A3B-004, DEF-A3B-006, DEF-A2-001) and add the body type guard (DEF-A2-014); the strict xfails will XPASS and must become normal tests. (3) Upgrade `@sveltejs/kit` >= 3.1.1, `@sveltejs/adapter-node` >= 6.0.1, axios/follow-redirects >= 1.16.2 and add CSP / X-Frame-Options / nosniff in the SvelteKit `handle` hook (DEF-A3B-007, DEF-A3B-001); remove or make the GA snippet opt-in (DEF-A3B-003). (4) Re-run `run_api_tests.sh`, `run_e2e.sh`, `run_security.sh`, `run_recovery.sh`, and the PR quality gate on GitHub. Release when RC-1 = 0 and RC-3 = 0 with RC-2 still met. Until then a **conditional internal demo** on synthetic data is acceptable; production use is not.

## 8. Pending human steps (not done; do not claim them as done)

| # | Step | Why it matters |
|---|---|---|
| H1 | ~~Create the public GitHub repository, push, link in the PDF~~ **Done 2026-11-29**: https://github.com/tlhaasami/SQE-Project-24I-3118 (main + scenario branches) | brief s.6 |
| H2 | ~~Close the CI gap in the `team-suites` job~~ **Done 2026-11-25**: `ci_api.sh` starts its own stack (packaging; dry run 836 passed, 27 xfailed, 0 failed), and the review fixes added `ci_e2e.sh`, `ci_security.sh`, `ci_recovery.sh` as a matrix with a REQUIRED list (dry runs: 23, 14 and 4 + 1 xfail passed; `ci_scenarios/review_dryrun/`). Still to prove on GitHub (H3) | R-17 |
| H3 | ~~Branch protection, `production` environment, fix PR and blocked PR~~ **Done 2026-11-29**: `merge-gate` required (strict, enforced for admins, no force push / deletion; `ci_scenarios/branch_protection.json`); fix PR #36 red -> green -> merged; blocked PR #21 red, merge refused; run URLs in `ci_scenarios/README.md` s.3. Screenshots: not taken (the run URLs and saved logs are the evidence) | EC-12 met |
| H4 | ~~Create the GitHub Issues~~ **Done 2026-11-29**: 37 issues, `mgmt/github_issue_urls.tsv`; DEF-A1-001 closed by the merged PR | brief s.2 |
| H5 | Verify every artefact and rehearse the viva (`09_ai_use_record.md` s.5 and the "Student actions before submission" table, `10_viva_prep.md`); log that effort in `effort_log.csv` (area `HUMAN`) | brief s.7; R-15 |
| H7 | ~~Written instructor approval for a solo submission~~ **Done 2026-11-29: the instructor approved the solo submission** (reported by the student); still open: registration row in the Section B sheet (student) | brief s.6, rubric "registered repository" |
| H6 | ~~Restart the stack frontend~~ **Done 2026-11-25 (packaging)**: only the `frontend` service was recreated; :5181 now serves the a11y fix, axe 0 violations on 3/3 screens, `<main>` present (`results/area3a_axe_after_frontend_restart_5181/`) | deviation 2 |
