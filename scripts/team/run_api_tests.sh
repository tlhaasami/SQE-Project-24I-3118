#!/usr/bin/env bash
# Area 2: API & integration tests, one command.
#
#   bash scripts/team/run_api_tests.sh            # full run
#   bash scripts/team/run_api_tests.sh -k create  # extra pytest args are passed through
#
# Steps: venv (tests/team/api/.venv) -> validate openapi/leads_api.yaml ->
# mint fresh JWTs -> regenerate EP/BVA data from the spec -> generator unit
# tests -> API tests (junit xml) -> human-readable report.
# Output: docs/team/results/area2_api_junit.xml, area2_datagen_junit.xml,
#         area2_api_report.md, area2_raw_output.txt (everything printed here).
# Requires the running stack (API http://localhost:8000). Never resets data.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
RES="docs/team/results"
mkdir -p "$RES"
RAW="$RES/area2_raw_output.txt"

main() {
  echo "== area2 run $(date '+%Y-%m-%d %H:%M:%S %z') on $(uname -s) =="
  echo "git: $(git rev-parse --short HEAD) $(git log -1 --format=%s | cut -c1-80)"
  VENV="tests/team/api/.venv"
  if [[ ! -d "$VENV" ]]; then
    python -m venv --system-site-packages "$VENV" || return 1
  fi
  if [[ -x "$VENV/Scripts/python.exe" ]]; then PY="$VENV/Scripts/python.exe"; else PY="$VENV/bin/python"; fi
  "$PY" -c "import pytest, requests, yaml, jsonschema, openapi_spec_validator" 2>/dev/null \
    || "$PY" -m pip install -q pytest requests PyYAML jsonschema openapi-spec-validator || return 1
  "$PY" -c "import sys, importlib.metadata as m; print('python', sys.version.split()[0]); [print(p, m.version(p)) for p in ('pytest','requests','PyYAML','jsonschema','openapi-spec-validator')]"

  echo "== 1. validate spec =="
  "$PY" - <<'PY' || return 1
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename
d, _ = read_from_filename("openapi/leads_api.yaml")
validate(d)
print("openapi/leads_api.yaml: valid OpenAPI", d["openapi"], "-", len(d["paths"]), "paths")
PY

  echo "== 2. fresh tokens =="
  bash scripts/team/seed_team_data.sh --tokens || return 1

  echo "== 3. generate EP/BVA data from the spec =="
  "$PY" tools/datagen/generate.py || return 1

  echo "== 4. generator unit tests =="
  "$PY" -m pytest tools/datagen/tests -q -p no:cacheprovider --junitxml="$RES/area2_datagen_junit.xml"
  GEN_RC=$?

  echo "== 5. API & integration tests =="
  START=$(date +%s)
  (cd tests/team/api && A2_FULL_RUN=1 "../../../$PY" -m pytest -q -rfEX \
      --junitxml="../../../$RES/area2_api_junit.xml" "$@")
  API_RC=$?
  echo "API tests wall time: $(( $(date +%s) - START )) s, exit code $API_RC"

  echo "== 6. report =="
  "$PY" tests/team/api/make_report.py || true
  echo "generator unit tests exit=$GEN_RC, API tests exit=$API_RC"
  [[ $GEN_RC -eq 0 && $API_RC -eq 0 ]]
}

main "$@" 2>&1 | tee "$RAW"
exit "${PIPESTATUS[0]}"
