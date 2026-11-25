#!/usr/bin/env bash
# Area 1: SonarQube analysis, metrics export and quality gate (local or CI).
#
#   bash tools/sonar/run_sonar.sh            # from the repository root
#
# Steps
#  1. start SonarQube Community (docker-compose.sonar.yml, own compose project)
#  2. set the admin password (fresh server), mint an analysis token
#  3. create the quality gate "Area1 Leads Gate" (conditions below) and two
#     projects: sqe-crm-backend (whole backend) and sqe-crm-leads-scope
#     (the business-logic files of docs/team/00_system_and_scope.md s.7)
#  4. scan both with sonarsource/sonar-scanner-cli, our coverage.xml imported,
#     tests/team as test code
#  5. export metrics/issues/hotspots via the web API to
#     docs/team/results/area1_sonar_metrics.json (+ raw API dumps)
#  6. cyclomatic/cognitive complexity per function for the CC hand-calc via a
#     probe project with rules S1541/S3776 at threshold 1/0
#  7. read the gate status of the in-scope project from the API; exit 1 unless
#     it is OK (this exit code is the CI gate)
#
# Inputs: docs/team/results/area1_coverage_all.xml (coverage.py Cobertura XML,
# produced by scripts/team/run_all_area1.sh or the CI unit job).
# Env: SONAR_PORT (9000), SONAR_ADMIN_PASSWORD (local throw-away server),
#      GATE_ONLY=1 to skip the CC probe.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
HOST_PATH="$( (pwd -W 2>/dev/null) || pwd)"   # Docker Desktop on Windows needs B:/...
export MSYS_NO_PATHCONV=1
PORT="${SONAR_PORT:-9000}"
URL="http://localhost:${PORT}"
# Default is a placeholder for a fresh, local, throw-away server; set SONAR_ADMIN_PASSWORD to reuse an
# existing server volume. (The value used on 2026-11-24/25 was a local-only throw-away for the now-stopped
# area1-sonar container; it was replaced by this placeholder on 2026-11-25 and is still in git history.)
ADMIN_PW="${SONAR_ADMIN_PASSWORD:-Local-Only-Placeholder-Sonar-1!}"
OUT="docs/team/results"
RAW="$OUT/area1_raw/sonar"
mkdir -p "$RAW"
PY="${PY:-$(command -v python3 || command -v python)}"   # on Windows: PY=python
# Pinned by digest (review fix F5 iii): SonarScanner CLI 8.5.0.16571, the image measured on 2026-11-25.
SCANNER_IMAGE="${SCANNER_IMAGE:-sonarsource/sonar-scanner-cli@sha256:8bb84373f00346f9a579adb7ccb2999f8cd050ab7167fa9ae08a16069de03c84}"
GATE="Area1 Leads Gate"
SCOPE_FILES="backend/leads/workflow.py,backend/leads/access.py,backend/leads/updates.py,backend/leads/services.py,backend/leads/source_rules.py,backend/leads/serializer.py,backend/common/permissions.py,backend/leads/views/lead_views.py"

log() { echo "[$(date -u +%H:%M:%S)] $*"; }

# ---------------------------------------------------------------- 1. server
docker compose -f docker-compose.sonar.yml -p area1-sonar up -d
log "waiting for SonarQube at $URL"
for _ in $(seq 1 120); do
  status="$(curl -s "$URL/api/system/status" | "$PY" -c 'import sys,json; print(json.load(sys.stdin).get("status",""))' 2>/dev/null || echo "")"
  if [ "$status" = "UP" ]; then break; fi
  sleep 5
done
if [ "$status" != "UP" ]; then echo "SonarQube did not come up (last status: '$status')"; exit 1; fi
curl -s "$URL/api/server/version" > "$RAW/server_version.txt"
log "SonarQube $(cat "$RAW/server_version.txt") is UP"

# ---------------------------------------------------------------- 2. auth
AUTH="admin:${ADMIN_PW}"
valid="$(curl -s -u "$AUTH" "$URL/api/authentication/validate" | "$PY" -c 'import sys,json; print(json.load(sys.stdin)["valid"])')"
if [ "$valid" != "True" ]; then
  log "fresh server: changing the default admin password"
  # The HTTP code is printed and the result verified by validating the new
  # credentials (a second run would get 401 here: already changed).
  curl -s -o /dev/null -w "change_password HTTP %{http_code}\n" -u admin:admin -X POST \
    "$URL/api/users/change_password" \
    --data-urlencode "login=admin" --data-urlencode "previousPassword=admin" \
    --data-urlencode "password=${ADMIN_PW}"
  valid="$(curl -s -u "$AUTH" "$URL/api/authentication/validate" | "$PY" -c 'import sys,json; print(json.load(sys.stdin)["valid"])')"
  if [ "$valid" != "True" ]; then echo "could not set the admin password"; exit 1; fi
fi
api() { curl -sf -u "$AUTH" "$@"; }
TOKEN="$(api -X POST "$URL/api/user_tokens/generate" --data-urlencode "name=area1-$(date +%s)-$RANDOM" \
  | "$PY" -c 'import sys,json; print(json.load(sys.stdin)["token"])')"

# ---------------------------------------------------------------- 3. gate + projects
# Thresholds and their justification: docs/team/results/area1_sonar_analysis.md
"$PY" tools/sonar/setup_gate.py "$URL" "$AUTH" "${SCOPE_COVERAGE_MIN:-76}"
for key in sqe-crm-backend sqe-crm-leads-scope; do
  exists="$(api "$URL/api/projects/search?projects=$key" | "$PY" -c 'import sys,json; print(len(json.load(sys.stdin)["components"]))')"
  if [ "$exists" = "0" ]; then
    api -X POST "$URL/api/projects/create" --data-urlencode "project=$key" --data-urlencode "name=$key" > /dev/null
  fi
done
# The strict gate applies to the in-scope project. The whole backend is
# reported (upstream code we do not own) against Sonar way, informational.
api -X POST "$URL/api/qualitygates/select" --data-urlencode "projectKey=sqe-crm-leads-scope" \
  --data-urlencode "gateName=$GATE" > /dev/null

# ---------------------------------------------------------------- 4. scans
"$PY" tools/sonar/normalize_coverage.py "$OUT/area1_coverage_all.xml" "$OUT/area1_coverage_sonar.xml"

scan() { # $1 = log name, rest = extra -D properties. The scanner's exit code
          # is the analysis upload result; the gate is read afterwards (wait_ce).
  local name="$1"; shift
  docker run --rm --network area1-sonar-net \
    -e SONAR_HOST_URL="http://area1-sonarqube:9000" -e SONAR_TOKEN="$TOKEN" \
    --mount "type=bind,source=${HOST_PATH},target=/usr/src" \
    "$SCANNER_IMAGE" -Dsonar.working.directory=/tmp/scannerwork "$@" > "$RAW/scanner_${name}.log" 2>&1
  tail -n 5 "$RAW/scanner_${name}.log"
}
wait_ce() { # $1 = project key: wait until its background task is processed
  for _ in $(seq 1 120); do
    st="$(api "$URL/api/ce/component?component=$1" | "$PY" -c 'import sys,json; d=json.load(sys.stdin); print("PENDING" if d["queue"] else d.get("current",{}).get("status","NONE"))')"
    if [ "$st" != "PENDING" ] && [ "$st" != "NONE" ]; then echo "$st"; return 0; fi
    sleep 3
  done
  echo "TIMEOUT"
}

if [ "${SKIP_SCANS:-0}" != "1" ]; then   # SKIP_SCANS=1: re-export an existing analysis
  log "scan 1/2: whole backend (reported, Sonar way gate)"
  scan backend
  log "backend analysis task: $(wait_ce sqe-crm-backend)"

  log "scan 2/2: business-logic scope (Area1 Leads Gate)"
  scan scope -Dsonar.projectKey=sqe-crm-leads-scope -Dsonar.projectName=sqe-crm-leads-scope     -Dsonar.inclusions="$SCOPE_FILES"
  log "scope analysis task: $(wait_ce sqe-crm-leads-scope)"
fi

# ---------------------------------------------------------------- 5. export
"$PY" tools/sonar/export_metrics.py "$URL" "$AUTH" "$OUT/area1_sonar_metrics.json" "$RAW"

# ---------------------------------------------------------------- 6. CC probe
if [ "${GATE_ONLY:-0}" != "1" ]; then
  log "CC probe: per-function cyclomatic (S1541>1) and cognitive (S3776>0) on serializer.py"
  prof_exists="$(api "$URL/api/qualityprofiles/search?language=py" | "$PY" -c "import sys,json; print(any(p['name']=='area1-cc-probe' for p in json.load(sys.stdin)['profiles']))")"
  if [ "$prof_exists" != "True" ]; then
    api -X POST "$URL/api/qualityprofiles/create" --data-urlencode "language=py" --data-urlencode "name=area1-cc-probe" > /dev/null
    PKEY="$(api "$URL/api/qualityprofiles/search?language=py" | "$PY" -c "import sys,json; print([p['key'] for p in json.load(sys.stdin)['profiles'] if p['name']=='area1-cc-probe'][0])")"
    api -X POST "$URL/api/qualityprofiles/activate_rule" --data-urlencode "key=$PKEY" \
      --data-urlencode "rule=python:FunctionComplexity" --data-urlencode "params=maximumFunctionComplexityThreshold=1" > /dev/null
    api -X POST "$URL/api/qualityprofiles/activate_rule" --data-urlencode "key=$PKEY" \
      --data-urlencode "rule=python:S3776" --data-urlencode "params=threshold=0" > /dev/null
    api -X POST "$URL/api/projects/create" --data-urlencode "project=area1-cc-probe" --data-urlencode "name=area1-cc-probe" > /dev/null
    api -X POST "$URL/api/qualityprofiles/add_project" --data-urlencode "language=py" \
      --data-urlencode "qualityProfile=area1-cc-probe" --data-urlencode "project=area1-cc-probe" > /dev/null
  fi
  scan ccprobe -Dsonar.projectKey=area1-cc-probe -Dsonar.projectName=area1-cc-probe \
    -Dsonar.inclusions="backend/leads/serializer.py,backend/leads/access.py,backend/leads/source_rules.py,backend/leads/updates.py,backend/leads/services.py,backend/common/permissions.py,backend/leads/views/lead_views.py" \
    -Dsonar.python.coverage.reportPaths=
  log "cc probe task: $(wait_ce area1-cc-probe)"
  api "$URL/api/issues/search?componentKeys=area1-cc-probe&rules=python:FunctionComplexity,python:S3776&ps=500" | "$PY" -c "import sys,json; s=lambda o: {k: s(v) for k, v in o.items() if k not in ('author', 'assignee')} if isinstance(o, dict) else ([s(v) for v in o] if isinstance(o, list) else o); json.dump(s(json.load(sys.stdin)), sys.stdout, indent=1)" > "$RAW/cc_probe_issues.json"
  "$PY" tools/sonar/cc_probe_table.py "$RAW/cc_probe_issues.json" > "$OUT/area1_sonar_function_complexity.md"
fi

# ---------------------------------------------------------------- 7. gate verdict
api "$URL/api/qualitygates/project_status?projectKey=sqe-crm-leads-scope" > "$RAW/gate_scope.json"
api "$URL/api/qualitygates/project_status?projectKey=sqe-crm-backend" > "$RAW/gate_backend.json"
backend_gate="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["projectStatus"]["status"])' "$RAW/gate_backend.json")"
scope_gate="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["projectStatus"]["status"])' "$RAW/gate_scope.json")"
log "quality gate: sqe-crm-leads-scope=$scope_gate (decides), sqe-crm-backend=$backend_gate (reported)"
"$PY" tools/sonar/print_gate.py "$RAW/gate_scope.json"
# The in-scope gate decides; the whole-backend (upstream) result is reported only.
if [ "$scope_gate" != "OK" ]; then
  echo "Quality gate FAILED for sqe-crm-leads-scope"
  exit 1
fi
echo "Quality gate passed for sqe-crm-leads-scope"

# ---------------------------------------------------------------- 8. explicit metric check
# Compensating control for the ephemeral CI server (every CI analysis is a
# first analysis, so the gate's new-code conditions are not applied there):
# read the scope measures from the API and fail unless every threshold holds.
"$PY" tools/sonar/check_scope_metrics.py "$URL" "$AUTH" sqe-crm-leads-scope \
  "${SCOPE_COVERAGE_MIN:-76}" "$RAW/scope_metrics_check.json"
