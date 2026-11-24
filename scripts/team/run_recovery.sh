#!/usr/bin/env bash
# Area 3b - controlled failure-and-recovery tests (reproducible).
#
#   bash scripts/team/run_recovery.sh
#
# Part 1 (test double, in-process): tests/team/perf/recovery/ run with pytest
#   inside the team backend container on the SQLite in-memory test database
#   (real Django/DRF/ORM, commits for real with transaction=True). The shared
#   Postgres data is never touched.
# Part 2 (real dependency outage): tests/team/perf/isolated/ run with host
#   pytest against the ISOLATED compose project "area3b" (API :18000): Postgres
#   and then Redis are really stopped before the write and started again.
# Raw output -> docs/team/results/area3b_raw/recovery/
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export MSYS_NO_PATHCONV=1
OUT="$ROOT/docs/team/results/area3b_raw/recovery"
mkdir -p "$OUT"
COMPOSE=(docker compose -p area3b -f tests/team/perf/docker-compose.area3b.yml)
log() { echo "[$(date '+%F %T')] $*" | tee -a "$OUT/run_recovery_console.txt"; }

log "part 1: test-double recovery tests (backend container, SQLite test DB); git $(git rev-parse --short HEAD)"
docker compose exec -T backend bash -c \
  "cd /tests/team && pytest perf/recovery -v -s -rA --junitxml=/tests/team/perf/recovery/.junit_test_double.xml" \
  > "$OUT/test_double_pytest_output.txt" 2>&1
RC1=$?
mv -f tests/team/perf/recovery/.junit_test_double.xml "$OUT/test_double_junit.xml" 2>/dev/null
grep -E "PASSED|FAILED|XFAIL|XPASS|ERROR|RECOVERY|passed|failed" "$OUT/test_double_pytest_output.txt" | grep -v "^E " | tee -a "$OUT/run_recovery_console.txt"
log "part 1 exit $RC1"

log "part 2: real outage on the isolated stack (area3b)"
"${COMPOSE[@]}" up -d >/dev/null 2>&1
for _ in $(seq 1 200); do [ "$(curl -s -o /dev/null -w '%{http_code}' http://localhost:18000/healthz/)" = 200 ] && break; sleep 3; done
if ! "${COMPOSE[@]}" exec -T backend python manage.py shell -c "from common.models import Org; import sys; sys.exit(0 if Org.objects.filter(name='SQE Team Org').exists() else 1)" >/dev/null 2>&1; then
  "${COMPOSE[@]}" exec -T backend python manage.py shell < scripts/team/seed_team_data.py > /dev/null
  log "isolated stack seeded"
fi
python -m pytest -c tests/team/perf/isolated/pytest.ini tests/team/perf/isolated -v -s -rA \
  --junitxml="$(cd "$OUT" && (pwd -W 2>/dev/null || pwd))/isolated_stack_junit.xml" > "$OUT/isolated_stack_pytest_output.txt" 2>&1
RC2=$?
grep -E "PASSED|FAILED|ERROR|\[recovery\]|passed|failed" "$OUT/isolated_stack_pytest_output.txt" | tee -a "$OUT/run_recovery_console.txt"
"${COMPOSE[@]}" logs --no-color --since 15m backend > "$OUT/isolated_backend_log_tail.txt" 2>&1
log "part 2 exit $RC2"
# Remove our recov.* rows from the isolated DB again (they are synthetic).
"${COMPOSE[@]}" exec -T backend python manage.py shell < tests/team/perf/cleanup_perf_leads.py | grep AREA3B_DB_STATE | tee -a "$OUT/run_recovery_console.txt"
exit $(( RC1 != 0 || RC2 != 0 ))
