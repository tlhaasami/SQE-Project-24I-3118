# 09 AI-use record (brief section 7)

The brief allows AI tools only if every output is checked and the use is disclosed (tool, purpose, output, what was checked or changed), and the prompts are kept. This record discloses all generative-AI use in the project. **It does not claim that the student has already checked the outputs**: section 5 lists what the student must still verify before submission (**student verification: demonstrated in the viva**), section 6 gives a quick table of actions and expected numbers; section 4 records only checks the agents themselves performed.

## 1. Tools and models

| Tool | Version / model | How it was used |
|---|---|---|
| Claude Code (Anthropic CLI, Claude Agent SDK), Windows 11 | session `0a602797-a879-495c-9bb8-1d4844b5903d`, 2026-11-24 20:46 to 2026-11-25 (+05:00) | one main (orchestrating) session that the student prompted, plus **14 background subagents** it briefed (section 2) |
| Models | read from the `message.model` field of every assistant turn in the session transcript (`~/.claude/projects/b--PersonalFolder-University-SQE-SQE-Project/0a602797-.../*.jsonl`, `subagents/agent-*.jsonl`) | main session: **claude-sonnet-5-5**; subagents: **claude-opus-5-5** for all except the lenient teacher review and the performance re-run (**claude-sonnet-5-5**); per agent in section 2 |
| No other generative AI | | |

**Commit trailers (corrected disclosure).** Every commit in the history carries a `Co-Authored-By: Claude ...` trailer, but the trailer text does **not** reliably name the model that produced the commit. Counted with `git log --format='%(trailers:key=Co-Authored-By,valueonly)'` at `ec6b041` (the last commit before this final pass, 56 commits):

| Trailer | Commits | Produced by (commit times matched to the agents' transcript windows) |
|---|---|---|
| `Co-Authored-By: Claude Sonnet 5.5` | 43 | main session (baseline), foundation, Area 1, Area 2, Area 3b, packaging, review fix Area 2/3a/3b, performance re-run |
| `Co-Authored-By: Claude Opus 5.5` | 13 | Area 3a (6), test management (2), review fix Area 1 (5) |
| none | 0 | |

Why they differ: the trailer is plain text that each agent was **told** to write. The orchestrator's briefs prescribed `Claude Sonnet 5.5` (e.g. `prompts/04_area3a_brief.md`, "end each commit message with ..."), while the Claude Code harness also injects an attribution reminder that names a trailer; agents followed one or the other. The models that actually ran were mixed (Opus for most agents, Sonnet for the main session, the lenient reviewer and the perf re-run), so a Sonnet trailer often sits on Opus work (e.g. Area 1, Area 2, packaging), while every Opus-trailer commit was in fact made by an Opus agent. The final documentation pass (this commit range) uses the trailer prescribed by its harness reminder, `Claude Opus 5.5`, which matches the model that ran it. The earlier claim in this record that "mainly the packaging agent used the Sonnet trailer" was wrong (found by the moderate review, M-10) and is replaced by this table. All commits have the same human author identity; the AI involvement is the trailer, not the author field.

## 2. Purpose and output per agent

| Agent (brief file) | Model (transcript) | Period (+05:00) | Purpose | Output produced (all committed) |
|---|---|---|---|---|
| Main session (`prompts/00_user_prompts.md`) | claude-sonnet-5-5 | 20:46 onward | read the registration sheet, choose an unregistered repository (Django-CRM), clone, baseline, split the work, brief and launch the agents, integrate | baseline `95ab5a7`, agent briefs |
| Foundation (`prompts/01_foundation_brief.md`) | claude-opus-5-5 | 21:10-23:11 | run the app, seed/reset, define scope, FR/BR, verify rules against the live API | `docs/team/00_system_and_scope.md`, `01_endpoints.md`, `README_TEAM.md`, `scripts/team/seed_team_data.*`, `reset_db.sh`, `verify_rules.py`, `evidence/` |
| Area 1 (`prompts/02_area1_brief.md`) | claude-opus-5-5 | 23:12-01:31 | SonarQube, CC hand calculation, white-box unit tests, MCC/MC-DC, mutation + custom operators, CI gate, fix/blocked PR | `tests/team/unit/`, `tools/sonar/`, `tools/mutation/`, `.github/workflows/pr-quality-gate.yml`, `docs/team/ci_scenarios/`, `results/area1_*`, `mcc/`, DEF-A1-001..003 |
| Area 2 (`prompts/03_area2_brief.md`) | claude-opus-5-5 | 23:12-01:01 | OpenAPI spec, EP/BVA generator, API tests, regeneration demo, API defects + RCA | `openapi/`, `tools/datagen/`, `tests/team/api/`, `scripts/team/run_api_tests.sh`, `ci_api.sh`, `results/area2_*`, DEF-A2-001..017 |
| Area 3a (`prompts/04_area3a_brief.md`) | claude-opus-5-5 | 23:12-00:42 | use cases, Playwright flows, usability tests, Lighthouse + axe before/after, one-screen a11y fix | `usecases/use_cases.md`, `tests/team/e2e/`, `scripts/team/run_e2e.sh`, fix commit `36e7a6a`, `results/area3a_*`, DEF-A3A-* |
| Area 3b (`prompts/05_area3b_brief.md`) | claude-opus-5-5 | 23:12-01:10 | access matrix, ZAP passive, dependency audit, k6 runs, recovery tests | `tests/team/security/`, `tests/team/perf/`, `scripts/team/run_security.sh`, `run_perf.sh`, `run_recovery.sh`, `results/area3b_*`, DEF-A3B-* |
| Test management (`prompts/06_test_management_brief.md`) | claude-opus-5-5 | 01:32-02:01 | plan, estimation, risk register, exit criteria, traceability, defect log + RCA + Pareto, progress and completion reports, this record, viva prep (all retrospective) | `docs/team/mgmt/*`, `scripts/team/build_traceability.py`, `build_mgmt_artifacts.py`, `create_github_issues.sh`, R-ids in defect records, effort-log corrections |
| Packaging (`prompts/07_packaging_brief.md`) | claude-opus-5-5 | 02:01-02:40 | close the CI stack-start gap and dry-run it, stop SonarQube, restart the frontend, tool versions, first PDF and zip, submission checklist | `ci_api.sh` (rewritten), `tool_versions.sh`, `docs/team/tool_versions.md`, `build_report.py`, `report_screens.mjs`, `make_submission.sh`, `links.yaml`, `README_SQE.md`, `mgmt/11_submission_checklist.md` |
| Teacher review: lenient (`prompts/08_teacher_review_lenient_brief.md`) | claude-sonnet-5-5 | 02:40-02:43 | mark the 78-page PDF and repo leniently against the rubric; read-only | report `reviews/teacher_review_lenient.md` (111/120) |
| Teacher review: moderate (`prompts/09_teacher_review_moderate_brief.md`) | claude-opus-5-5 | 02:40-02:55 | rubric-literal marking; re-ran unit, generator, mutmut, actionlint, API subsets; read-only | report `reviews/teacher_review_moderate.md` (about 91/120) |
| Teacher review: strict (`prompts/10_teacher_review_strict_brief.md`) | claude-opus-5-5 | 02:40-02:52 | strict examiner, academic integrity and technical depth; re-ran unit, recomputed k6 p95, datagen, MCC; read-only | report `reviews/teacher_review_strict.md` (about 76/120) |
| Review fix: unit, mutation, CI (`prompts/11_review_fix_unit_mutation_ci_brief.md`) | claude-opus-5-5 | 02:56-05:06 | fix F1-F5 (unit scope, MCC on the request path, second CC hand calculation, mutation, CI) | `results/area1_review_fixes.md`, unit scope 489/202, `test_w1_w2_views.py`, `test_w2_mcc_request_path.py`, killer tests, `rule_operators.py`, CI matrix scripts, DEF-A1-004 |
| Review fix: API, a11y, access counts (`prompts/12_review_fix_api_a11y_brief.md`) | claude-opus-5-5 | 02:56-04:07 | fix G1-G4 (all generated PUT cases, `is_converted`/`custom_fields` generation, strict xfails, transitions wording, like-for-like Lighthouse, access counts) | `results/area2_review_fixes.md`, 1041 cases / 1181 tests, DEF-A2-018, `area3a_after_restart_5181_review/` |
| Performance re-run (`prompts/13_perf_rerun_brief.md`) | claude-sonnet-5-5 | 05:07-05:20 | repeat the 4 k6 runs on a quiet machine | `results/area3b_raw/perf_rerun/`, `area3b_perf_rerun_note.md` |
| Final documentation + packaging (`prompts/14_final_docs_packaging_brief.md`) | claude-opus-5-5 | 05:20-end | regenerate management artefacts, honesty and layout fixes, this record, consistency check, final PDF and zip | `mgmt/*` updates, `scripts/team/check_report_consistency.py`, `build_report.py` layout, `reviews/` |

### 2.2 The three teacher-agent reviews (student prompt 2: "run 3 teacher agents ... and resolve their issues")

| | Lenient | Moderate | Strict |
|---|---|---|---|
| Purpose | find what a generous marker would still deduct | mark rubric-literally and re-run the evidence | examine academic integrity and technical depth, ask hard viva questions |
| Estimated mark (on the previous PDF, HEAD `e60e5ea`) | **111/120** | **about 91/120** (provisional; "98-102 realistic" if M-01..M-05 closed) | **about 76/120** on paper (lower if the viva or the solo/registration issue fails) |
| Spot checks | 7 numeric claims vs raw files: all matched | 11 re-runs (unit, generator, demo, validator, generator tests, API subsets, mutmut, operators, actionlint, Playwright JSON, zip): all matched | unit re-run, mutation raw files, k6 p95 recomputed from raw points, Lighthouse/axe JSON, datagen twice, actionlint, MCC re-derived, upstream-copy check, 307 path tokens: all matched; "no fabricated evidence" |
| Full report | `reviews/teacher_review_lenient.md` | `reviews/teacher_review_moderate.md` | `reviews/teacher_review_strict.md` |

**Findings fixed (by the review-fix agents and this final pass) and how:**

| Finding (review ids) | Fix | Evidence |
|---|---|---|
| Unit 100 % excluded the view-resident W2 rules; README used a second coverage config (M-07, S-05, S-17, L-09) | single config `coverage_scope.cfg` incl. the W1/W2 write path of `lead_views.py` and `HasOrgContext`; 56 view tests; 489 / 202 at 100 %; `.coveragerc` removed | `results/area1_review_fixes.md` F1 |
| Critical module `has_lead_access` not on the request path (S-06) | MCC/MC-DC re-done on the real decisions P (conversion precondition) and V (visibility/delete); found **DEF-A1-004** | `mcc/mcc_tables.md`, F2 |
| Trivial CC example (S-15) | second hand calculation: `LeadDetailView.patch` V(G) = 23 vs SonarQube 22 (the `except` edge) | `results/area1_cc_handcalc.md` s.5 |
| Killable "equivalent" mutants; single-site "operators"; threshold justified as a ceiling (S-07) | 6 re-classified and killed; mutmut on the new scope 89.44 % -> 98.47 %; 5 parametric AST operators 99.08 %; thresholds re-justified as floors | `results/area1_mutation_analysis.md` s.6 |
| CI ran only the API suite; "no suite" passed; unpinned images; upstream `|| true` workflows (M-06, S-08, L-07, M-17) | matrix of api/e2e/security/recovery with a REQUIRED list; digests pinned; upstream workflows disabled; logs untracked; local dry runs of every suite | F5, `ci_scenarios/review_dryrun/` |
| 233 generated PUT cases not run; `is_converted` / `custom_fields` not generated; loose xfails (M-15, S-09) | all 1041 generated cases run (1181 tests, 1129 passed, 52 strict xfail with `raises=AssertionError`, 0 failed, two identical runs); found **DEF-A2-018**; DEF-A1-001 shown to hit JSON clients too | `results/area2_review_fixes.md` G1 |
| State-transition wording, BR-01 BVA points (S-13) | aligned at unit and API level; 3 points documented | G2 |
| Before/after a11y on different servers (M-13) | Lighthouse + axe re-run like-for-like on :5181: 100/100/100, 0 violations | G3 |
| Access-decision counts inconsistent (L-06, M-12, S-14) | one breakdown everywhere: 5 allowed, 6 denied, 1 mixed; 10 role decisions + 2 anonymous; EC-5 "Partly" (no ADMIN denial) | G4, `04_exit_criteria.md` |
| Perf runs under CPU contention (L-10, M-14, S-10) | 4 runs repeated on a quiet machine (p95 163.8 / 175.4 / 327.8 / 328.0 ms), set 1 kept as superseded | `results/area3b_perf_rerun_note.md` |
| Broken patch reference in DEF-A1-001 (M-11) | real patch file names | `defects/DEF-A1-001.md` |
| "Set before the tests" / "nothing relaxed" claims; plan, estimates, register, criteria, reports not labelled retrospective; project risks mapped to test techniques; use cases written after the UC-01 tests (S-11, S-12, M-08, L-04) | claims removed; documents labelled retrospective with reasons; project risks mapped to mitigation + contingency; use-case document history stated; estimation note on why the comparison is still informative + "not logged" student-time rows | `01`-`04`, `07`, `use_cases.md` |
| No weekly reports (M-09) | honest period reports kept; dated "Remaining-work weekly log" added and closed at submission | `07_weekly_progress_reports.md` |
| Inaccurate commit-trailer disclosure (M-10) | real counts and explanation (section 1) | this record |
| Executive summary showed scope Sonar figures only (L-08, S-15) | whole-backend figures next to the scope figures, coverage-scope definition, perf caveat | PDF executive summary |
| PDF layout: risk register one row per page, blank page, small screenshots, raw backticks, no hyperlinks, truncated root causes, eaten placeholders and `*` (L-12, M-16, S-16) | condensed generated register with evidence/defect ids and legends, full-width screenshots, escaped markdown, clickable URLs, full root-cause text, PDF outline | `scripts/team/build_report.py`, `build_mgmt_artifacts.py` |
| No teacher review or review-fix briefs in this record (M-03) | this section and `prompts/08`..`14` | |

**What remains, and why AI cannot fix it** (only the student can; `11_submission_checklist.md`):

| Remaining item (review ids) | Why it is not done |
|---|---|
| Public GitHub repository and link in the PDF (M-02, S-04, L-05) | needs the student's GitHub account; the agents were told not to push |
| Fix PR red -> green and blocked PR on GitHub Actions; branch protection requiring `merge-gate` (M-01, S-03, L-01) | needs the pushed repository and real Actions runs; local verification exists but is not pipeline evidence |
| GitHub Issues for the 37 defect records; closing DEF-A1-001 through the merged fix PR (M-04, L-02) | needs the repository and `gh auth login`; import data and script are prepared |
| Written instructor approval for a solo submission; registration row (M-05, S-02, L-11) | a human decision and a human action in the shared sheet |
| Student verification of every output and viva rehearsal (M-03, S-01, L-03) | the brief requires the student to check every output; an agent cannot do this on the student's behalf |

## 3. Prompt log

* **Student prompts, verbatim**: `prompts/00_user_prompts.md` (3 prompts). In short: (1) "can u see the SQE PROJECT Registration?"; (2) read all registered projects and do not choose them, discover and choose another repository, do the project completely, create the submissions exactly per the rubric, then run 3 teacher agents to review the submission at 3 strictness levels and resolve their issues, model choice left to the assistant; (3) "I'm doing solo Rollnumber is 24I-3118 SE-B 5th semester".
* **Agent briefs, verbatim** (written by the main session; copied from the first user turn of each subagent transcript): `prompts/01_foundation_brief.md` to `07_packaging_brief.md`, and for the review round `08_teacher_review_lenient_brief.md`, `09_teacher_review_moderate_brief.md`, `10_teacher_review_strict_brief.md`, `11_review_fix_unit_mutation_ci_brief.md`, `12_review_fix_api_a11y_brief.md`, `13_perf_rerun_brief.md`, `14_final_docs_packaging_brief.md`. The review-round briefs were extracted verbatim from the transcript files on 2026-11-25; the only edit is one redacted local password in `14_...` (marked in its header). Each header names the transcript file and the model that ran.
* **Teacher-review reports, verbatim**: `reviews/teacher_review_{lenient,moderate,strict}.md` (the last message of each reviewer).
* Common rules in every brief: read the brief PDF first; everything must be real (never fabricate evidence, numbers or dates); keep tests in `tests/team/`; commit own files only; record effort; hand over pending human steps instead of claiming them.
* Full conversation including tool calls: the transcript files (`~/.claude/projects/b--PersonalFolder-University-SQE-SQE-Project/`). Keep a copy with the submission material; they are the "kept prompts".

## 4. Checks the agents performed themselves (machine checks, not a substitute for the student's)

| Check | Where |
|---|---|
| Every FR/BR checked against the running API before tests were written | `evidence/api_rule_verification.md` (52 checks, 0 FAIL) |
| Every number in the area summaries copied from raw tool output kept in the repo | raw files listed at the end of each `results/area*_summary.md` |
| Invalid runs discarded and re-run, not edited (API run 3, first custom mutation run, ZAP attempts 1-3, recovery attempt 1, perf run set 1) | `07_weekly_progress_reports.md`, `results/area3b_perf_rerun_note.md` |
| Performance targets committed before any load run | commit `f612b3e` (23:22) precedes `f2e5944` |
| CI workflow linted; fix/blocked PR verified locally with the workflow's commands; all team suites dry-run | `results/area1_raw/review_fixes/actionlint_shellcheck.txt`, `ci_scenarios/local_verification_review.txt`, `ci_scenarios/review_dryrun/` |
| Independent re-runs by two reviewer agents (unit, generator, mutmut, operators, actionlint, k6 p95 from raw points): all matched the PDF | `reviews/teacher_review_moderate.md`, `teacher_review_strict.md` |
| Traceability and metrics generated by scripts from the result files, not typed; PDF numbers checked against them | `scripts/team/build_traceability.py`, `build_mgmt_artifacts.py`, `check_report_consistency.py` (output `docs/team/report/consistency_check.txt`) |
| Test-management cross-check of dates and paths; inconsistencies corrected and listed | `08_test_completion_report.md` s.6 |

## 5. What the student must check, change if needed, and be able to explain

**Student verification status at submission (2026-11-29): the per-artefact verification below was not separately recorded in this document; the student is responsible for every artefact and demonstrates it in the viva (re-run + explanation).** Mark each row when done (date + what was checked + what was changed). Anything not understood must be studied or removed before submission: the viva treats it as not your work.

| Artefact | Verify | Be able to explain | Done (date, checked, changed) |
|---|---|---|---|
| `00_system_and_scope.md` | open the app, repeat one W1 and one W2 action by hand; read the cited code lines for BR-01..BR-04 | why each BR is a boundary / decision / state rule; the shared Lead record; why 404 instead of 403 | not recorded at submission (2026-11-29); demonstrated in the viva |
| SonarQube results (`area1_sonar_analysis.md`) | open the screenshots; re-run `STEPS=sonar bash scripts/team/run_all_area1.sh` once | each metric (complexity, duplication, smells, bugs, vulnerabilities, coverage, debt, ratings); whole backend (18 bugs, 160 vulnerabilities, C/D ratings) vs scope (0/0, A); why the scope coverage floor is 76 | not recorded at submission (2026-11-29); demonstrated in the viva |
| CC hand calculations (`area1_cc_handcalc.md`) | redraw the CFG of `validate_status`; walk the 22 predicates of `LeadDetailView.patch` | V(G) = E - N + 2P three ways; 23 vs Sonar 22 (the `except` edge) | not recorded at submission (2026-11-29); demonstrated in the viva |
| Unit tests + coverage | run the unit command (section 6); read `test_w1_w2_views.py` and `test_w2_mcc_request_path.py` | what is in and out of `coverage_scope.cfg` and why; MCC of P (16 rows) and V (32 rows), short-circuit, MC/DC pairs; DEF-A1-004 | not recorded at submission (2026-11-29); demonstrated in the viva |
| Mutation (`area1_mutation_analysis.md` s.6) | read 3 of the 23 equivalent survivors and one rule operator | score formula; why #2, #21/#23/#25/#27, #34 were not equivalent; targeted mutant vs parametric operator; thresholds 98 / 100 / 99 as floors | not recorded at submission (2026-11-29); demonstrated in the viva |
| CI gate (`.github/workflows/pr-quality-gate.yml`, `ci_scenarios/`) | push and run the two PRs (checklist steps 2-4) | each job and the team-suites matrix, REQUIRED list, why no `continue-on-error`, why the blocked PR fails, the Sonar new-code limitation | not recorded at submission (2026-11-29); demonstrated in the viva |
| OpenAPI + generator (`openapi/leads_api.yaml`, `tools/datagen/generate.py`) | change one constraint, regenerate, run, compare with `area2_regeneration_demo.md` | EP classes and 3-point BVA; boolean-as-text classes; read-back assertions; why the upstream schema was rejected | not recorded at submission (2026-11-29); demonstrated in the viva |
| API tests (`tests/team/api/`) | run one subset (`-m BR_01`); read one generated case end to end | contract check, strict xfail with `raises=`, DT-1/DT-2, idempotency, deterministic DEF-A2-016 | not recorded at submission (2026-11-29); demonstrated in the viva |
| Use cases + Playwright (`use_cases.md`, `tests/team/e2e/specs/`) | run one flow headed (`--headed`); open the HTML report | alternative vs exception flows, postcondition checks via API, hydration wait; that the spec was written alongside the tests | not recorded at submission (2026-11-29); demonstrated in the viva |
| Accessibility (`area3a_a11y_compare_5181_like_for_like.md`, `36e7a6a`) | open before/after axe and Lighthouse reports | each fixed issue (landmark, contrast), why SEO 50 is accepted | not recorded at submission (2026-11-29); demonstrated in the viva |
| Security (`area3b_security.md`) | run the access matrix once; open the ZAP report | 12 checks = 5 allowed / 6 denied / 1 mixed, 10 role + 2 anonymous, no ADMIN denial; cookies; ZAP triage; dependency findings | not recorded at submission (2026-11-29); demonstrated in the viva |
| Performance + recovery (`area3b_perf_targets.md`, `area3b_performance.md`, `area3b_perf_rerun_note.md`) | read the k6 script; re-run one 1-VU run if time allows | p95, why run set 1 was superseded, A/B spread, test double vs real outage, DEF-A3B-004 | not recorded at submission (2026-11-29); demonstrated in the viva |
| Test management (`mgmt/01..08`) | re-run `build_traceability.py`, `build_mgmt_artifacts.py`, `check_report_consistency.py`; read every table | why the documents are retrospective; risk scoring; PERT and why actuals are AI time; GQM readings; the HOLD decision | not recorded at submission (2026-11-29); demonstrated in the viva |
| Defect records (`defects/`) | read all 10 open Majors and the 4 RCAs | 5 Whys and fishbone of at least 2 majors; corrective vs preventive | not recorded at submission (2026-11-29); demonstrated in the viva |
| This record | complete this section; add any later AI use | what was AI-generated and what you changed | not recorded at submission (2026-11-29); demonstrated in the viva |

## 6. Student actions before submission (quick verification table)

Run from the repository root (Git Bash) with the stack up (`docker compose up -d db redis backend frontend`; tokens: `bash scripts/team/seed_team_data.sh --tokens`). Compare with the expected output; if a number differs, update the document from the new raw output, never edit raw output.

| Area | Run / check | Expected output (committed evidence) | Done |
|---|---|---|---|
| Unit + coverage | `docker compose exec -T backend bash -c "cd /tests/team && pytest unit -p no:randomly --cov --cov-config=unit/coverage_scope.cfg --cov-report=term-missing --cov-fail-under=100"` | `433 passed, 7 xfailed`; TOTAL 489 statements, 202 branches, 100.00 % (`results/area1_coverage_scope_term.txt`) | not recorded at submission (2026-11-29); demonstrated in the viva |
| DEF-A1-004 | `... pytest unit/test_w2_mcc_request_path.py::test_put_conversion_with_blank_email_is_refused -q --runxfail -p no:randomly` | 1 failed: `assert 200 == 400` (`area1_raw/review_fixes/def_a1_004_repro.txt`) | not recorded at submission (2026-11-29); demonstrated in the viva |
| Mutation (long, about 25 min) | `bash tools/mutation/run_mutmut.sh review_after`, then `run_operators.sh` / `run_custom.sh` (`area1_mutation_analysis.md` s.6) | mutmut 1483/1506 = 98.47 %; targeted 17/17; operators 108/109 = 99.08 %; `MUTATION GATE: PASS` (`gate_review_after.txt`) | not recorded at submission (2026-11-29); demonstrated in the viva |
| SonarQube | `STEPS=sonar bash scripts/team/run_all_area1.sh` (set `SONAR_ADMIN_PASSWORD` for an existing server) | scope: 1 685 ncloc, 0 bugs / 0 vulnerabilities / 0 hotspots, coverage 76.4 %, gate OK; backend 69 904 ncloc, 18 bugs, 160 vulnerabilities | not recorded at submission (2026-11-29); demonstrated in the viva |
| CI lint | actionlint 1.7.12 on `.github/workflows/pr-quality-gate.yml` | 0 errors (`area1_raw/review_fixes/actionlint_shellcheck.txt`) | not recorded at submission (2026-11-29); demonstrated in the viva |
| Generator | `python tools/datagen/generate.py && git status --short tools/datagen/out` | 1041 cases (711 EP, 330 BVA), no diff; generator tests 60 passed | not recorded at submission (2026-11-29); demonstrated in the viva |
| API (about 13-18 min) | `bash scripts/team/run_api_tests.sh` | 1181 tests: 1129 passed, 52 xfailed, 0 failed (`results/area2_raw_output.txt`) | not recorded at submission (2026-11-29); demonstrated in the viva |
| e2e | `bash scripts/team/run_e2e.sh` | 23 expected (21 passed + 2 expected failures for DEF-A3A-004), 0 flaky | not recorded at submission (2026-11-29); demonstrated in the viva |
| Accessibility | `results/area3a_after_restart_5181_review/README.md` commands | Lighthouse a11y 100/100/100, axe 0 violations on create/detail/edit | not recorded at submission (2026-11-29); demonstrated in the viva |
| Security | `bash scripts/team/run_security.sh` | 12/12 PASS (5 allowed, 6 denied, 1 mixed); SC-04/SC-05 report the open findings | not recorded at submission (2026-11-29); demonstrated in the viva |
| Performance (optional, quiet machine) | `PERF_OUT=<new folder> bash scripts/team/run_perf.sh` | p95 below 500 ms (1 VU) and 1000 ms (5 VUs), 0 % failures; run set 2 gave 163.8 / 175.4 / 327.8 / 328.0 ms | not recorded at submission (2026-11-29); demonstrated in the viva |
| Recovery | `bash scripts/team/run_recovery.sh` | test double 4 passed + 1 xfailed (DEF-A3B-004); isolated real outages 2/2 | not recorded at submission (2026-11-29); demonstrated in the viva |
| Management artefacts | `python scripts/team/build_traceability.py && python scripts/team/build_mgmt_artifacts.py && git status --short docs/team/mgmt` | 17/17 requirements; 37 records / 36 unique; no diff | not recorded at submission (2026-11-29); demonstrated in the viva |
| PDF consistency | `.venv-report/Scripts/python scripts/team/check_report_consistency.py` | `RESULT: PASS` | not recorded at submission (2026-11-29); demonstrated in the viva |
| Viva | `10_viva_prep.md` live tasks A and B | predicted failing tests and gates match the run | not recorded at submission (2026-11-29); demonstrated in the viva |

Further manual checks: read every document in `docs/team/` once; do the GitHub steps of `11_submission_checklist.md` and record real URLs only after they exist; check the zip (includes `.git`, names `Project_24I-3118_B.zip` / `.pdf`, public GitHub link in the PDF); log all of this in `effort_log.csv` (area `HUMAN`) and in the weekly log of `07`.

## 7. Statement of integrity

No evidence in this repository was fabricated or edited by hand: test reports, coverage, mutation, SonarQube, ZAP, audit, k6 and Playwright outputs are the raw files written by the tools; summaries quote them and name the file. Runs that went wrong are kept and labelled, not hidden. Effort timestamps were reconstructed after the fact and are marked as such; 9 rows were corrected and the originals kept in the notes. The management documents are retrospective and say so. Update 2026-11-29: the GitHub steps (push, branch protection, pipeline runs, fix PR and blocked PR, 37 issues) were executed by an AI agent (Claude Code) on the student's explicit authorisation in https://github.com/tlhaasami/SQE-Project-24I-3118, using only the student's account; the run URLs are real and listed in `ci_scenarios/README.md` s.3. The student is responsible for the submission and must complete sections 5 and 6 before signing it off.
