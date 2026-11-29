# 01 Test plan: BottleCRM (Django-CRM) Leads, W1 create lead / W2 change status and convert

| Item | Value |
|---|---|
| Project | SE3002 SQE final project, solo, roll 24I-3118, Section B |
| System under test | BottleCRM community edition (Django-CRM), upstream https://github.com/Django-CRM/Django-CRM, MIT, upstream commit `f63fe8cf22bd818cea45427b48ef59da24206ff1`, our baseline commit `95ab5a7` |
| Test basis | `docs/team/00_system_and_scope.md` (FR-01..FR-13, BR-01..BR-04, roles ADMIN/USER), `docs/team/01_endpoints.md`, `docs/team/usecases/use_cases.md`, `openapi/leads_api.yaml` |
| Document status | v1.3, see history at the end. **Retrospective plan**: written on 2026-11-25 (first commit `688a4c3`, 02:00 +05:00) **after** all test execution, from the evidence, and updated after the teacher-review fixes. No written plan existed before execution apart from the workstream briefs (`docs/team/mgmt/prompts/02..05`), which fixed scope, techniques and evidence rules per area. Why retrospective: the project was executed in one compressed, AI-assisted session (2026-11-24/25) in which the briefs were the only planning step; the plan, estimates, risk register, exit criteria and progress reports were reconstructed afterwards so that the documents the brief requires exist, and they are labelled as such instead of being back-dated. Actual dates come from the commit history and the Claude Code session transcript. |

## 1. Scope

**In scope** (module Leads, `backend/leads/`, UI `frontend/src/routes/(app)/leads/`):

| Item | Workflow | Levels |
|---|---|---|
| Create a lead (`POST /api/leads/`, UI `/leads/new`) | W1 | unit, API, e2e, usability, security, performance, recovery |
| Change status / convert (`PATCH`/`PUT /api/leads/<id>/`, UI edit + "Convert lead") | W2 | unit, API, e2e, usability, security, recovery |
| Read/list/delete of leads and read-back of Account/Contact/Opportunity after conversion | W1/W2 shared record | API, security |
| Server-side business logic (single config `tests/team/unit/coverage_scope.cfg`): `workflow.py`, `access.py`, `LeadCreateSerializer`, `source_rules.py`, `updates.py`, `services.py`, `is_org_admin` + `HasOrgContext`, and the W1/W2 write path of `lead_views.py` (`LeadListView.post`, `LeadDetailView.get_object/put/patch/delete`, conversion guards); 8 files, 1 685 ncloc in SonarQube (before the review fixes: 7 files, 734 ncloc, without the view rules) | BR-01..BR-04, FR-02, FR-10..FR-13 | unit (100 % statement + branch), MCC/MC-DC, mutation, SonarQube |
| Dependencies of backend and frontend, session cookies, headers, CORS, RLS | both | security |

**Out of scope** (with reason): other CRM modules (accounts, cases, invoices...) except as conversion read-back; Leads features outside W1/W2 (kanban, CSV import, public intake, interactions); upstream tests (`backend/*/tests`, earn no marks); e-mail delivery (Celery worker; tasks are only queued, assumption A3); Google OAuth sign-in (magic link and token helper used instead); the Flutter `mobile/` app (pruned from the baseline); production deployment (only the documented dev deployment, `runserver`, DEBUG on, is available); active penetration testing (brief: passive only).

## 2. Approach by risk level

Risk scoring and the full register: `03_risk_register.md` (5 x 5 matrix, score = likelihood x impact; Low 1-4, Medium 5-9, High 10-15, Critical 16-25).

| Risk level | Technique and depth applied | Risks |
|---|---|---|
| **Critical** (16-25) | Every applicable technique at maximum depth: white-box 100 % statement + branch, state transition (all pairs), decision tables, MCC + MC/DC where the decision has >= 3 conditions, mutation with targeted mutants, parametric rule operators and a CI gate, API EP/BVA + read-back, e2e main/alternative/exception flows, recovery test | R-01 conversion |
| **High** (10-15) | At least two test levels; systematic black-box (EP, 3-point BVA, decision table) plus one dedicated tool (axe/Lighthouse, ZAP, pip-audit/pnpm audit, k6, failure injection) | R-02, R-03, R-04, R-05, R-06, R-07, R-08, R-10, R-13 |
| **Medium** (5-9) | One level, targeted cases plus a tool scan or contract check | R-09, R-11, R-12 |
| **Low** (1-4) | Review / smoke only | none at inherent level |
| **Project risks** (any level) | Not treated with test techniques: a mitigation and a contingency per risk (`03_risk_register.md` table 2.3) | R-14 (12), R-15 (20), R-16 (15), R-17 (16), R-18 (9) |

Technique per test level (applied wherever it fits, each case counted once per level): EP (one invalid value per test), 3-point BVA (below/at/above every limit), decision tables (every rule with >= 2 conditions), state transition (every allowed transition, >= 1 disallowed from each state), use case testing (2 UCs x (1 main + 3 alternative + 4 exception flows)), MCC/MC-DC on the decisions that run on the W2 request path: the conversion precondition P in `LeadDetailView.patch` and the visibility/delete decision V (`get_object` -> `visible_leads_qs`); `has_lead_access` (used only by the kanban serializer) is kept as a secondary decision (`mcc/mcc_tables.md`).

## 3. Roles and area ownership

Solo project: one person holds every role; AI assistants were used as tools under the student's responsibility (disclosed in `09_ai_use_record.md`).

| Role | Holder |
|---|---|
| Test manager (plan, estimation, risks, exit criteria, reports) | 24I-3118 |
| Test analyst / designer, automation engineer, defect triage | 24I-3118 |
| AI assistants (Claude Code main session + 14 subagents, `09_ai_use_record.md` s.2) | tool; outputs reviewed by three independent teacher-agent reviews; student verification demonstrated in the viva (`09_ai_use_record.md` s.5) |

**Area ownership** (brief section 6: every member owns at least one area and is examined on it)

| Area | Owner | Scope | Key artefacts to explain in the viva |
|---|---|---|---|
| (1) Static analysis, white-box, mutation, CI | 24I-3118 | SonarQube, CC hand calculation (`validate_status` 4, `LeadDetailView.patch` 23), unit tests, MCC/MC-DC, mutmut + 17 targeted mutants + 5 rule operators, PR quality gate with 4 team suites | `results/area1_summary.md`, `results/area1_cc_handcalc.md`, `mcc/mcc_tables.md`, `results/area1_mutation_analysis.md`, `.github/workflows/pr-quality-gate.yml`, `ci_scenarios/README.md` |
| (2) API testing and data generation | 24I-3118 | OpenAPI spec, EP/BVA generator, 1181 API tests (863 before review fixes), regeneration demo | `openapi/leads_api.yaml`, `tools/datagen/generate.py`, `results/area2_summary.md`, `results/area2_api_coverage_matrix.md`, `results/area2_regeneration_demo.md`, `results/area2_rca.md` |
| (3a) Use cases, usability, accessibility | 24I-3118 | UC-01/UC-02, 16 Playwright flows, USAB-W1/W2, axe + Lighthouse before/after, a11y fix | `usecases/use_cases.md`, `results/area3a_summary.md`, `results/area3a_a11y_compare.md`, commit `36e7a6a` |
| (3b) Security, performance, recovery | 24I-3118 | access matrix (12), ZAP passive, dependency audit, k6 (4 runs, repeated on a quiet machine), recovery tests | `results/area3b_summary.md`, `results/area3b_security.md`, `results/area3b_perf_targets.md`, `results/area3b_performance.md`, `results/area3b_perf_rerun_note.md` |
| Test management (shared) | 24I-3118 | this folder | `docs/team/mgmt/01..10`, `03_risk_register.csv`, scripts `build_traceability.py`, `build_mgmt_artifacts.py` |

## 4. Test environment

| Item | Value (evidence: `docs/team/README_TEAM.md`, `results/area3b_raw/perf/environment.txt`) |
|---|---|
| Host | Windows 11 Home 10.0.26300, Intel i5-13420H 8C/12T, 32 GB RAM |
| Containers | Docker Engine 29.7.2, Compose v5.5.1 (VM: 12 CPU, 15.4 GiB); services `db` (postgres:16-alpine, RLS), `redis` (redis:7-alpine), `backend` (python:3.12-slim-bookworm, Django 6.1.2 `runserver`, DEBUG on), `frontend` (node:24-slim, SvelteKit dev server :5181) |
| URLs | API http://localhost:8000 (`/healthz/`; OpenAPI at `/schema/`, needs a JWT; Swagger UI `/swagger-ui/`), UI http://localhost:5181 |
| Isolated stacks | perf/recovery: compose project `area3b` (own Postgres volume, API :18000); a11y after-fix: second dev server :5190 |
| Unit test DB | SQLite in-memory (`crm.test_settings`) inside the backend container |

## 5. Test data

| Data | Source | Reset |
|---|---|---|
| Org "SQE Team Org", users `sqe.admin@` (ADMIN), `sqe.user@`, `sqe.user2@` (USER), 3 seed leads | `scripts/team/seed_team_data.py` (synthetic only) | `bash scripts/team/reset_db.sh` (~10 s; `--hard` drops the volume, measured 4 m 40 s) |
| API EP/BVA data: 1041 cases (711 EP, 330 BVA; 958 before review fixes) | generated from `openapi/leads_api.yaml` by `tools/datagen/generate.py` -> `tools/datagen/out/*.json` | regenerated every run |
| e2e / security / perf records | unique synthetic e-mails per test (`e2e.<uuid>@`, `perf.<vu>.<iter>.<uuid>@`) | deleted in teardown (`tracker` safety net, `cleanup_perf_leads.py`) |
| JWTs | upstream `OrgAwareRefreshToken.for_user_and_org` via the seed; real magic link in UC-01-MF | `seed_team_data.sh --tokens` (1 h lifetime) |

## 6. Schedule: planned baseline vs actual

Planned durations = PERT estimates in human-equivalent hours (`02_estimation.md`). The project was **actually executed in one compressed window on 2026-11-24/25** (20:46 to about 02:00, +05:00) by AI workstreams running in parallel; actual times are from the session transcript (`~/.claude/projects/.../0a602797-...jsonl` and `subagents/*.jsonl`, first/last tool call) and the commit log (`git log --date=iso`).

| Phase | Planned order (dependency) | Planned PERT effort (h) | Actual start | Actual end | Actual agent wall-clock |
|---|---|---|---|---|---|
| Repository selection, baseline | 1 | (in setup) | 2026-11-24 20:46 (session start) | 21:09 (commit `95ab5a7`) | 23 min |
| Setup and scope (stack, seed/reset, FR/BR, verification) | 2 (after 1) | 11.0 | 21:10 | 23:11 (last commit `20ef4ac` 23:10) | 122 min (about 1.5 h of it was the first image build on a ~50-90 KB/s link) |
| Area 1 | 3 (after 2; parallel) | 38.5 | 23:12 | 2026-11-25 01:31 (`7a0ef7f`) | 139 min |
| Area 2 | 3 (parallel) | 35.7 | 23:12 | 01:01 (`9dd221f` 01:00) | 108 min |
| Area 3a | 3 (parallel) | 24.0 | 23:12 | 00:42 (`2185619`) | 90 min |
| Area 3b | 3 (parallel) | 20.2 | 23:12 | 01:10 (`148065e` 01:09) | 117 min |
| Test management | 4 (after 3) | 10.3 | 01:32 | 02:01 (`cff515b` 02:00) | 29 min |
| Packaging (CI stack-start fix, PDF, zip) | 5 | not estimated | 02:01 | 02:40 (`e60e5ea` 02:38) | 39 min (transcript) |
| Teacher-agent reviews (lenient, moderate, strict; read-only) | 6 | not estimated | 02:40 | 02:56 | 15 min (three in parallel) |
| Review fixes: Area 1 (unit scope, MCC, mutation, CI) | 7 (unplanned rework) | not estimated | 02:56 | 05:06 (`c80066b`) | 160 min logged (`A1fix` rows) |
| Review fixes: Area 2 / 3a / 3b counts | 7 (unplanned rework) | not estimated | 02:56 | 04:07 (`0cca75c`) | 100 min logged (`A2fix` rows) |
| Performance re-run on a quiet machine | 7 (unplanned rework) | not estimated | 05:07 | 05:20 (`ec6b041`) | 35 min logged (`A3Bfix` rows) |
| Final documentation + packaging pass | 8 | not estimated | 05:20 | see commit log | |
| Pending human steps (push, CI runs, GitHub issues, verification, viva prep) | 9 | not estimated | done 2026-11-29 (push, CI runs, issues); verification: viva | | |

## 7. Entry, exit, suspension and resumption criteria

| Type | Criteria |
|---|---|
| **Entry** | (E1) baseline committed with upstream URL/commit/licence; (E2) stack up, `/healthz/` 200, UI `/login` 200; (E3) seed + reset scripts work; (E4) every FR/BR verified against the running API (`evidence/api_rule_verification.md`: 52 checks, 0 FAIL); (E5) test basis written (`00_system_and_scope.md`); (E6) tool versions recorded. All met on 2026-11-24 by 23:11 (`20ef4ac`). |
| **Exit** | The measurable criteria EC-1..EC-12 and the three release criteria RC-1..RC-3 in `04_exit_criteria.md`. |
| **Suspension** | (S1) stack unhealthy or `/healthz/` fails; (S2) seed/reset fails or leftover test records are found; (S3) a blocking defect stops > 30 % of a suite; (S4) measurement validity lost: shared CPU/DB contention for performance runs, two runs writing the same output files, a mutation tool importing unmutated code. |
| **Resumption** | Cause removed and documented; `reset_db.sh` run; smoke check passes; the affected run is **repeated in full** and the invalid run is kept, labelled, as evidence (never merged into results). Applied: API run 3 discarded -> clean run 4; mutation custom run invalidated (`/app` shadowing) -> re-run with `--tmpfs /app`; perf moved to the isolated `area3b` stack; 8 leftover API test leads removed and a teardown safety net added (`9a87139`); **k6 run set 1 (CPU contention from a mutation container, S4) repeated in full on a quiet machine as run set 2**, set 1 kept labelled as superseded (`results/area3b_perf_rerun_note.md`). |

## 8. Risks to the plan

Project risks R-14..R-18 (test basis, solo resource/compressed schedule, environment, CI not proven on GitHub, flaky evidence) with mitigation and contingency: `03_risk_register.md` table 2.3.

## 9. Tool versions (as used)

| Activity | Tool and version | Evidence |
|---|---|---|
| Unit + coverage | pytest 9.1.1, pytest-django, coverage.py 7.16.2 (branch), Python 3.12.16 in container | `results/area1_pytest_full.txt`, `area1_coverage_scope.xml` |
| Static analysis | SonarQube Community Build 26.11.0.134175, SonarScanner CLI 8.5.0.16571 (both pinned by digest) | `results/area1_sonar_metrics.json`, `area1_raw/sonar/scanner_scope.log` |
| Mutation | mutmut 3.8.1 (Linux container) + 17 targeted mutants + 5 parametric AST rule operators (`tools/mutation/rule_operators.py`) | `results/area1_mutation_analysis.md` s.6 |
| CI | GitHub Actions workflow, actionlint 1.7.12 | `.github/workflows/pr-quality-gate.yml`, `area1_raw/actionlint.txt` |
| API | host Python 3.14.7, pytest 9.1.1, requests 2.34.2, PyYAML 6.0.3, jsonschema 4.26.0, openapi-spec-validator 0.9.0 | `results/area2_raw_output.txt` |
| Browser / e2e | @playwright/test 1.64.0, Chromium | `results/area3a_summary.md`, `README_TEAM.md` |
| Accessibility | axe-core 4.14.1 (@axe-core/playwright), Lighthouse 13.6.0 | `results/area3a_summary.md` |
| Security | OWASP ZAP 2.17.0 (passive), pip-audit 2.10.1 (uv 0.11.33), pnpm audit (pnpm 11.17.0, node 24.22.3) | `results/area3b_summary.md`, `area3b_raw/deps/tool_versions.txt` |
| Performance | Grafana k6 1.4.2 (Docker) | `results/area3b_raw/perf/environment.txt` |
| Management scripts | Python 3.14.7, matplotlib 3.11.2 | `scripts/team/build_traceability.py`, `build_mgmt_artifacts.py` |

## 10. Document history

| Version | Date (+05:00) | Change |
|---|---|---|
| 1.0 | 2026-11-24 23:11 | Scope, requirements, rules, environment, entry criteria (`00_system_and_scope.md`, `README_TEAM.md`, commit `20ef4ac`) |
| 1.1 | 2026-11-24 23:12 | Workstream briefs (scope per area, evidence rules) sent to the four area agents (`prompts/02..05_*_brief.md`) |
| 1.2 | 2026-11-25 02:00 | Test-management update (retrospective): reconstructed plan baseline, risk-based approach, criteria, actual schedule, tool versions; risk ids linked into all defect records |
| 1.3 | 2026-11-25 | After the teacher-review fixes: labelled retrospective, unit-gate scope extended to the W1/W2 view rules, project risks mapped to mitigation/contingency, review and re-run phases added to the schedule, perf re-run recorded as an applied resumption |
