#!/usr/bin/env bash
# Area 2 API & integration tests for CI (GitHub Actions "team-suites" job,
# ubuntu runner) - self-contained: starts its own stack, waits, seeds, tests.
#
#   bash scripts/team/ci_api.sh
#
# Steps
#   1. start db + redis + backend under a DEDICATED compose project
#      (default "sqe-ci"; never the developer stack "repo")
#   2. wait for <A2_API>/healthz/ - FAILS after CI_HEALTH_TIMEOUT seconds
#      (backend log is printed; no silent fall-through)
#   3. validate openapi/leads_api.yaml
#   4. seed the empty CI database (scripts/team/seed_team_data.sh -> org, two
#      roles, tokens, sample leads)
#   5. regenerate EP/BVA data from the spec + generator unit tests
#   6. the FULL API suite (863 tests) - strict xfail: an unexpected XPASS fails
#   7. report (docs/team/results/area2_api_report.md on the runner; uploaded as
#      a workflow artifact, never committed from CI)
# Any failing command fails the script (set -euo pipefail).
#
# Why the full suite and not a subset in CI: the brief requires "all tests" on
# every pull request; the full run took 946 s locally (Windows + Docker
# Desktop, docs/team/results/area2_raw_output.txt), which fits the job's
# 60-minute timeout and runs in parallel with the sonarqube and mutation jobs.
# A smaller "smoke" subset would leave generated EP/BVA cases unguarded, and
# those are exactly the cases a changed spec / business rule breaks.
#
# Environment (all optional; the defaults are what GitHub Actions uses):
#   CI_PROJECT         compose project name                 (sqe-ci)
#   CI_COMPOSE_FILES   space-separated compose files        (docker-compose.yml docker-compose.override.yml)
#   A2_API             API base URL seen from the host      (http://localhost:8000)
#   CI_HEALTH_TIMEOUT  seconds to wait for /healthz/        (420)
#   CI_NO_BUILD=1      reuse an already built image (local dry runs)
#   CI_TEARDOWN=1      `down -v` the project at the end (local dry runs)
# A local dry run that does not touch the developer stack is documented in
# docs/team/ci_scenarios/README.md section 4.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
RES="docs/team/results"
mkdir -p "$RES"

PROJECT="${CI_PROJECT:-sqe-ci}"
FILES="${CI_COMPOSE_FILES:-docker-compose.yml docker-compose.override.yml}"
COMPOSE=(docker compose -p "$PROJECT")
for f in $FILES; do COMPOSE+=(-f "$f"); done
export A2_API="${A2_API:-http://localhost:8000}"
# seed_team_data.sh (and the token re-mint inside the API tests) must exec into
# the SAME project, so pass the exact compose command down.
export TEAM_COMPOSE="${COMPOSE[*]}"
HEALTH_TIMEOUT="${CI_HEALTH_TIMEOUT:-420}"

on_exit() {
  local rc=$?
  set +e   # diagnostics below must not change the exit code we return
  if [[ $rc -ne 0 ]]; then
    echo "::error::ci_api.sh failed (exit $rc); compose state and backend log tail follow"
    "${COMPOSE[@]}" ps
    "${COMPOSE[@]}" logs --no-color --tail 200 backend
  fi
  if [[ "${CI_TEARDOWN:-0}" == "1" ]]; then
    "${COMPOSE[@]}" down -v --remove-orphans
  fi
  exit "$rc"
}
trap on_exit EXIT

echo "== 1. start stack (project $PROJECT, files: $FILES) =="
BUILD=(--build)
[[ "${CI_NO_BUILD:-0}" == "1" ]] && BUILD=()
"${COMPOSE[@]}" up -d "${BUILD[@]}" db redis backend

echo "== 2. wait for $A2_API/healthz/ (timeout ${HEALTH_TIMEOUT}s) =="
T0=$(date +%s)
until curl -fsS -o /dev/null "$A2_API/healthz/"; do
  if (( $(date +%s) - T0 >= HEALTH_TIMEOUT )); then
    echo "::error::backend not healthy after ${HEALTH_TIMEOUT}s"
    exit 1
  fi
  sleep 3
done
echo "backend healthy after $(( $(date +%s) - T0 ))s"

echo "== 3. python deps + validate spec =="
python -m pip install --quiet pytest requests PyYAML jsonschema openapi-spec-validator
python -c "import sys, importlib.metadata as m; print('python', sys.version.split()[0]); [print(p, m.version(p)) for p in ('pytest','requests','PyYAML','jsonschema','openapi-spec-validator')]"
python - <<'PY'
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename
d, _ = read_from_filename("openapi/leads_api.yaml")
validate(d)
print("openapi/leads_api.yaml valid")
PY

echo "== 4. seed (fresh CI DB: org, users, tokens, sample leads) =="
bash scripts/team/seed_team_data.sh

echo "== 5. generate EP/BVA data + generator unit tests =="
python tools/datagen/generate.py
python -m pytest tools/datagen/tests -q -p no:cacheprovider --junitxml="$RES/area2_datagen_junit.xml"

echo "== 6. API & integration tests (full suite) =="
START=$(date +%s)
(cd tests/team/api && python -m pytest -q -rfEX --junitxml="../../../$RES/area2_api_junit.xml")
echo "API tests wall time: $(( $(date +%s) - START )) s"

echo "== 7. report =="
python tests/team/api/make_report.py
echo "ci_api.sh: all API checks passed"
