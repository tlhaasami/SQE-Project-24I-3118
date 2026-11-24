#!/usr/bin/env bash
# Reset + seed the team's synthetic data in the running Docker stack and write
# the minted tokens to tests/team/.auth/team_seed.json (gitignored).
#
#   bash scripts/team/seed_team_data.sh            # reset + seed
#   bash scripts/team/seed_team_data.sh --tokens   # only mint fresh tokens
#
# Requires: `docker compose up -d db redis backend` already running.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
OUT_DIR="$ROOT/tests/team/.auth"
OUT="$OUT_DIR/team_seed.json"
mkdir -p "$OUT_DIR"

SCRIPT="scripts/team/seed_team_data.py"
if [[ "${1:-}" == "--tokens" ]]; then
  SCRIPT="scripts/team/mint_tokens.py"
fi

# Wait until the backend has migrated and serves requests (first start: ~2 min).
for _ in $(seq 1 90); do
  curl -fsS -o /dev/null http://localhost:8000/healthz/ 2>/dev/null && break
  sleep 2
done

RAW="$(docker compose exec -T backend python manage.py shell < "$SCRIPT")"
JSON="$(printf '%s\n' "$RAW" | sed -n '/^TEAM_SEED_JSON_BEGIN$/,/^TEAM_SEED_JSON_END$/p' | sed '1d;$d')"
if [[ -z "$JSON" ]]; then
  echo "Seed script produced no JSON. Raw output:" >&2
  printf '%s\n' "$RAW" >&2
  exit 1
fi
if [[ "$SCRIPT" == *mint_tokens.py && -f "$OUT" ]]; then
  # Keep the seeded lead ids, replace org/users with the fresh tokens.
  python - "$OUT" "$JSON" <<'PY'
import json, sys
path, fresh = sys.argv[1], json.loads(sys.argv[2])
try:
    doc = json.load(open(path, encoding="utf-8"))
except Exception:
    doc = {}
doc.update(fresh)
json.dump(doc, open(path, "w", encoding="utf-8"), indent=2)
PY
else
  printf '%s\n' "$JSON" > "$OUT"
fi
echo "Wrote $OUT"
python -c "import json,sys; d=json.load(open(sys.argv[1])); print('org', d['org']['id'], d['org']['name']); [print(k, v['email'], v['role']) for k,v in d['users'].items()]; print('leads', d.get('leads'))" "$OUT"
