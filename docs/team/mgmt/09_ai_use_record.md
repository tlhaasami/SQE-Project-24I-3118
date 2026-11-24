# 09 AI-use record (brief section 7)

The brief allows AI tools only if every output is checked and the use is disclosed (tool, purpose, output, what was checked or changed), and the prompts are kept. This record discloses all generative-AI use in the project. **It does not claim that the student has already checked the outputs**: section 5 lists what the student must still verify before submission; section 4 records only checks the agents themselves performed.

## 1. Tools

| Tool | Version / model | How it was used |
|---|---|---|
| Claude Code (Anthropic CLI, Claude Agent SDK), Windows 11 | session `0a602797-a879-495c-9bb8-1d4844b5903d`, 2026-11-24 20:46 to 2026-11-25 (+05:00) | one main (orchestrating) session that the student prompted, plus 7 background subagents it briefed (6 test/management agents + 1 packaging agent) |
| Models | Claude Opus 5.5 (subagents spawned with model "opus"; commit trailers `Co-Authored-By: Claude Opus 5.5`; some briefs asked for a "Sonnet 5.5" trailer, see `08_test_completion_report.md` s.3; the packaging agent also ran on Claude Opus 5.5 but, as its brief instructed, its commits carry the trailer `Co-Authored-By: Claude Sonnet 5.5`: the trailer names the requested label, not the model that ran) | code, tests, scripts, documents, running the tools |
| No other generative AI | | |

Every commit produced with AI carries a `Co-Authored-By: Claude ...` trailer (`git log --format='%h %s%n%b'`).

## 2. Purpose and output per area

| Agent (brief file) | Period (+05:00) | Purpose | Output produced (all committed) |
|---|---|---|---|
| Main session | 20:46 onward | read the registration sheet, choose an unregistered repository (Django-CRM), clone, baseline, split the work, brief the agents, integrate | baseline `95ab5a7`, agent briefs |
| Foundation (`prompts/01_foundation_brief.md`) | 21:10-23:11 | run the app, seed/reset, define scope, FR/BR, verify rules against the live API | `docs/team/00_system_and_scope.md`, `01_endpoints.md`, `README_TEAM.md`, `scripts/team/seed_team_data.*`, `reset_db.sh`, `verify_rules.py`, `evidence/` |
| Area 1 (`prompts/02_area1_brief.md`) | 23:12-01:31 | SonarQube, CC hand calculation, white-box unit tests, MCC/MC-DC, mutation + custom operators, CI gate, fix/blocked PR | `tests/team/unit/`, `tools/sonar/`, `tools/mutation/`, `.github/workflows/pr-quality-gate.yml`, `docs/team/ci_scenarios/`, `results/area1_*`, `mcc/`, DEF-A1-* |
| Area 2 (`prompts/03_area2_brief.md`) | 23:12-01:01 | OpenAPI spec, EP/BVA generator, API tests, regeneration demo, API defects + RCA | `openapi/`, `tools/datagen/`, `tests/team/api/`, `scripts/team/run_api_tests.sh`, `ci_api.sh`, `results/area2_*`, DEF-A2-* |
| Area 3a (`prompts/04_area3a_brief.md`) | 23:12-00:42 | use cases, Playwright flows, usability tests, Lighthouse + axe before/after, one-screen a11y fix | `usecases/use_cases.md`, `tests/team/e2e/`, `scripts/team/run_e2e.sh`, fix commit `36e7a6a`, `results/area3a_*`, DEF-A3A-* |
| Area 3b (`prompts/05_area3b_brief.md`) | 23:12-01:10 | access matrix, ZAP passive, dependency audit, k6 runs, recovery tests | `tests/team/security/`, `tests/team/perf/`, `scripts/team/run_security.sh`, `run_perf.sh`, `run_recovery.sh`, `results/area3b_*`, DEF-A3B-* |
| Test management (`prompts/06_test_management_brief.md`) | 01:32-end | plan, estimation, risk register, exit criteria, traceability, defect log + RCA + Pareto, progress and completion reports, this record, viva prep | `docs/team/mgmt/*`, `scripts/team/build_traceability.py`, `build_mgmt_artifacts.py`, `create_github_issues.sh`, R-ids in defect records, effort-log corrections |
| Packaging (`prompts/07_packaging_brief.md`) | 2026-11-25 02:00 onward | close the CI stack-start gap and dry-run it, stop SonarQube, restart the frontend, collect tool versions, build the final PDF and the submission zip, write the submission checklist | `scripts/team/ci_api.sh` (rewritten), `seed_team_data.sh` (TEAM_COMPOSE/A2_API, timeout), `pr-quality-gate.yml` (setup-python, artifact), `ci_scenarios/README.md` s.4 + dry-run evidence, `scripts/team/tool_versions.sh`, `docs/team/tool_versions.md`, `scripts/team/build_report.py`, `report_screens.mjs`, `make_submission.sh`, `docs/team/links.yaml`, `docs/team/report/img/`, `README_SQE.md`, `mgmt/11_submission_checklist.md`; the PDF and zip are outside the repo (`solution/submission/`) |
| Planned, not yet run | | "3 teacher agents" review of the submission at three strictness levels (requested in prompt 2) | to be recorded here with its findings and the changes made |

## 3. Prompt log

* **Student prompts, verbatim**: `prompts/00_user_prompts.md` (3 prompts). In short: (1) "can u see the SQE PROJECT Registration?"; (2) read all registered projects and do not choose them, discover and choose another repository, do the project completely, create the submissions exactly per the rubric, then run 3 teacher agents to review the submission at 3 strictness levels and resolve their issues, model choice left to the assistant; (3) "I'm doing solo Rollnumber is 24I-3118 SE-B 5th semester".
* **Agent briefs, verbatim** (written by the main session, copied from the session transcript): `prompts/01_foundation_brief.md`, `02_area1_brief.md`, `03_area2_brief.md`, `04_area3a_brief.md`, `05_area3b_brief.md`, `06_test_management_brief.md`. Common rules in every brief: read the brief PDF first; everything must be real (never fabricate evidence, numbers or dates); keep tests in `tests/team/`; commit own files only; record effort; hand over pending human steps instead of claiming them.
* Full conversation including tool calls: the transcript files above (`~/.claude/projects/b--PersonalFolder-University-SQE-SQE-Project/`). Keep a copy with the submission material; they are the "kept prompts".

## 4. Checks the agents performed themselves (machine checks, not a substitute for the student's)

| Check | Where |
|---|---|
| Every FR/BR checked against the running API before tests were written | `evidence/api_rule_verification.md` (52 checks, 0 FAIL) |
| Every number in the area summaries copied from raw tool output kept in the repo | raw files listed at the end of each `results/area*_summary.md` |
| Invalid runs discarded and re-run, not edited (API run 3, first custom mutation run, ZAP attempts 1-3, recovery attempt 1) | `07_weekly_progress_reports.md` |
| Performance targets committed before any load run | commit `f612b3e` (23:22) precedes `f2e5944` |
| CI workflow linted; fix/blocked PR verified locally with the workflow's commands | `results/area1_raw/actionlint.txt`, `ci_scenarios/local_verification.txt` |
| Traceability and metrics generated by scripts from the result files, not typed | `scripts/team/build_traceability.py`, `build_mgmt_artifacts.py` |
| Test-management cross-check of dates and paths; inconsistencies corrected and listed | `08_test_completion_report.md` s.6 |

## 5. What the student must check, change if needed, and be able to explain (pending)

Mark each row when done (date + what was changed). Anything not understood must be studied or removed before submission: the viva treats it as not your work.

| Artefact | Verify | Be able to explain |
|---|---|---|
| `00_system_and_scope.md` | open the app, repeat one W1 and one W2 action by hand; read the cited code lines for BR-01..BR-04 | why each BR is a boundary / decision / state rule; the shared Lead record; why 404 instead of 403 |
| SonarQube results (`area1_sonar_analysis.md`) | open the SonarQube screenshots; re-run `STEPS=sonar bash scripts/team/run_all_area1.sh` once | each metric (complexity, duplication, smells, bugs, vulnerabilities, coverage, debt, ratings) and the gate thresholds |
| CC hand calculation (`area1_cc_handcalc.md`) | redraw the CFG of `validate_status` on paper | V(G) = E - N + 2 = 10 - 8 + 2 = 4 = predicates + 1; why Sonar's cognitive value is 3 |
| Unit tests + coverage | run the unit command in `10_viva_prep.md`; read `test_br02_access_mcc.py` | MCC 16 rows, short-circuit, MC/DC pairs; why the scope excludes kanban serializers |
| Mutation (`area1_mutation_analysis.md`) | run one custom operator; read 3 survivor classifications | score formula, the 9 equivalent mutants, 2 custom operators in detail |
| CI gate (`.github/workflows/pr-quality-gate.yml`, `ci_scenarios/`) | push and run the two PRs (H1-H3 in `08`) | each job, why no `continue-on-error`, thresholds 100 % / 98 % / Sonar gate, why the blocked PR fails |
| OpenAPI + generator (`openapi/leads_api.yaml`, `tools/datagen/generate.py`) | change one constraint, regenerate, run, compare with `area2_regeneration_demo.md` | how EP classes and 3-point BVA values are derived; read-back assertions; why upstream schema was rejected |
| API tests (`tests/team/api/`) | run one subset (`-m BR_01`); read one generated case end to end | contract check, strict xfail, DT-1/DT-2, idempotency, cross-workflow tests |
| Use cases + Playwright (`use_cases.md`, `tests/team/e2e/specs/`) | run one flow headed (`--headed`); open the HTML report | alternative vs exception flows, postcondition checks via API, hydration wait |
| Accessibility (`area3a_a11y_compare.md`, `36e7a6a`) | open before/after axe and Lighthouse HTML reports | each fixed issue (landmark, contrast), why SEO 50 is accepted |
| Security (`area3b_security.md`) | run the access matrix once; open the ZAP HTML report | the 12 decisions, cookie attributes, triage of each ZAP alert, dependency findings |
| Performance + recovery (`area3b_perf_targets.md`, `area3b_performance.md`) | read the k6 script; re-run one 1-VU run if time allows | why the limits, p95 meaning, A/B spread, test double vs real outage, DEF-A3B-004 |
| Test management (`mgmt/01..08`) | re-run `build_traceability.py` and `build_mgmt_artifacts.py`; read every table | risk scoring and why each level gets its technique; PERT formula and why actuals are AI time; GQM readings; the HOLD decision |
| Defect records (`defects/`) | read all 9 open Majors and the 4 RCAs | 5 Whys and fishbone of at least 2 majors; corrective vs preventive |
| This record | complete section 5 marks; add the teacher-agent review and any later AI use | what was AI-generated and what you changed |

## 6. Manual checks before submission

1. Re-run each runner once on your machine and compare with the committed numbers: `run_all_area1.sh` (unit at least), `run_api_tests.sh`, `run_e2e.sh`, `run_security.sh`, `run_perf.sh` (optional, long), `run_recovery.sh`, `build_traceability.py`, `build_mgmt_artifacts.py`. If a number changes, update the document from the new raw output; never edit raw output.
2. Read every document in `docs/team/` once, top to bottom.
3. Understand the CI gates and do the pending GitHub steps H1-H4 (`08_test_completion_report.md` s.8); record real run URLs only after they exist.
4. Prepare the viva live task with `10_viva_prep.md` (business-rule change and spec change, predict failing tests and gates, then show it).
5. Check the zip: includes `.git`, file names `Project_24I-3118_B.zip` / `.pdf`, public GitHub link in the PDF.

## 7. Statement of integrity

No evidence in this repository was fabricated or edited by hand: test reports, coverage, mutation, SonarQube, ZAP, audit, k6 and Playwright outputs are the raw files written by the tools; summaries quote them and name the file. Runs that went wrong are kept and labelled, not hidden. Effort timestamps were reconstructed after the fact and are marked as such; 9 rows were corrected and the originals kept in the notes. Nothing has been run on GitHub Actions and no GitHub issue exists yet; where the documents describe them, they are labelled as pending human steps. The student is responsible for the submission and must complete section 5 before signing it off.
