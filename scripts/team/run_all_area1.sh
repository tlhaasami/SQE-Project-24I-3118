#!/usr/bin/env bash
# Reproduce every Area-1 result locally (Windows 11 + Git Bash + Docker
# Desktop, or Linux). Run from the repository root with the app stack up
# (`docker compose up -d db redis backend`); nothing here resets the database:
# unit tests use the in-memory SQLite test DB, mutation runs in throw-away
# containers on copies of backend/.
#
#   bash scripts/team/run_all_area1.sh            # everything (~1.5-2.5 h on a laptop)
#   STEPS="unit sonar" bash scripts/team/run_all_area1.sh
#
# Steps: unit (tests + coverage reports), sonar (SonarQube scan, metrics,
# gate), mutation (mutmut + custom operators + score gate), lint (actionlint on
# the workflow), suites (scripts/team/ci_*.sh of the other areas).
set -euo pipefail
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1
STEPS="${STEPS:-unit sonar mutation lint}"
RES=docs/team/results
RAW=$RES/area1_raw
mkdir -p "$RAW/mutation" "$RAW/sonar"
PY="${PY:-$(command -v python3 || command -v python)}"
MUTATION_MIN="${MUTATION_MIN:-$(grep -E '^  MUTATION_MIN:' .github/workflows/pr-quality-gate.yml | grep -oE '[0-9]+')}"
has() { case " $STEPS " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }

if has unit; then
  echo "== unit tests + coverage (backend container, SQLite test DB)"
  docker compose exec -T -e AREA1_REQ_CSV=/tests/team/reports/area1_req_trace.csv backend bash -c "
    set -euo pipefail
    mkdir -p /tests/team/reports
    cd /tests/team
    pytest unit -p no:randomly -rxX \
      --cov --cov-config=/tests/team/unit/coverage_scope.cfg \
      --cov-report=term-missing --cov-report=xml:/tests/team/reports/area1_coverage_scope.xml \
      --cov-report=html:/tests/team/reports/area1_htmlcov --cov-fail-under=100 \
      --junitxml=/tests/team/reports/area1_junit.xml
  " | tee "$RES/area1_pytest_full.txt"
  # the same run measured with the shared whole-file config (no scope exclusions)
  docker compose exec -T backend bash -c "cd /tests/team && pytest unit -q -p no:randomly \
      --cov --cov-config=/tests/team/.coveragerc --cov-report=term-missing" \
    | grep -E -A12 '^Name ' > "$RES/area1_coverage_wholefile_term.txt"
  # whole-backend coverage XML for SonarQube
  docker compose exec -T backend bash -c "cd /tests/team && pytest unit -q -p no:randomly \
      --cov=/app --cov-branch --cov-report=xml:/tests/team/reports/area1_coverage_all.xml" > /dev/null
  grep -E -A12 '^Name ' "$RES/area1_pytest_full.txt" > "$RES/area1_coverage_scope_term.txt"
  cp tests/team/reports/area1_coverage_scope.xml "$RES/area1_coverage_scope.xml"
  cp tests/team/reports/area1_coverage_all.xml "$RES/area1_coverage_all.xml"
  cp tests/team/reports/area1_junit.xml "$RES/area1_junit.xml"
  cp tests/team/reports/area1_req_trace.csv "$RES/area1_req_trace.csv"
  rm -rf "$RES/area1_htmlcov" && cp -r tests/team/reports/area1_htmlcov "$RES/area1_htmlcov"
fi

if has sonar; then
  echo "== SonarQube"
  PY="$PY" bash tools/sonar/run_sonar.sh | tee "$RAW/sonar/run_sonar_console.txt"
fi

if has mutation; then
  echo "== mutation: mutmut (container) + custom operators"
  docker build -q -t area1-mutmut -f tools/mutation/Dockerfile tools/mutation
  bash tools/mutation/run_mutmut.sh local
  MUTATION_IMAGE=area1-mutmut bash tools/mutation/run_custom.sh local
  "$PY" tools/mutation/check_score.py --mutmut "$RAW/mutation/mutmut_local_results.txt" \
    --custom "$RAW/mutation/custom_local.json" --min "$MUTATION_MIN" --custom-min 100 \
    | tee "$RAW/mutation/gate_local.txt"
fi

if has lint; then
  echo "== actionlint"
  docker run --rm --mount "type=bind,source=$( (pwd -W 2>/dev/null) || pwd),target=/repo,readonly" -w /repo \
    rhysd/actionlint:latest -color=never .github/workflows/pr-quality-gate.yml | tee "$RAW/actionlint.txt"
fi

if has suites; then
  bash scripts/team/run_team_ci_suites.sh
fi
echo "Area 1 done."
