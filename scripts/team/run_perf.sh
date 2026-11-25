#!/usr/bin/env bash
# Area 3b - k6 load runs for POST /api/leads/ on the ISOLATED stack.
# Targets (committed before the runs): docs/team/results/area3b_perf_targets.md
#
#   bash scripts/team/run_perf.sh
#
# 4 runs, interleaved so slow drift of the host affects both workloads alike:
#   wl1_runA (1 VU), wl5_runA (5 VUs), wl1_runB (1 VU), wl5_runB (5 VUs)
# each: 10 s ramp-up + 70 s steady window (metrics from the steady window only).
# Before every run all perf.* leads are deleted (same starting data); the DB
# state before/after is recorded. Raw output -> docs/team/results/area3b_raw/perf/
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export MSYS_NO_PATHCONV=1
OUT="${PERF_OUT:-$ROOT/docs/team/results/area3b_raw/perf}"   # rerun: PERF_OUT=.../area3b_raw/perf_rerun
mkdir -p "$OUT"
K6_IMG="${K6_IMG:-grafana/k6:1.4.2}"
COMPOSE=(docker compose -p area3b -f tests/team/perf/docker-compose.area3b.yml)
WIN_ROOT="$(pwd -W 2>/dev/null || pwd)"
RUNS="${RUNS:-wl1_runA:1 wl5_runA:5 wl1_runB:1 wl5_runB:5}"
log() { echo "[$(date '+%F %T')] $*" | tee -a "$OUT/run_perf_console.txt"; }

"${COMPOSE[@]}" up -d >/dev/null 2>&1
for _ in $(seq 1 200); do [ "$(curl -s -o /dev/null -w '%{http_code}' http://localhost:18000/healthz/)" = 200 ] && break; sleep 3; done
log "isolated stack healthy: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:18000/healthz/)"

# Seed the isolated DB once (same seed as the team stack; isolated project only).
if [ "${SKIP_SEED:-0}" != "1" ]; then
  "${COMPOSE[@]}" exec -T backend python manage.py shell < scripts/team/seed_team_data.py \
    | sed -n '/TEAM_SEED_JSON_BEGIN/,/TEAM_SEED_JSON_END/p' | grep -v '"access"\|"refresh"' > "$OUT/isolated_seed_output.txt"
  log "isolated stack seeded"
fi

# ---------------------------------------------------------------- environment
{
  echo "date: $(date -Is)"
  echo "app git commit: $(git rev-parse HEAD)  (baseline upstream f63fe8cf)"
  echo "host OS: $(powershell -NoProfile -c '(Get-CimInstance Win32_OperatingSystem).Caption + " " + (Get-CimInstance Win32_OperatingSystem).Version' 2>/dev/null | tr -d '\r')"
  echo "CPU: $(powershell -NoProfile -c '$p=Get-CimInstance Win32_Processor; $p.Name + " | cores " + $p.NumberOfCores + " | logical " + $p.NumberOfLogicalProcessors' 2>/dev/null | tr -d '\r')"
  echo "RAM (host bytes): $(powershell -NoProfile -c '(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory' 2>/dev/null | tr -d '\r')"
  echo "docker: $(docker version --format 'server {{.Server.Version}} client {{.Client.Version}}')"
  echo "docker VM: $(docker info --format 'NCPU {{.NCPU}} MemTotal {{.MemTotal}} {{.OperatingSystem}} kernel {{.KernelVersion}}')"
  if [ -n "${K6_BIN:-}" ]; then echo "k6: host binary $K6_BIN  $("$K6_BIN" version 2>&1 | head -1) -> http://localhost:18000"; else echo "k6 image: $K6_IMG  $(docker run --rm "$K6_IMG" version 2>&1 | head -1) -> http://backend:8000 on network area3b_default"; fi
  echo "backend image: $(docker image inspect repo-backend:latest --format '{{.Id}} created {{.Created}}')"
  echo "backend runtime: $("${COMPOSE[@]}" exec -T backend python -c 'import sys,django; print("Python", sys.version.split()[0], "Django", django.get_version())')"
  echo "server: Django runserver (DEBUG=True, CONN_MAX_AGE=0) - documented dev deployment, same as the team stack"
  echo "other containers running on the host during the runs:"
  docker ps --format '  {{.Names}} ({{.Image}}) {{.Status}}'
} > "$OUT/environment.txt" 2>&1
log "environment recorded"

mint_user_token() {
  "${COMPOSE[@]}" exec -T backend python manage.py shell < scripts/team/mint_tokens.py \
    | sed -n '/TEAM_SEED_JSON_BEGIN/,/TEAM_SEED_JSON_END/p' | sed '1d;$d' \
    | python -c 'import json,sys; print(json.load(sys.stdin)["users"]["user"]["access"])'
}
db_state() { "${COMPOSE[@]}" exec -T backend python manage.py shell < tests/team/perf/cleanup_perf_leads.py | grep AREA3B_DB_STATE; }

for spec in $RUNS; do
  RUN="${spec%%:*}"; VUS="${spec##*:}"
  log "=== $RUN (VUs=$VUS) ==="
  log "before (cleanup): $(db_state)"
  TOKEN="$(mint_user_token)"
  docker stats --no-stream --format '{{.Name}} cpu={{.CPUPerc}} mem={{.MemUsage}}' > "$OUT/${RUN}_docker_stats_before.txt" 2>&1
  START=$(date -Is)
  # host load sampling (rerun): CPU % every 15 s while k6 runs
  ( while true; do echo "$(date -Is) host_cpu_pct=$(powershell -NoProfile -c '(Get-CimInstance Win32_Processor).LoadPercentage' 2>/dev/null | tr -d '')" >> "$OUT/${RUN}_host_load_during.txt"; sleep 15; done ) &
  SAMPLER=$!
  echo "$(date -Is) host_cpu_pct=$(powershell -NoProfile -c '(Get-CimInstance Win32_Processor).LoadPercentage' 2>/dev/null | tr -d '')" > "$OUT/${RUN}_host_load_before.txt"
  if [ -n "${K6_BIN:-}" ]; then
    # Fallback when the grafana/k6 image cannot be pulled: the official k6 OSS
    # binary of the same version on the host, against the published port.
    ( cd "$OUT" && BASE_URL=http://localhost:18000 TOKEN="$TOKEN" VUS="$VUS" RUN_ID="$RUN" OUT_DIR=. \
      "$K6_BIN" run --quiet "$ROOT/tests/team/perf/create_lead.js" --out "json=${RUN}_points.json.gz" ) > "$OUT/${RUN}_k6_stdout.txt" 2>&1
  else
    docker run --rm --network area3b_default \
      -v "$WIN_ROOT/tests/team/perf:/scripts:ro" -v "$(cd "$OUT" && (pwd -W 2>/dev/null || pwd)):/out" \
      -e BASE_URL=http://backend:8000 -e TOKEN="$TOKEN" -e VUS="$VUS" -e RUN_ID="$RUN" -e OUT_DIR=/out \
      "$K6_IMG" run --quiet /scripts/create_lead.js --out "json=/out/${RUN}_points.json.gz" > "$OUT/${RUN}_k6_stdout.txt" 2>&1
  fi
  RC=$?
  kill $SAMPLER 2>/dev/null; docker stats --no-stream --format '{{.Name}} cpu={{.CPUPerc}} mem={{.MemUsage}}' > "$OUT/${RUN}_docker_stats_after.txt" 2>&1
  log "$RUN k6 exit $RC (99 = a threshold/limit was crossed), $START -> $(date -Is)"
  cat "$OUT/${RUN}_summary.txt" 2>/dev/null | tee -a "$OUT/run_perf_console.txt"
  log "after run (cleanup): $(db_state)"
done

python tests/team/perf/perf_report.py "$(cd "$OUT" && (pwd -W 2>/dev/null || pwd))" | tee -a "$OUT/run_perf_console.txt"
log "done"
