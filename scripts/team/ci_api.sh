#!/usr/bin/env bash
# Area 2 API tests for CI (GitHub Actions, ubuntu runner).
#
# Assumes the stack is started by the workflow:
#   docker compose up -d --build db redis backend
# Seeds a fresh org (CI database is empty), then runs the same pipeline as
# scripts/team/run_api_tests.sh with the runner's python. Fails (exit != 0) on
# any failing test, any unexpected XPASS (strict xfail: a known defect was
# fixed and its record must be updated) or an invalid spec.
#
#   bash scripts/team/ci_api.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
RES="docs/team/results"
mkdir -p "$RES"

python -m pip install --quiet pytest requests PyYAML jsonschema openapi-spec-validator

python - <<'PY'
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename
d, _ = read_from_filename("openapi/leads_api.yaml")
validate(d)
print("openapi/leads_api.yaml valid")
PY

for _ in $(seq 1 120); do
  curl -fsS -o /dev/null http://localhost:8000/healthz/ && break
  sleep 2
done

bash scripts/team/seed_team_data.sh          # fresh CI DB: create org, users, tokens
python tools/datagen/generate.py
python -m pytest tools/datagen/tests -q -p no:cacheprovider --junitxml="$RES/area2_datagen_junit.xml"
cd tests/team/api
A2_FULL_RUN=1 python -m pytest -q -rfEX --junitxml="../../../$RES/area2_api_junit.xml"
cd "$ROOT"
python tests/team/api/make_report.py
