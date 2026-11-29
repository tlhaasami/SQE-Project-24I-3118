# 07 Progress reports against the plan (per period) and GQM metrics

> **Retrospective document.** These period reports were written on 2026-11-25 after execution (first commit `688a4c3`), from the commit history, the session transcript and `effort_log.csv`, and extended after the review round. They are not contemporaneous weekly reports. Section "Remaining-work weekly log" at the end is the forward-looking, dated log for the work still open; it is empty (**n/a - project submitted 2026-11-29; viva preparation by the student**) until the student fills it.

**Honest framing.** The brief asks for weekly reports. This project was **not executed over weeks**: all test work happened in one compressed window on 2026-11-24/25 (session start 20:46, last area commit 01:31, +05:00), driven by AI workstreams running in parallel. Weekly reports would have to be invented, so the reports below are **per execution period**, derived from the commit history (`git log --date=iso`), the Claude Code session transcript (agent first/last tool calls) and `docs/team/effort_log.csv`. "Planned" = the scope given in the workstream briefs (`prompts/`) and the reconstructed baseline in `01_test_plan.md` s.6.

| Period | Window (+05:00) | Commits | Focus |
|---|---|---|---|
| P0 | 2026-11-24 20:46-21:10 | 1 (`95ab5a7`) | choose an unregistered repository, baseline |
| P1 | 21:10-23:12 | 4 (`009bad3`..`20ef4ac`) | environment, scope, FR/BR verification |
| P2 | 23:12-00:10 | 17 (`f612b3e`..`36e7a6a`) | build all four test areas in parallel, first runs |
| P3 | 00:10-01:31 | 16 (`145a321`..`7a0ef7f`) | final runs, analysis, CI scenarios, SonarQube, documents |
| P4 | 01:32-02:01 | 2 (`688a4c3`, `cff515b`) | test management consolidation (this folder) |
| P5 | 02:01-02:40 | 7 (`9c0ac49`..`e60e5ea`) | packaging: CI stack-start fix + dry run, tool versions, PDF and zip |
| P6 | 02:40-05:20 | 9 (`82f2c06`..`ec6b041`) | three teacher-agent reviews (read-only), then review fixes (Area 1, Area 2/3a/3b) and the quiet-machine perf re-run |
| P7 | 05:20-end | this pass | final documentation and packaging pass (regenerated metrics, PDF, zip) |

## P0 + P1 report (20:46-23:12): setup and scope

| | Planned | Actual |
|---|---|---|
| Deliverables | registered-free repository, baseline, running stack, seed/reset, FR/BR with test basis | Django-CRM chosen after reading the registration sheet; baseline `95ab5a7` (upstream `f63fe8cf`, `mobile/` pruned); stack up; `seed_team_data.sh`, `reset_db.sh`; 13 FR + 4 BR + 2 roles; 52 rule checks against the live API, 0 FAIL (`evidence/api_rule_verification.md`); UI probe with screenshots |
| Effort | PERT 11.0 h (setup) | 122 min agent elapsed (21:10-23:11), of which ~1.5 h was the first image build |
| Deviations | none planned | first `docker compose up --build` failed (pnpm fetch timeout on a slow link); backend container crashed on CRLF `entrypoint.sh`; no password login (magic link only) |
| Control actions | | pnpm `fetchTimeout`/`fetchRetries` (install only); `.gitattributes *.sh eol=lf` (`c745cf1`); tokens minted with the upstream helper + real magic-link script; doc-vs-code discrepancy (403 vs 404) recorded with "code wins, verified" |
| Entry criteria | E1-E6 | all met at 23:11 (`01_test_plan.md` s.7) |

## P2 report (23:12-00:10): parallel build of the test areas

| | Planned | Actual |
|---|---|---|
| A1 | unit suite to 100 % stmt+branch, MCC/MC-DC, CI workflow, mutation setup | 100 % reached (`b65a78e`); DEF-A1-001..003 found; MCC tables (`d3d0bb0`); workflow + Sonar/mutmut tooling (`7740dae`); CI scenarios (`11748db`) |
| A2 | spec, generator, API suite | `openapi/leads_api.yaml` + generator + suite (`e7206e9`); run 1: 862 tests, 836 passed, 26 xfailed; DEF-A2-001..017 + RCA (`397649f`) |
| A3a | use cases, Playwright flows, usability, before audits | UC-01 flows 8/8 (`d24dc2d`), UC-02 + USAB + before audits (`588ff71`), a11y fix (`36e7a6a`) |
| A3b | perf targets before runs, access matrix, recovery, dependency audit | targets committed first (`f612b3e` 23:22); access 12/12 first run; recovery tests + DEF-A3B-004..006 (`dd1206c`); audit raw + DEF-A3B-007/008 (`690ac23`) |
| Deviations | | mutation custom run reported false survivors (image's `/app` backend imported instead of the mutant); recovery attempt 1 failed on the real 403 and left Postgres stopped; frontend dev server did not hot-reload on the Windows bind mount; Lighthouse cookie sign-in landed on `/login`; slow image pulls (SonarQube, k6, ZAP) |
| Control actions (real) | | mutation runs **invalidated and re-run** with `--tmpfs /app`; recovery tests rewritten with `finally` + invariant assertions; **second dev server on :5190** to verify the a11y fix without restarting the shared stack; cookies via CDP for Lighthouse; work reordered while images downloaded (waits logged with 0 effort); performance moved to an **isolated stack** (`area3b`) so measurements do not touch the shared DB |

## P3 report (00:10-01:31): final runs, analysis, documents

| | Planned | Actual |
|---|---|---|
| A1 | mutation analysis, Sonar, CC comparison, gate thresholds | mutation 87.93 % -> 98.51 % (64 killable survivors killed, `1d3e796`, `f929f44`); fix-PR verified on main incl. mutation 98.52 % (`cc476e2`); actionlint 0 errors (`a1da584`); SonarQube 26.11 gate OK, CC hand 4 = Sonar 4 (`930486d`) |
| A2 | final clean run, coverage matrix, regeneration demo | run 2 had 1 strict XPASS (race check) -> split into deterministic + timing tests (`7196fa9`); run 3 **discarded** (two script copies wrote the same files); clean run 4: 863 tests, 836 passed, 27 xfailed, 0 failed, 946 s (`9dd221f`); regeneration 12/12 predicted failures |
| A3a | full e2e runs before/after, findings | `run_e2e.sh` x2: 23/23 expected each (826 s, 792 s), 0 flaky; Lighthouse a11y 93/94/93 -> 100/100/100; axe 0 violations after |
| A3b | k6 x4, ZAP passive, reports | 4 k6 runs all within limits (`f2e5944`); ZAP passive run 4 used as evidence (attempts 1-3 kept); security/perf reports (`8d70858`, `881d32d`) |
| Deviations | | 8 leftover API test leads found in the shared DB; DEF-A3A-005 (GA beacons) found by 3a but belongs to security |
| Control actions (real) | | leftover leads removed and a **teardown safety net** added (`9a87139`); **defect handoff** DEF-A3A-005 -> Area 3b (logged there as DEF-A3B-003; closed as duplicate in P4); ZAP started with `-silent` after a start-up hang; host CPU contention recorded as a caveat on the perf results |

## P4 report (01:32-end): test management

| | Planned | Actual |
|---|---|---|
| Deliverables | plan, estimates, risk register, exit criteria, traceability, defect log + RCA + Pareto, reports, AI-use record, viva prep | `docs/team/mgmt/01..10`, `03_risk_register.csv`, `05_traceability_*.csv`, `06_defect_log.csv`, images, GitHub-issues import + script |
| Deviations found | | 9 effort-log rows outside the agents' real session windows; README pointed to `/api/schema/` (404) instead of `/schema/`; Area 1 summary said no `ci_*.sh` suite existed although `ci_api.sh` did; `ci_api.sh` assumes a stack the CI job does not start (R-17) |
| Control actions | | rows clamped with notes; README fixed (verified: `/schema/` 403 without and 200 with a JWT, `/api/schema/` 404); CI gap documented as a pending human step with the fix; duplicate GA defect closed; R-ids written into all 35 records of that time |

## P5 + P6 report (02:01-05:20): packaging, teacher reviews, review fixes

| | Planned | Actual |
|---|---|---|
| Deliverables | PDF + zip; then (student prompt 2) three teacher-agent reviews and fixing their findings | CI `team-suites` stack start fixed and dry-run (863 API tests, 0 failed); PDF 78 pages + zip; reviews: lenient 111/120, moderate about 91/120, strict about 76/120 (`reviews/`) |
| Deviations found (by the reviews) | | unit 100 % excluded the view-resident W2 rules; critical module `has_lead_access` not on the request path; some "equivalent" mutants killable, "operators" were single-site mutants; CI ran only the API suite and "no suite" passed; 233 generated PUT cases not run, `is_converted` / `custom_fields` not generated, loose xfails; perf runs contaminated by CPU contention; access-decision counts inconsistent (5/7 vs 6/6); retrospective documents claimed "set before the tests"; layout problems |
| Control actions (real) | | unit scope extended to the W1/W2 view rules (489 / 202, 100 %), MCC on P and V, **DEF-A1-004 found**; 6 mutants re-classified and killed, mutmut re-run on the new scope (98.47 %), 5 parametric rule operators (99.08 %); CI matrix of 4 suites with a REQUIRED list, digests pinned, upstream workflows disabled; all 1041 generated cases run (1181 tests, 1129 passed, 52 strict xfail, 0 failed, two identical runs), **DEF-A2-018 found**; Lighthouse like-for-like on :5181 (100/100/100); access counts corrected (5 allowed / 6 denied / 1 mixed); k6 repeated on a quiet machine (p95 163.8 / 175.4 / 327.8 / 328.0 ms); documents relabelled retrospective (P7) |
| Not fixable by AI | | public repository, GitHub Actions runs (fix PR, blocked PR), GitHub Issues, registration row, instructor approval for solo work, student verification and viva rehearsal (`11_submission_checklist.md`) |

## GQM: goals, questions, metrics (values as of P7, after the review fixes)

| Goal | Question | Metric | Value | Reading in context | Evidence |
|---|---|---|---|---|---|
| G1 Judge whether W1/W2 are fit to release | Q1.1 How defect-dense is the code under test? | defect density | 10.09 / KLOC (business-logic scope, 17 / 1 685 ncloc; before the review fixes 12.26 = 9 / 734); 2.71 / KLOC (Leads backend, 17 / 6 280) | High in the scope because the most intensive techniques were aimed at exactly those lines and most records are weaknesses, not crashes; module-level density is moderate | `06_defect_log_and_triage.md` s.4 |
| | Q1.2 How severe is what is still open? | open defects by severity | 10 Major, 16 Minor, 6 Trivial open; 0 Critical | 6 of the Majors sit on the W1/W2 rule and write path (RC-1) -> HOLD | `generated_metrics.json` |
| | Q1.3 Are the non-functional targets met? | p95 / failure %, axe/Lighthouse, advisories | perf met (run set 2, max p95 328.0 ms vs 1000; run set 1 contended, superseded); a11y met (0 violations, 100 like-for-like on :5181); 5 High advisories | security misses its target | `04_exit_criteria.md` |
| G2 Judge how thoroughly the requirements were tested | Q2.1 Is every requirement tested? | requirements coverage | 17/17 = 100 %; 17/17 at >= 2 levels | coverage is complete; 16/17 requirements also carry an expected-fail test, i.e. open defects touch almost every requirement | `05_traceability_matrix.md` |
| | Q2.2 Would the tests detect faults in the rules? | mutation score; stmt/branch coverage | mutmut 98.47 % (1483/1506), targeted 17/17, rule operators 99.08 % (108/109); 100 % / 100 % on 489 / 202 | on the new scope coverage was already 100 % when mutmut gave 89.44 %: the 136 extra kills came from stronger assertions and missing tests (37 killer tests) | `results/area1_mutation_analysis.md` |
| G3 Judge the defect process | Q3.1 Do fixes hold? | reopen rate | 0 % (0 / 4 resolved) | not meaningful yet: only 3 fixes, all in one commit; re-measure after the DEF-A1-001 PR and the transaction fix | `06_defect_log.csv` |
| | Q3.2 Are defects actionable? | records with reproduction + risk + fix | 37/37 have severity, priority, status, triage decision, category, risk id and evidence; 31/37 use the full "steps / expected / actual" headings, the other 6 (DEF-A3A-003, A3A-006, A3B-002, A3B-007, A3B-008, A3B-009: scan/audit findings) give the evidence as element or advisory tables | every record can be turned into a GitHub issue body as is | `defects/` |
| G4 Judge the stability of the test process | Q4.1 Are results repeatable? | pass rate of final runs; flaky count | unit 433/440 passed + 7 strict xfail; API 1129/1181 + 52 strict xfail in two identical runs (before the review fixes 836/863 + 27); e2e 21/23 + 2 xfail in two runs; perf A/B spread 11.6 ms (WL-1) and 0.2 ms (WL-5) on the quiet machine; 0 unexpected, 0 flaky | stable after the control actions (run 3 discarded, race test split, mutation re-run) | `05_traceability_matrix.md` s.2 |
| | Q4.2 Did the plan hold? | elapsed vs PERT | about 10 h agent elapsed for the planned scope vs 139.7 h PERT (human-equivalent), plus 295 logged minutes of unplanned review rework | not comparable 1:1 (AI execution); human verification **n/a - project submitted 2026-11-29; viva preparation by the student** | `02_estimation.md` |

## Remaining-work weekly log (closed at submission, 2026-11-29)

Forward-looking, dated weekly reports for the work that is still open after the AI-assisted execution. **Nothing below has happened yet**; every row is empty until the student does the work and writes what really happened (no back-filling, no invented entries). Planned items come from `11_submission_checklist.md`; recompute the GQM values above after any change (`python scripts/team/build_traceability.py && python scripts/team/build_mgmt_artifacts.py`).

| Week (dates) | Planned (from the checklist) | Actual (what was done, with evidence) | Effort (h, also in `effort_log.csv`, area `HUMAN`) | Deviation from plan | Control action taken | GQM metric changed |
|---|---|---|---|---|---|---|
| W48 (2026-11-23 to 2026-11-29) | instructor approval for solo work; public repo + push; branch protection; fix PR (red -> green) and blocked PR runs | 2026-11-29: instructor approved the solo submission (student); repo https://github.com/tlhaasami/SQE-Project-24I-3118 pushed, branch protection (`merge-gate`, enforced for admins), first pipeline run, fix PR #36 red -> green -> merged, blocked PR #21 refused (AI agent, executed with the student's authorisation; `ci_scenarios/README.md` s.3) | not logged | W49 items done early: 37 GitHub Issues, DEF-A1-001 closed by PR #36; one CI portability fix needed on the first run | datagen hash fix `a559864` (`ci_scenarios/README.md` s.6) | EC-12 met; R-17 residual 16 -> 4; open Majors 6 -> 5 |
| W49 (2026-11-30 to 2026-12-06) | GitHub Issues (37); close DEF-A1-001 after the fix PR merges; registration row; verification of areas 1 and 2 (`09_ai_use_record.md` s.5) | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student |
| W50 (2026-12-07 to 2026-12-13) | verification of area 3 and test management; rebuild PDF + zip with real links; viva rehearsal incl. both live tasks | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student |
| W51 (2026-12-14 to 2026-12-20) | buffer / viva | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student | n/a - project submitted 2026-11-29; viva preparation by the student |

**Control-action template** (one per deviation): *Trigger* (what metric or event showed the deviation) -> *Decision* (what was changed: scope, order, effort, tool) -> *Owner and date* -> *Check* (how the effect was verified, which file shows it).
