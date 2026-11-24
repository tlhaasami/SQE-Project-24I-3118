#!/usr/bin/env bash
# Runs the custom business-rule mutation operators in an isolated container.
# Usage (repo root):  bash tools/mutation/run_custom.sh [label]
# Output: docs/team/results/area1_raw/mutation/custom_<label>.{json,txt}
set -euo pipefail
LABEL="${1:-run}"
REPO="$(cd "$(dirname "$0")/../.." && (pwd -W 2>/dev/null || pwd))"
OUT_REL="docs/team/results/area1_raw/mutation"
mkdir -p "$OUT_REL"
IMAGE="${MUTATION_IMAGE:-repo-backend:latest}"
export MSYS_NO_PATHCONV=1
docker run --rm --cpus "${MUTATION_CPUS:-3}" \
  --mount "type=bind,source=${REPO},target=/src,readonly" \
  --mount "type=bind,source=${REPO}/${OUT_REL},target=/out" \
  --entrypoint bash "$IMAGE" -c "
    set -euo pipefail
    rm -rf /app
    cp -a /src/backend /tmp/base
    rm -rf /tmp/base/staticfiles /tmp/base/media
    python /src/tools/mutation/custom_mutants.py --src /tmp/base --tests /src/tests/team \
      --out /out/custom_${LABEL}.json
  " 2>&1 | tee "${OUT_REL}/custom_${LABEL}.txt"
