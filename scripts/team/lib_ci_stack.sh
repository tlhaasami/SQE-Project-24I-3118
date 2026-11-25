#!/usr/bin/env bash
# Shared helpers for the self-contained CI suite scripts (scripts/team/ci_*.sh).
# Sourced, never executed:   source scripts/team/lib_ci_stack.sh <default-project>
#
# Every suite starts what it needs on a CLEAN runner under its OWN compose
# project name (never the developer stack "repo"), waits for health with a hard
# timeout (exit 1, never a silent fall-through), prints diagnostics on failure
# and returns the original exit code. No `|| true` anywhere.
#
# Environment (all optional; defaults are what GitHub Actions uses):
#   CI_PROJECT          compose project name        (the script's default)
#   CI_COMPOSE_FILES    compose files               (docker-compose.yml docker-compose.override.yml)
#   A2_API              API base URL from the host  (http://localhost:8000)
#   CI_UI_URL           UI base URL from the host   (http://localhost:5181)
#   CI_HEALTH_TIMEOUT   seconds to wait per service (600)
#   CI_SUITE_TIMEOUT    seconds for the test command (2400)
#   CI_NO_BUILD=1       reuse built images (local dry runs)
#   CI_TEARDOWN=1       `down -v` the project at the end (local dry runs)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
RES="docs/team/results"
mkdir -p "$RES"

PROJECT="${CI_PROJECT:-${1:?default compose project required}}"
FILES="${CI_COMPOSE_FILES:-docker-compose.yml docker-compose.override.yml}"
COMPOSE=(docker compose -p "$PROJECT")
for f in $FILES; do COMPOSE+=(-f "$f"); done
export A2_API="${A2_API:-http://localhost:8000}"
export CI_UI_URL="${CI_UI_URL:-http://localhost:5181}"
# seed_team_data.sh, magic_link_token.sh and the Playwright global setups
# exec into the SAME project through this variable.
export TEAM_COMPOSE="${COMPOSE[*]}"
HEALTH_TIMEOUT="${CI_HEALTH_TIMEOUT:-600}"
SUITE_TIMEOUT="${CI_SUITE_TIMEOUT:-2400}"
SUITE_NAME="$(basename "$0")"

ci_on_exit() {
  local rc=$?
  set +e   # diagnostics must not change the exit code we return
  cd "$ROOT" || exit "$rc"   # suites cd into tests/; compose -f paths are repo-relative
  if [[ $rc -ne 0 ]]; then
    echo "::error::${SUITE_NAME} failed (exit $rc); compose state and log tails follow"
    "${COMPOSE[@]}" ps
    "${COMPOSE[@]}" logs --no-color --tail 150
  fi
  if [[ "${CI_TEARDOWN:-0}" == "1" ]]; then
    "${COMPOSE[@]}" down -v --remove-orphans
  fi
  exit "$rc"
}
trap ci_on_exit EXIT

ci_up() {   # ci_up <service>...
  local build=(--build)
  [[ "${CI_NO_BUILD:-0}" == "1" ]] && build=()
  echo "== start $* (project $PROJECT, files: $FILES)"
  "${COMPOSE[@]}" up -d "${build[@]}" "$@"
}

ci_wait_http() {   # ci_wait_http <url> <label>
  local url="$1" label="$2" t0
  t0=$(date +%s)
  # shell redirection instead of `-o /dev/null`: portable to a native curl.exe
  # under Git Bash with MSYS_NO_PATHCONV=1 (local dry runs).
  until curl -fsS "$url" > /dev/null; do
    if (( $(date +%s) - t0 >= HEALTH_TIMEOUT )); then
      echo "::error::$label ($url) not healthy after ${HEALTH_TIMEOUT}s"
      exit 1
    fi
    sleep 3
  done
  echo "$label healthy after $(( $(date +%s) - t0 ))s"
}

ci_timed() {   # ci_timed <label> <command...>: hard timeout, prints wall time
  local label="$1" t0 rc
  shift
  t0=$(date +%s)
  set +e
  timeout --kill-after=30 "$SUITE_TIMEOUT" "$@"
  rc=$?
  set -e
  echo "$label wall time: $(( $(date +%s) - t0 )) s (exit $rc)"
  if [[ $rc -eq 124 || $rc -eq 137 ]]; then
    echo "::error::$label exceeded ${SUITE_TIMEOUT}s"
  fi
  return "$rc"
}
