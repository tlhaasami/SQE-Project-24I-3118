#!/usr/bin/env bash
# Area 3b security suite for CI (GitHub Actions "team-suites" matrix, suite
# "security"). Self-contained on a clean ubuntu runner:
#
#   bash scripts/team/ci_security.sh
#
#   1. start db + redis + backend + frontend under compose project "sqe-ci-sec"
#   2. wait for API /healthz/ and UI /login (hard timeout, exit 1)
#   3. seed (fresh database: magic-link throttles start empty)
#   4. the Playwright security suite tests/team/security: the role x endpoint
#      ACCESS MATRIX (ADMIN / USER / USER2 / anonymous over the W1/W2
#      endpoints) and the session controls, incl. a real magic-link sign-in.
#      Measured 175 s on the developer machine.
# OWASP ZAP is NOT run in CI: the passive ZAP pass is a separate evidence run
# (scripts/team/run_security.sh, docs/team/results/area3b_security.md); in CI
# the functional access-control checks are what must never regress. The
# suite runs WITHOUT the proxy here (ZAP_PROXY unset), exactly as its config
# allows.
source "$(dirname "${BASH_SOURCE[0]}")/lib_ci_stack.sh" sqe-ci-sec

ci_up db redis backend frontend
ci_wait_http "$A2_API/healthz/" "backend"
ci_wait_http "$CI_UI_URL/login" "frontend"

echo "== seed"
bash scripts/team/seed_team_data.sh

echo "== Playwright dependencies"
(cd tests/team/security && npm ci --no-audit --no-fund)
if [[ "${CI_PW_WITH_DEPS:-1}" == "1" ]]; then
  (cd tests/team/security && npx playwright install --with-deps chromium)
else
  (cd tests/team/security && npx playwright install chromium)
fi

echo "== access matrix + session controls"
export UI_URL="$CI_UI_URL" API_URL="$A2_API"
unset ZAP_PROXY
cd tests/team/security || exit 1
ci_timed "playwright security" npx playwright test
echo "ci_security.sh: access matrix and session controls passed"
