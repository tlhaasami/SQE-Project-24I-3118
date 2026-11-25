#!/usr/bin/env bash
# Area 3b recovery suite + Area 2 test-data regeneration check for CI
# (GitHub Actions "team-suites" matrix, suite "recovery"). Self-contained:
#
#   bash scripts/team/ci_recovery.sh
#
#   1. build the backend image under compose project "sqe-ci-rec"
#   2. recovery test-double suite tests/team/perf/recovery in a one-off
#      backend container (`compose run --rm --no-deps`): real Django/DRF/ORM on
#      the SQLite in-memory test DB, DB failures injected before each write of
#      create / convert, then the retry must succeed without duplicates.
#      No Postgres / Redis needed (crm.test_settings), so nothing else starts.
#   3. datagen regeneration check: tools/datagen/generate.py regenerates the
#      EP/BVA data from openapi/leads_api.yaml into a temp dir and the result
#      must be IDENTICAL to the committed tools/datagen/out/ (a spec change
#      without regenerated data fails the PR), plus the generator's own tests.
# The real-outage half of the recovery tests (stopping Postgres / Redis of an
# isolated stack, tests/team/perf/isolated) stays a manual evidence run
# (scripts/team/run_recovery.sh): it needs ~10 min of controlled outages.
source "$(dirname "${BASH_SOURCE[0]}")/lib_ci_stack.sh" sqe-ci-rec

if [[ "${CI_NO_BUILD:-0}" != "1" ]]; then
  echo "== build backend image (project $PROJECT)"
  "${COMPOSE[@]}" build backend
fi

echo "== recovery test-double suite"
ci_timed "recovery pytest" "${COMPOSE[@]}" run --rm --no-deps -T backend bash -c \
  "cd /tests/team && pytest perf/recovery -v -rA -p no:randomly --junitxml=/tests/team/perf/recovery/.junit_ci.xml"
mv -f tests/team/perf/recovery/.junit_ci.xml "$RES/ci_recovery_junit.xml"

echo "== datagen regeneration check"
PYBIN="$(command -v python3 || command -v python)"
"$PYBIN" -m pip install --quiet PyYAML pytest
# Inside the checkout (not mktemp): native Windows Python cannot resolve the
# Git-Bash /tmp of a local dry run; on the Linux runner either works.
TMP=".ci_datagen_tmp"   # relative to the repo root (lib_ci_stack.sh cd-s there)
rm -rf "$TMP"
"$PYBIN" tools/datagen/generate.py --out "$TMP/out"
if ! diff -r "$TMP/out" tools/datagen/out; then
  echo "::error::tools/datagen/out is not what openapi/leads_api.yaml generates; run python tools/datagen/generate.py and commit"
  exit 1
fi
rm -rf "$TMP"
echo "regenerated data identical to the committed tools/datagen/out/"
"$PYBIN" -m pytest tools/datagen/tests -q -p no:cacheprovider --junitxml="$RES/ci_datagen_junit.xml"
echo "ci_recovery.sh: recovery suite and datagen check passed"
