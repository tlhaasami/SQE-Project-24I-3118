# Test management and submission index

Project: SE3002 SQE final project, solo, **24I-3118, Section B**. System: BottleCRM (Django-CRM) Leads, upstream https://github.com/Django-CRM/Django-CRM @ `f63fe8cf`, baseline commit `95ab5a7`. Final package (brief s.6): `Project_24I-3118_B.pdf` + `Project_24I-3118_B.zip` (with `.git`), public GitHub link in the PDF (**pending**: no remote yet).

## 1. Documents in this folder

| File | Content |
|---|---|
| `01_test_plan.md` | scope in/out, approach by risk level, roles and **area ownership**, environment, test data, schedule (planned vs actual), entry/exit/suspension/resumption criteria, tool versions, history |
| `02_estimation.md` (+ `02_estimates.csv`) | three-point (PERT) estimates per area/task group vs actual effort, variance and caveats |
| `03_risk_register.md` (+ `03_risk_register.csv`, `img/risk_matrix.png`) | 13 product + 5 project risks, L x I on a 5 x 5 matrix, technique/depth (product) or mitigation/contingency (project), evidence, defects, residual risk; retrospective |
| `04_exit_criteria.md` | 12 measurable exit criteria and the **3 release criteria** (actual vs target) |
| `05_traceability_matrix.md` (+ `05_traceability_matrix.csv`, `05_traceability_long.csv`) | requirement x test level matrix, requirements coverage (generated) |
| `06_defect_log_and_triage.md` (+ `06_defect_log.csv`, `img/pareto_defects.png`, `img/fishbone_*.png`) | all 37 defect records (36 unique), lifecycle and triage, Pareto, density, reopen rate, 5 Whys + fishbone of 4 majors |
| `github_issues.json` / `.csv` + `scripts/team/create_github_issues.sh` | GitHub Issues import (not yet run) |
| `07_weekly_progress_reports.md` | per-period progress vs plan (retrospective), control actions, GQM metrics, dated remaining-work weekly log (closed at submission) |
| `08_test_completion_report.md` | tested / not tested, deviations, open defects, residual risk per risk, **HOLD** recommendation, pending human steps |
| `09_ai_use_record.md` (+ `prompts/`, `reviews/`) | AI-use record: tools, models per agent, commit-trailer counts, purpose, outputs, prompts and briefs (verbatim), the three teacher-agent reviews and what was fixed, what the student must verify (PENDING) with expected numbers |
| `10_viva_prep.md` | key numbers, re-run commands, model answers, live-task walk-throughs |
| `generated_metrics.json` | every computed number used above |
| `reviews/teacher_review_{lenient,moderate,strict}.md` | verbatim reports of the three teacher-agent reviews (111 / about 91 / about 76 of 120 on the previous PDF) |
| `11_submission_checklist.md` | remaining human steps (group-size confirmation, public repo, PR runs, issues, PDF/zip rebuild, registration row, viva) |
| `../links.yaml`, `../../../scripts/team/build_report.py`, `make_submission.sh` | links shown in the PDF; one-command PDF build; one-command zip build |

Regenerate: `python scripts/team/build_traceability.py && python scripts/team/build_mgmt_artifacts.py`.

## 2. Rubric-to-evidence map (all components, 120 marks)

Paths are relative to the repository root.

| # | Rubric component | Marks | Evidence (primary first) |
|---|---|---|---|
| 1 | System and scope | 5 | `docs/team/00_system_and_scope.md` (repository, licence, commit, W1/W2, 13 FR, 4 BR, 2 roles, shared record, test basis, setup/reset commands); `UPSTREAM.md`; baseline commit `95ab5a7`; `docs/team/README_TEAM.md`; `docs/team/evidence/api_rule_verification.md` |
| 2 | Static analysis and metrics | 5 | `docs/team/results/area1_sonar_analysis.md`, `area1_sonar_metrics.json`, `area1_raw/sonar/screenshots/`; CC hand calculation `area1_cc_handcalc.md` + `area1_sonar_function_complexity.md` |
| 3 | Test plan, estimation and traceability | 7 | `docs/team/mgmt/01_test_plan.md`, `02_estimation.md`, `05_traceability_matrix.md` (+ CSVs, `scripts/team/build_traceability.py`) |
| 4 | Risk register and exit criteria | 5 | `docs/team/mgmt/03_risk_register.md` (+ CSV, `img/risk_matrix.png`), `04_exit_criteria.md` |
| 5 | White-box unit testing | 16 | `tests/team/unit/` (`coverage_scope.cfg`: 489 statements / 202 branches, 100 %), `docs/team/results/area1_summary.md`, `area1_review_fixes.md`, `area1_coverage_scope_term.txt`, `area1_htmlcov/`, `area1_uncovered_justification.md`, `docs/team/mcc/mcc_tables.md`, `area1_req_trace.csv` |
| 6 | API and integration testing | 10 | `tests/team/api/`, `docs/team/results/area2_summary.md`, `area2_api_coverage_matrix.md`, `area2_api_report.md`, `area2_api_junit.xml`, `area2_raw_output.txt`, defects DEF-A2-* |
| 7 | Automated test data generation | 7 | `openapi/leads_api.yaml`, `tools/datagen/` (generator, README, tests, `out/`), `docs/team/results/area2_regeneration_demo.md`, `area2_regeneration_diff.md`, `openapi/demo_changed_spec.yaml` |
| 8 | Use case specification | 3 | `docs/team/usecases/use_cases.md` |
| 9 | Use case test automation | 6 | `tests/team/e2e/specs/uc01_create_lead.spec.ts`, `uc02_status_convert.spec.ts`, `docs/team/results/area3a_playwright_{after_fix_5190,before_fix_5181}/`, `area3a_summary.md` s.2 |
| 10 | Mutation analysis and CI quality gate | 8 | `docs/team/results/area1_mutation_analysis.md` (s.6: mutmut 98.47 %, targeted 17/17, operators 99.08 %), `tools/mutation/`, `.github/workflows/pr-quality-gate.yml`, `docs/team/ci_scenarios/` (fix PR + blocked PR, local verification, dry runs of all 4 team suites); **GitHub run URLs PENDING (H1-H3)** |
| 11 | Usability and accessibility evaluation | 5 | `tests/team/e2e/specs/usability.spec.ts`, `a11y_axe.spec.ts`, `docs/team/results/area3a_a11y_findings.md`, `area3a_a11y_compare.md`, axe/Lighthouse before/after reports, fix commit `36e7a6a` |
| 12 | Defensive security | 6 | `tests/team/security/`, `docs/team/results/area3b_security.md`, `area3b_summary.md` A-D, `area3b_raw/security/` (access checks, ZAP report), `area3b_raw/deps/` |
| 13 | Performance and recovery | 5 | `docs/team/results/area3b_perf_targets.md`, `area3b_performance.md`, `area3b_perf_rerun_note.md`, `area3b_raw/perf_rerun/` (run set 2, of record), `area3b_raw/perf/` (run set 1, superseded), `tests/team/perf/`, `area3b_raw/recovery/` |
| 14 | Defect management and root cause analysis | 7 | `docs/team/mgmt/06_defect_log_and_triage.md`, `docs/team/defects/DEF-*.md` (37 records), `docs/team/results/area2_rca.md`, `github_issues.json` + `scripts/team/create_github_issues.sh`; **GitHub Issues PENDING (H4)** |
| 15 | Monitoring and test completion report | 5 | `docs/team/mgmt/07_weekly_progress_reports.md`, `08_test_completion_report.md` |
| 16 | Viva, live task and AI-use record | 20 | `docs/team/mgmt/09_ai_use_record.md` (+ `prompts/`, `reviews/`), `10_viva_prep.md`, per-area viva notes `docs/team/results/area2_viva_notes.md`; **student verification PENDING** |

(The brief's table has 16 rows; their marks add up to 120.)

## 3. What the PDF must contain (brief s.6) and where it comes from

| PDF item | Source |
|---|---|
| Scope | `00_system_and_scope.md` s.1-5, `01_test_plan.md` s.1 |
| Risk register | `03_risk_register.md` (table + matrix image) |
| Traceability table | `05_traceability_matrix.md` (matrix + coverage table) |
| Results for each testing activity | the four `results/area*_summary.md` files (tables written for the PDF) |
| Area ownership | `01_test_plan.md` s.3 |
| AI-use record | `09_ai_use_record.md` |
| Evidence links | paths in every table; GitHub URLs once pushed |
| Test management documents | `01`-`08` of this folder |
| For each API, accessibility, security and performance finding: root cause, severity, risk, fix | `06_defect_log_and_triage.md` (log + RCA), `area2_summary.md` s.5, `area3a_summary.md` s.4-5, `area3b_summary.md` G |
| Release or hold decision with actual vs target for 3 release criteria | `04_exit_criteria.md` s.2, `08_test_completion_report.md` s.7: **HOLD** |
| Upstream reference, baseline, setup/reset, scripts, tool versions, CI config, documented change, blocked PR | `UPSTREAM.md`, `README_TEAM.md`, `01_test_plan.md` s.9, `.github/workflows/`, `ci_scenarios/` |

## 4. Pending human steps

H1 push to a public GitHub repository; H2 (done 2026-11-25) team suites start their own stacks and were dry-run locally; H3 branch protection + run the fix PR and blocked PR, record URLs; H4 create the GitHub issues; H5 verify every artefact and rehearse (`09_ai_use_record.md` s.5-6); H6 (done 2026-11-25) frontend restarted, :5181 serves the a11y fix; H7 instructor approval for solo work + registration row. Remaining human steps with commands: `11_submission_checklist.md`. Details: `08_test_completion_report.md` s.8.
