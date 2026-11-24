#!/usr/bin/env bash
# Print the newest unused magic-link token for an e-mail address, so a test can
# finish the REAL passwordless sign-in (UI: /login -> "Continue with email" ->
# open /login/verify?token=<token> -> "Continue to BottleCRM").
#
#   bash scripts/team/magic_link_token.sh sqe.user@example.com
#
# Local Docker stack only: e-mail goes to the console backend, and the link
# token is stored in plain text in common_magiclinktoken.token. Queried as the
# Postgres superuser inside the db container. Upstream limits: 5 tokens per
# address per hour, 30 requests per client IP per hour (common/throttles.py).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
EMAIL="${1:?usage: magic_link_token.sh <email>}"
# CI suites export TEAM_COMPOSE for their own compose project (lib_ci_stack.sh).
read -r -a DC <<< "${TEAM_COMPOSE:-docker compose}"
"${DC[@]}" exec -T db psql -U postgres -d crm_db -At -c \
  "SELECT token FROM magic_link_token WHERE lower(email)=lower('${EMAIL//\'/}') AND is_used=false AND delivery='link' AND expires_at > now() ORDER BY created_at DESC LIMIT 1;"
