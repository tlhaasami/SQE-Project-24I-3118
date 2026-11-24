#!/usr/bin/env bash
# One command that chains the team's runners in the order they were executed
# for the submission. Each runner was executed individually (raw output under
# docs/team/results/); this wrapper itself was NOT run end to end as one
# command before submission (it takes hours with FULL=1). It overwrites the
# result files with the new run, so commit or stash first and compare.
#
#   bash scripts/team/reproduce_all.sh          # stack, seed, unit, API, e2e, security, recovery, mgmt (~1 h)
#   FULL=1 bash scripts/team/reproduce_all.sh   # + SonarQube, mutation, k6 performance (several hours)
#
# Needs: Docker (Compose v2.24+), Git Bash or Linux, Python 3, Node 24.
set -euo pipefail
cd "$(dirname "$0")/../.."

echo "== stack"
docker compose up -d --build db redis backend frontend
wait_for() {  # wait_for <url> <seconds>
  local t0; t0=$(date +%s)
  until curl -fsS -o /dev/null "$1"; do
    if (( $(date +%s) - t0 >= $2 )); then echo "timeout waiting for $1" >&2; exit 1; fi
    sleep 3
  done
}
wait_for http://localhost:8000/healthz/ 600
wait_for http://localhost:5181/login 600

echo "== seed (resets the team org only)"
bash scripts/team/seed_team_data.sh

echo "== Area 1"
if [[ "${FULL:-0}" == "1" ]]; then
  bash scripts/team/run_all_area1.sh                       # unit sonar mutation lint
else
  STEPS="unit lint" bash scripts/team/run_all_area1.sh
fi

echo "== Area 2"
bash scripts/team/run_api_tests.sh

echo "== Area 3a"
(cd tests/team/e2e && npm install --no-audit --no-fund)
bash scripts/team/run_e2e.sh

echo "== Area 3b"
bash scripts/team/run_security.sh
bash scripts/team/run_recovery.sh
if [[ "${FULL:-0}" == "1" ]]; then bash scripts/team/run_perf.sh; fi

echo "== test management artefacts"
python scripts/team/build_traceability.py
python scripts/team/build_mgmt_artifacts.py
echo "done: compare 'git status' / 'git diff --stat docs/team/results' with the committed evidence"
