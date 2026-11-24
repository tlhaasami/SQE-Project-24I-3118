#!/usr/bin/env bash
# mutmut 3 on the Area-1 business-rule module, inside a Linux container.
#   bash tools/mutation/run_mutmut.sh <label>          (repo root, Docker)
#   IN_CONTAINER=1 SRC=<repo> OUT=<dir> bash tools/mutation/run_mutmut.sh <label>   (CI runner / inside container)
# Only the mutants of the in-scope functions are run (name patterns below):
# LeadCreateSerializer methods, is_org_admin, and every function of
# workflow/access/source_rules/updates/services.
set -euo pipefail
LABEL="${1:-run}"
PATTERNS=(
  'leads.access.*'
  'leads.source_rules.*'
  'leads.updates.*'
  'leads.services.*'
  'leads.workflow.*'
  'leads.serializer.xǁLeadCreateSerializerǁ*'
  'common.permissions.x_is_org_admin*'
)
if [ "${IN_CONTAINER:-0}" != "1" ]; then
  REPO="$(cd "$(dirname "$0")/../.." && (pwd -W 2>/dev/null || pwd))"
  OUT_REL="docs/team/results/area1_raw/mutation"
  mkdir -p "$OUT_REL"
  export MSYS_NO_PATHCONV=1
  docker run --rm --cpus "${MUTATION_CPUS:-4}" --tmpfs /app \
    --mount "type=bind,source=${REPO},target=/src,readonly" \
    --mount "type=bind,source=${REPO}/${OUT_REL},target=/out" \
    -e IN_CONTAINER=1 -e SRC=/src -e OUT=/out -e MAX_CHILDREN="${MAX_CHILDREN:-4}" \
    "${MUTATION_IMAGE:-area1-mutmut}" bash /src/tools/mutation/run_mutmut.sh "$LABEL" \
    2>&1 | tee "${OUT_REL}/mutmut_${LABEL}.log" | grep -v -E '^\s*[⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏]' | tail -n 40
  exit "${PIPESTATUS[0]}"
fi

: "${SRC:?}" "${OUT:?}"
WORK="${WORK:-/tmp/mutmut-work}"
if [ -f /app/manage.py ] && [ "${SRC}/backend" != "/app" ]; then echo "a backend at /app would shadow the copy; run with --tmpfs /app"; exit 2; fi
rm -rf "$WORK"; mkdir -p "$WORK/tests/team"
cp -a "$SRC/backend/." "$WORK/"
rm -rf "$WORK/staticfiles" "$WORK/media" "$WORK/mutants"
cp -a "$SRC/tests/team/conftest.py" "$SRC/tests/team/pytest.ini" "$SRC/tests/team/unit" "$WORK/tests/team/"
find "$WORK" -name __pycache__ -prune -exec rm -rf {} +
cp "$SRC/tools/mutation/mutmut_setup.cfg" "$WORK/setup.cfg"
cd "$WORK"
echo "mutmut $(mutmut --version 2>&1 | tail -1) in $WORK, started $(date -Iseconds)"
start=$(date +%s)
mutmut run --max-children "${MAX_CHILDREN:-4}" "${PATTERNS[@]}"
end=$(date +%s)
echo "mutmut run finished $(date -Iseconds) ($((end-start)) s)"
mutmut results --all true > "$OUT/mutmut_${LABEL}_results.txt"
mutmut export-cicd-stats
cp mutants/mutmut-cicd-stats.json "$OUT/mutmut_${LABEL}_cicd_stats.json"
# diffs of every surviving / timeout / no-tests mutant for the analysis
python - "$OUT/mutmut_${LABEL}_results.txt" > "$OUT/mutmut_${LABEL}_survivors.diff" <<'PY'
import subprocess, sys
for line in open(sys.argv[1], encoding="utf-8"):
    name, _, status = line.strip().rpartition(": ")
    if status and status not in ("killed", "not checked"):
        print(f"### {name}  [{status}]")
        print(subprocess.run(["mutmut", "show", name], capture_output=True, text=True).stdout)
PY
echo "results: $OUT/mutmut_${LABEL}_results.txt"
