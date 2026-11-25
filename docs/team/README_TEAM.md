# SQE team: setup, seed, reset, run

Everything here was executed on Windows 11 (Git Bash) with Docker Desktop. Commands are run from the repository root.

## One-command setup

```bash
docker compose up -d --build db redis backend frontend && bash scripts/team/reset_db.sh
```

* API: http://localhost:8000 (health: `/healthz/`; upstream OpenAPI: `/schema/`, needs `Authorization: Bearer <access token>` (403 without, 200 with; `/api/schema/` is 404); Swagger UI: `/swagger-ui/`; Redoc: `/api/schema/redoc/`; verified 2026-11-25). The upstream schema does not match the API (DEF-A2-013); the test basis is the team spec `openapi/leads_api.yaml`.
* UI: http://localhost:5181
* `celery-worker` / `celery-beat` are not needed for W1/W2 (e-mail tasks are only queued).
* `docker-compose.override.yml` (team addition, auto-loaded) mounts `./tests` -> `/tests` and `./scripts` -> `/scripts` into the backend container.
* The backend entrypoint (`docker/backend/entrypoint.sh`) runs `migrate`, `create_default_admin` (superuser `admin@localhost`, not used by our tests) and `runserver`.

## Test accounts (synthetic, created by the seed)

| Key | E-mail | Role | Org |
|---|---|---|---|
| admin | `sqe.admin@example.com` | ADMIN | SQE Team Org |
| user | `sqe.user@example.com` | USER | SQE Team Org |
| user2 | `sqe.user2@example.com` | USER | SQE Team Org |

There is no password sign-in in BottleCRM (magic link / Google only). Tokens are written to `tests/team/.auth/team_seed.json` (gitignored):
`{"org": {"id", "name"}, "users": {"admin"|"user"|"user2": {"email", "role", "user_id", "profile_id", "access", "refresh"}}, "leads": {"lead_admin", "lead_user", "lead_user_noemail"}}`.
Seeded leads: `lead_admin` (ADMIN's, `seed.admin.lead@example.com`, assigned, p=10), `lead_user` (USER's, `seed.user.lead@example.com`, in process, p=50), `lead_user_noemail` (USER's, no e-mail, assigned, p=0).

## Seed / reset / tokens

```bash
bash scripts/team/seed_team_data.sh            # delete + re-create team org, users, seed leads; mint tokens
bash scripts/team/seed_team_data.sh --tokens   # only mint fresh tokens (access token lives 1 h)
bash scripts/team/reset_db.sh                  # soft reset between runs (= seed_team_data.sh)
bash scripts/team/reset_db.sh --hard           # drop the Postgres volume, re-migrate, re-seed (~5 min, measured 4m40s)
bash scripts/team/magic_link_token.sh <email>  # newest magic-link token (for a real UI sign-in)
node tests/team/e2e/tools/ui_probe.mjs          # (after `cd tests/team/e2e && npm install`) real-browser probe -> docs/team/evidence/ui/
python scripts/team/verify_rules.py            # re-verify FR/BR against the running API -> docs/team/evidence/
```

The soft reset deletes the org "SQE Team Org" (cascade removes every lead, account, contact, opportunity, comment created in it) and the three users, so every run starts from the same state.

## Running the team's tests

Our tests live in `tests/team/` (never in `backend/*/tests`, which is upstream). Config: `tests/team/pytest.ini` (`DJANGO_SETTINGS_MODULE = crm.test_settings`, i.e. upstream's SQLite in-memory test DB, enough for business-logic unit tests; RLS is Postgres-only and out of the unit scope), `tests/team/conftest.py` (puts the backend on `sys.path`, re-exports upstream fixture helpers from `common.testing`: `org_a`, `admin_client`, `user_client`, ...), `tests/team/unit/coverage_scope.cfg` (`branch = True`; the single source of truth of the unit coverage scope = the business-logic module of `00_system_and_scope.md` s.7; the former `tests/team/.coveragerc` was removed in the review fixes because it measured whole files and did not reproduce the gate).

**Working way (verified): inside the backend container** (Python 3.12 + the locked dependencies incl. pytest, pytest-django, pytest-cov):

```bash
docker compose exec -T backend bash -c "cd /tests/team && pytest unit"
docker compose exec -T backend bash -c "cd /tests/team && pytest unit -p no:randomly --cov --cov-config=unit/coverage_scope.cfg --cov-report=term-missing --cov-report=html:/tests/team/reports/coverage --cov-fail-under=100"
```

Notes: use `bash -c`, not `bash -lc` (a login shell drops `/opt/venv/bin` from PATH: `pytest: command not found`). Pass `--cov` **without a path**: `--cov=/app/leads` sets coverage `source`, which overrides the `include` list and reports every file. `pytest.ini` adds `--no-migrations` (schema from models: 3 smoke tests in ~12 s; with `--migrations` the ~400 migrations take ~160 s per session). Observed smoke run: `3 passed`. Observed full run of the documented coverage command (2026-11-25, after the review fixes): 8 in-scope files, **489 statements / 202 branches, 100.00 %**, `Required test coverage of 100% reached` (raw: `docs/team/results/area1_raw/review_fixes/pytest_unit_after.txt`). It is the same command and config as the CI `unit-coverage` job.

HTTP-level API tests (pytest + requests against http://localhost:8000) and Playwright tests run on the host.

Local (host) Python: a venv on the host's Python 3.14 could not install the backend dependencies (`psycopg[binary]` has no wheel for CPython 3.14 / Windows; pip ResolutionImpossible), so the container is the supported way. Not required for anything.

## Versions

| Tool | Version |
|---|---|
| OS | Windows 11 Home 10.0.26300 |
| Docker Engine / client | 29.7.2 / 29.7.2 |
| Docker Compose | v5.5.1 |
| Host Python | 3.14.7 |
| Host Node / npx | v24.18.1 / 11.16.0 |
| Git | 2.55.0.windows.5 |
| Backend image | python:3.12-slim-bookworm, uv 0.11 |
| Postgres / Redis images | postgres:16-alpine / redis:7-alpine |
| Frontend image | node:24-slim, pnpm 11.17.0 |
| Backend runtime (container) | Python 3.12.16, Django 6.1.2, pytest / pytest-django / pytest-cov from `backend/uv.lock` |
| Playwright (host, `tests/team/e2e`) | @playwright/test 1.64.0, Chromium revision 1248 |

## Environment deviations from upstream

* `frontend/pnpm-workspace.yaml`: added `fetchTimeout: 600000`, `fetchRetries: 5`, `networkConcurrency: 4`. The first `docker compose up --build` failed at `pnpm install --frozen-lockfile` with `TimeoutError: The operation was aborted due to timeout` on a slow network. Install behaviour only; no product change.
* `docker-compose.override.yml` added (test mounts).
* `.gitattributes`: `*.sh text eol=lf`. With `core.autocrlf=true` the upstream `docker/backend/entrypoint.sh` was checked out with CRLF and the backend container exited (`set: -: invalid option`, `$'
': command not found`). After adding the attribute the file was re-checked-out with LF and the backend started.
* First build on this machine took ~1.5 h because of a ~50-90 KB/s link (apt + uv + pnpm downloads); subsequent `up` is seconds.

## Index of team documents

| Document | Content |
|---|---|
| `docs/team/00_system_and_scope.md` | system, workflows W1/W2, roles, FR-01..13, BR-01..04, scope of the unit module, setup commands |
| `docs/team/01_endpoints.md` | endpoints and UI routes of W1/W2 |
| `docs/team/evidence/` | FR/BR verification against the live API (52 checks), UI probe screenshots |
| `docs/team/usecases/use_cases.md` | UC-01, UC-02 with flows and flow-to-test traceability |
| `docs/team/mcc/mcc_tables.md` | MCC and MC/DC tables of the real W2 request-path decisions (conversion precondition, visibility / delete) + secondary access decisions |
| `docs/team/results/area1_summary.md` | Area 1: SonarQube, CC, unit coverage, mutation, CI gate |
| `docs/team/results/area1_review_fixes.md` | Area 1 teacher-review findings F1-F5: what changed, before/after numbers, evidence |
| `docs/team/results/area2_summary.md` | Area 2: OpenAPI, generator, API tests, regeneration, API defects + RCA |
| `docs/team/results/area3a_summary.md` | Area 3a: use cases, Playwright, usability, accessibility before/after |
| `docs/team/results/area3b_summary.md` | Area 3b: access matrix, ZAP, dependency audit, k6, recovery |
| `docs/team/defects/DEF-*.md` | 37 defect records, 36 unique (severity, priority, status, triage, risk id, RCA) |
| `docs/team/ci_scenarios/` | documented fix PR and blocked PR (patches, local verification) |
| `docs/team/mgmt/README.md` | test management documents and the **rubric-to-evidence map** for the PDF |
| `docs/team/effort_log.csv` | effort log of every area (reconstructed timestamps, see `mgmt/02_estimation.md`) |
