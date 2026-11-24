#!/usr/bin/env bash
# Runs every scripts/team/ci_<suite>.sh (API, e2e, security, ...) provided by
# the other test areas, in name order. Each must exit 0; the first failure
# fails this script (set -e). Used by the "team-suites" job of
# .github/workflows/pr-quality-gate.yml and by scripts/team/run_all_area1.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."
shopt -s nullglob
suites=(scripts/team/ci_*.sh)
if [ "${#suites[@]}" -eq 0 ]; then
  echo "::notice::no scripts/team/ci_*.sh suite scripts present; nothing to run"
  exit 0
fi
for s in "${suites[@]}"; do
  echo "::group::$s"
  bash "$s"
  echo "::endgroup::"
done
echo "all ${#suites[@]} team suite scripts passed"
