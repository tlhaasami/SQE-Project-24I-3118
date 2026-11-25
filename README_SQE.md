# TEAM PROJECT: SE3002 Software Quality Engineering, final project

Roll number **24I-3118**, Section **B** (solo). System under test: **BottleCRM (Django-CRM)**, module **Leads**, workflows **W1 create a lead** and **W2 change a lead's status / convert it**.

* Upstream: https://github.com/Django-CRM/Django-CRM (MIT), commit `f63fe8cf22bd818cea45427b48ef59da24206ff1`; our baseline commit `95ab5a7` (only change: `mobile/` removed). See [`UPSTREAM.md`](UPSTREAM.md).
* Final report: `Project_24I-3118_B.pdf` (built by `scripts/team/build_report.py`, submitted next to the zip, not inside the repository).
* Release recommendation: **HOLD** (`docs/team/mgmt/04_exit_criteria.md` s.2, `08_test_completion_report.md` s.7).
* Remaining human steps (public repo, PR runs on GitHub, issues, registration, verification): [`docs/team/mgmt/11_submission_checklist.md`](docs/team/mgmt/11_submission_checklist.md).

## Layout (team additions; everything else is upstream)

| Path | Content |
|---|---|
| `docs/team/00_system_and_scope.md`, `01_endpoints.md`, `README_TEAM.md` | scope, FR/BR, roles, test basis; setup / seed / reset / run commands |
| `docs/team/mgmt/` | test plan, estimation, risk register, exit criteria, traceability, defect log + RCA + Pareto, progress and completion reports, AI-use record (+ verbatim prompts), viva prep, submission checklist; `README.md` = rubric-to-evidence map |
| `docs/team/results/` | raw tool output and per-area summaries (unit, coverage, SonarQube, mutation, API, Playwright, axe, Lighthouse, ZAP, audits, k6, recovery) |
| `docs/team/defects/` | one record per defect (DEF-A1/A2/A3A/A3B-*) |
| `docs/team/ci_scenarios/` | documented fix PR and blocked PR (patches, local verification), CI dry run |
| `docs/team/usecases/`, `docs/team/mcc/` | use cases UC-01/UC-02; MCC and MC/DC tables |
| `docs/team/tool_versions.md` | tool versions from real `--version` output (`scripts/team/tool_versions.sh`) |
| `docs/team/links.yaml`, `docs/team/report/` | links and screenshots used by the PDF build |
| `tests/team/` | the team's tests: `unit/` (pytest), `api/` (pytest + requests), `e2e/` (Playwright), `security/`, `perf/` (k6 + recovery) |
| `openapi/leads_api.yaml`, `tools/datagen/` | team OpenAPI spec; EP/BVA test-data generator and its output |
| `tools/mutation/`, `tools/sonar/` | mutmut setup + 17 custom operators + score gate; SonarQube scan scripts |
| `scripts/team/` | runners: `seed_team_data.sh`, `reset_db.sh`, `run_all_area1.sh`, `run_api_tests.sh`, `run_e2e.sh`, `run_security.sh`, `run_perf.sh`, `run_recovery.sh`, `ci_api.sh`, `build_traceability.py`, `build_mgmt_artifacts.py`, `build_report.py`, `make_submission.sh`, `reproduce_all.sh` |
| `.github/workflows/pr-quality-gate.yml` | PR quality gate: unit + 100 % coverage, SonarQube gate + scope metric check, mutation (mutmut >= 98 %, targeted 100 %, rule operators >= 99 %), team suites api / e2e / security / recovery (matrix, REQUIRED list), `merge-gate`, deploy |
| `docker-compose.override.yml`, `docker-compose.sonar.yml` | team compose additions (test mounts; SonarQube server) |

## Reproduce

```bash
# 1. start + seed (Docker Desktop / Docker Engine with Compose v2.24+)
docker compose up -d --build db redis backend frontend
bash scripts/team/seed_team_data.sh            # reset + seed the synthetic org, users, leads; mint tokens
# 2. everything in one command (each runner can also be run alone; see docs/team/README_TEAM.md)
bash scripts/team/reproduce_all.sh             # FULL=1 adds SonarQube, mutation and k6 (hours)
# 3. reset between runs
bash scripts/team/reset_db.sh                  # soft reset; --hard drops the Postgres volume
# 4. report and package
.venv-report/Scripts/python scripts/team/build_report.py   # (venv: pip install markdown pyyaml pymupdf matplotlib)
bash scripts/team/make_submission.sh
```

`reproduce_all.sh` chains the runners that produced the committed evidence; it was not itself executed end to end as a single command before submission. The CI path (`scripts/team/ci_api.sh`) was dry-run from a clean checkout (`docs/team/ci_scenarios/README.md` s.4).
