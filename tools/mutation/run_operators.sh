#!/usr/bin/env bash
# Runs the parametric AST rule operators (tools/mutation/rule_operators.py) in
# an isolated Linux container on a copy of backend/ (the real tree is never
# modified).
# Usage (repo root):  bash tools/mutation/run_operators.sh [label]
# Output: docs/team/results/area1_raw/mutation/operators_<label>.{json,txt}
set -euo pipefail
LABEL="${1:-run}"
REPO="$(cd "$(dirname "$0")/../.." && (pwd -W 2>/dev/null || pwd))"
OUT_REL="docs/team/results/area1_raw/mutation"
mkdir -p "$OUT_REL"
IMAGE="${MUTATION_IMAGE:-area1-mutmut}"
WORKERS="${OPERATOR_WORKERS:-6}"
export MSYS_NO_PATHCONV=1
# --tmpfs /app hides the backend copy baked into the image, so only the
# mutated copy can be imported.
docker run --rm --cpus "${MUTATION_CPUS:-8}" --tmpfs /app \
  --mount "type=bind,source=${REPO},target=/src,readonly" \
  --mount "type=bind,source=${REPO}/${OUT_REL},target=/out" \
  --entrypoint bash "$IMAGE" -c "
    set -euo pipefail
    test ! -e /app/manage.py
    cp -a /src/backend /tmp/base
    rm -rf /tmp/base/staticfiles /tmp/base/media
    mkdir -p /tmp/teambase
    cp -a /src/tests/team/conftest.py /src/tests/team/pytest.ini /src/tests/team/unit /tmp/teambase/
    python /src/tools/mutation/rule_operators.py --src /tmp/base --tests /tmp/teambase \
      --out /out/operators_${LABEL}.json --workers ${WORKERS}
  " 2>&1 | tee "${OUT_REL}/operators_${LABEL}.txt"
exit "${PIPESTATUS[0]}"
