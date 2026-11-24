#!/usr/bin/env bash
# Area 3a end-to-end suite for CI (GitHub Actions "team-suites" matrix, suite
# "e2e"). Self-contained on a clean ubuntu runner:
#
#   bash scripts/team/ci_e2e.sh
#
#   1. start db + redis + backend + frontend under compose project "sqe-ci-e2e"
#   2. wait for API /healthz/ and UI /login (hard timeout, exit 1)
#   3. seed the empty database (org, ADMIN/USER/USER2, tokens, sample leads)
#   4. npm ci + Playwright Chromium (pinned @playwright/test 1.64.0)
#   5. the FULL Playwright suite of tests/team/e2e (UC-01, UC-02, usability,
#      defect reproductions, axe-core scans; 23 tests, ~13-14 min measured on
#      the developer machine) with a hard timeout
# Lighthouse is not run in CI (it is a separate, slow audit tool; its before/
# after evidence is in docs/team/results/area3a_*). Reports go to
# docs/team/results/ci_e2e/ (uploaded as a workflow artifact, never committed).
source "$(dirname "${BASH_SOURCE[0]}")/lib_ci_stack.sh" sqe-ci-e2e

ci_up db redis backend frontend
ci_wait_http "$A2_API/healthz/" "backend"
ci_wait_http "$CI_UI_URL/login" "frontend"

echo "== seed"
bash scripts/team/seed_team_data.sh

echo "== Playwright dependencies"
(cd tests/team/e2e && npm ci --no-audit --no-fund)
if [[ "${CI_PW_WITH_DEPS:-1}" == "1" ]]; then
  (cd tests/team/e2e && npx playwright install --with-deps chromium)
else
  (cd tests/team/e2e && npx playwright install chromium)
fi
echo "node $(node --version), playwright $(cd tests/team/e2e && npx playwright --version)"

echo "== Playwright e2e suite"
export E2E_UI_URL="$CI_UI_URL" E2E_API_URL="$A2_API"
export E2E_RESULTS_DIR="$ROOT/$RES/ci_e2e"
export A11Y_LABEL=ci A11Y_OUT="$ROOT/$RES/ci_e2e/axe"
mkdir -p "$A11Y_OUT"
cd tests/team/e2e || exit 1
ci_timed "playwright e2e" npx playwright test
echo "ci_e2e.sh: all e2e tests passed"
