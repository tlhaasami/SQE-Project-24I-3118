#!/usr/bin/env bash
# Reset database state between test runs.
#
#   bash scripts/team/reset_db.sh          # soft reset: delete + re-create only the
#                                          # team org, its users and every record in
#                                          # that org (leads, accounts, contacts,
#                                          # deals...), then re-seed. ~5 s.
#   bash scripts/team/reset_db.sh --hard   # hard reset: drop the Postgres volume,
#                                          # re-run all migrations, re-seed. ~1-2 min.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

if [[ "${1:-}" == "--hard" ]]; then
  docker compose stop backend frontend
  docker compose rm -f -s db
  docker volume rm -f "$(basename "$ROOT" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9_-')_postgres_data" 2>/dev/null || true
  docker compose up -d db redis backend frontend
  echo "Waiting for backend (migrations) ..."
  for i in $(seq 1 120); do
    if curl -fsS -o /dev/null http://localhost:8000/healthz/; then break; fi
    sleep 2
  done
fi

bash scripts/team/seed_team_data.sh
