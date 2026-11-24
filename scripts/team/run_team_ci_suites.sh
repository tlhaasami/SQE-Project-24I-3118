#!/usr/bin/env bash
# Runs the team's CI suite scripts (API, e2e, security, recovery). Used by the
# "team-suites" matrix job of .github/workflows/pr-quality-gate.yml (one suite
# per parallel job) and by scripts/team/run_all_area1.sh.
#
#   bash scripts/team/run_team_ci_suites.sh            # every REQUIRED suite, in order
#   bash scripts/team/run_team_ci_suites.sh e2e        # one suite (the workflow's matrix job)
#
# REQUIRED is the explicit contract with the other test areas: every family of
# tests runs on each pull request. The script FAILS (exit 1)
#   * when a required scripts/team/ci_<suite>.sh is missing,
#   * when a suite name is given that is not in REQUIRED,
#   * when no suite was run at all,
#   * when any suite script fails (set -e).
# There is no "nothing found, skip" path any more (review fix F5).
set -euo pipefail
cd "$(dirname "$0")/../.."
REQUIRED=(api e2e security recovery)

missing=()
for s in "${REQUIRED[@]}"; do
  [[ -f "scripts/team/ci_${s}.sh" ]] || missing+=("scripts/team/ci_${s}.sh")
done
if (( ${#missing[@]} )); then
  echo "::error::required CI suite script(s) missing: ${missing[*]}"
  exit 1
fi

if (( $# )); then
  selected=("$@")
else
  selected=("${REQUIRED[@]}")
fi
ran=0
for s in "${selected[@]}"; do
  if [[ " ${REQUIRED[*]} " != *" $s "* ]]; then
    echo "::error::unknown suite '$s' (required: ${REQUIRED[*]})"
    exit 1
  fi
  echo "::group::scripts/team/ci_${s}.sh"
  t0=$(date +%s)
  bash "scripts/team/ci_${s}.sh"
  echo "suite ${s} passed in $(( $(date +%s) - t0 )) s"
  echo "::endgroup::"
  ran=$((ran + 1))
done
if (( ran == 0 )); then
  echo "::error::no CI suite was run"
  exit 1
fi
echo "${ran} team suite script(s) passed: ${selected[*]}"
