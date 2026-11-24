#!/usr/bin/env bash
# Area 3a: use cases (UC-01/UC-02), Section-3 usability tests, defect
# reproductions, axe-core scans and Lighthouse audits, end to end.
#
#   bash scripts/team/run_e2e.sh                       # against the stack UI (http://localhost:5181)
#   E2E_UI_URL=http://localhost:5190 bash scripts/team/run_e2e.sh   # against another UI copy
#   A11Y_LABEL=after RUN_TAG=fixed bash scripts/team/run_e2e.sh
#
# Needs: the Docker stack up and seeded (scripts/team/seed_team_data.sh was run
# once), `cd tests/team/e2e && npm install` done. Never resets the database:
# every test creates its own synthetic data (e2e.<uuid>@example.com) and
# deletes it afterwards.
#
# Output (all under docs/team/results/):
#   area3a_e2e_<RUN_TAG>_console.txt          full raw console output of this script
#   area3a_playwright_<RUN_TAG>/html/         Playwright HTML report (traces/videos of failures inside)
#   area3a_playwright_<RUN_TAG>/results.json  Playwright JSON report
#   area3a_playwright_<RUN_TAG>/junit.xml     JUnit XML
#   area3a_axe_<A11Y_LABEL>_<screen>.json/.html, area3a_lighthouse_<A11Y_LABEL>_<screen>.report.json/.html
#   area3a_a11y_compare.json/.md              merged before/after comparison (needs both labels present)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
E2E="$ROOT/tests/team/e2e"
RES="$ROOT/docs/team/results"
export E2E_UI_URL="${E2E_UI_URL:-http://localhost:5181}"
export E2E_API_URL="${E2E_API_URL:-http://localhost:8000}"
export A11Y_LABEL="${A11Y_LABEL:-after}"
RUN_TAG="${RUN_TAG:-run}"
export E2E_RESULTS_DIR="$RES/area3a_playwright_${RUN_TAG}"
LOG="$RES/area3a_e2e_${RUN_TAG}_console.txt"
mkdir -p "$RES"

{
  echo "== run_e2e.sh start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "UI=$E2E_UI_URL API=$E2E_API_URL A11Y_LABEL=$A11Y_LABEL RUN_TAG=$RUN_TAG"
  echo "node $(node --version), playwright $(cd "$E2E" && npx playwright --version)"
  echo "git HEAD $(git -C "$ROOT" rev-parse --short HEAD)"

  echo "== 1. health"
  curl -sS -o /dev/null -w "API /healthz/ -> %{http_code}\n" "$E2E_API_URL/healthz/"
  curl -sS -o /dev/null -w "UI /login -> %{http_code}\n" "$E2E_UI_URL/login"

  echo "== 2. Playwright (global-setup mints fresh JWTs into tests/team/e2e/.auth/tokens.json)"
  rm -rf "$E2E_RESULTS_DIR"
  (cd "$E2E" && npx playwright test)
  PW_EXIT=$?
  echo "playwright exit code: $PW_EXIT"

  echo "== 3. Lighthouse ($A11Y_LABEL)"
  (cd "$E2E" && node tools/lighthouse_run.mjs "$A11Y_LABEL")
  LH_EXIT=$?
  echo "lighthouse exit code: $LH_EXIT"

  echo "== 4. merge axe + Lighthouse (before/after)"
  (cd "$E2E" && node tools/a11y_merge.mjs)
  MERGE_EXIT=$?

  echo "== 5. Playwright totals"
  node -e '
    const r = require(process.argv[1]);
    const s = r.stats; console.log(JSON.stringify({expected: s.expected, unexpected: s.unexpected, flaky: s.flaky, skipped: s.skipped, duration_s: Math.round(s.duration/1000)}));
    const walk = (su) => { for (const sp of su.specs || []) for (const t of sp.tests) { const res = t.results[t.results.length - 1] || {}; console.log(`${t.status.padEnd(10)} ${res.status ?? "-"} ${String(Math.round((res.duration || 0) / 1000)).padStart(4)}s  ${sp.title}`); } for (const c of su.suites || []) walk(c); };
    r.suites.forEach(walk);
  ' "$E2E_RESULTS_DIR/results.json"
  echo "== run_e2e.sh end $(date -u +%Y-%m-%dT%H:%M:%SZ) playwright=$PW_EXIT lighthouse=$LH_EXIT merge=$MERGE_EXIT"
  [[ $PW_EXIT -eq 0 && $LH_EXIT -eq 0 && $MERGE_EXIT -eq 0 ]]
} 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
