#!/usr/bin/env bash
# Area 3b - defensive security run (reproducible). Saves everything under
# docs/team/results/area3b_raw/security/ and .../deps/.
#
#   bash scripts/team/run_security.sh            # ZAP passive + Playwright + dependency audits
#   SKIP_DEPS=1 bash scripts/team/run_security.sh   # only ZAP + Playwright
#
# Prerequisites: the shared team stack is up and seeded (UI :5181, API :8000,
# docker compose project "repo"); Docker images zaproxy/zap-stable and
# alpine/socat; Node 24 (Playwright deps are installed on first run).
#
# What it does:
#  1. Starts OWASP ZAP (daemon, PASSIVE ONLY: no spider, no active scan is ever
#     started; API on :8090) and two TCP forwarders in ZAP's network namespace
#     so that "localhost:5181" / "localhost:8000" inside ZAP reach the host's
#     published ports (the browser keeps using the real localhost URLs, so
#     cookies, Host and Origin headers are unchanged).
#  2. Runs the Playwright security suite (tests/team/security) with every
#     browser and API request proxied through ZAP (ZAP_PROXY): both workflows
#     through the UI, the access matrix, a real magic-link sign-in.
#  3. Waits until ZAP's passive-scan queue is empty, exports the alerts
#     (JSON, HTML, Markdown, raw alerts, URLs seen), stops ZAP.
#  4. Dependency audits: pip-audit on the pinned backend requirements exported
#     from backend/uv.lock, pnpm audit on frontend/pnpm-lock.yaml.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export MSYS_NO_PATHCONV=1
export PYTHONUTF8=1   # ZAP exports are UTF-8; Windows Python would default to cp1252
RAW="$ROOT/docs/team/results/area3b_raw/security"
DEPS="$ROOT/docs/team/results/area3b_raw/deps"
mkdir -p "$RAW" "$DEPS"
# Native (Windows) Python needs Windows paths: MSYS_NO_PATHCONV stops Git Bash converting them.
winpath() { (cd "$1" && (pwd -W 2>/dev/null || pwd)); }
RAW_W="$(winpath "$RAW")"; DEPS_W="$(winpath "$DEPS")"
ZAP_IMG="${ZAP_IMG:-zaproxy/zap-stable:latest}"
ZAP_PORT="${ZAP_PORT:-8090}"
ZAP="http://localhost:$ZAP_PORT"
WIN_ROOT="$(cd "$ROOT" && (pwd -W 2>/dev/null || pwd))"
log() { echo "[$(date '+%F %T')] $*" | tee -a "$RAW/run_security_console.txt"; }
: > "$RAW/run_security_console.txt"

cleanup_zap() { docker rm -f area3b-zap-fwd-ui area3b-zap-fwd-api area3b-zap >/dev/null 2>&1 || true; }

log "start; git $(git rev-parse --short HEAD); stack health: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:8000/healthz/) / UI $(curl -s -o /dev/null -w '%{http_code}' http://localhost:5181/login)"

# ---------------------------------------------------------------- 1. ZAP
cleanup_zap
docker run -d --name area3b-zap -p "$ZAP_PORT:8090" "$ZAP_IMG" \
  zap.sh -daemon -silent -host 0.0.0.0 -port 8090 \
  -config api.disablekey=true -config api.addrs.addr.name='.*' -config api.addrs.addr.regex=true \
  -config database.recoverylog=false >/dev/null
docker run -d --name area3b-zap-fwd-ui --network container:area3b-zap alpine/socat:latest \
  TCP-LISTEN:5181,fork,reuseaddr TCP:host.docker.internal:5181 >/dev/null
docker run -d --name area3b-zap-fwd-api --network container:area3b-zap alpine/socat:latest \
  TCP-LISTEN:8000,fork,reuseaddr TCP:host.docker.internal:8000 >/dev/null
for _ in $(seq 1 120); do curl -fs "$ZAP/JSON/core/view/version/" >/dev/null 2>&1 && break; sleep 2; done
ZAP_VERSION="$(curl -fs "$ZAP/JSON/core/view/version/")" || { log "ZAP did not start"; docker logs area3b-zap | tail -50; cleanup_zap; exit 1; }
log "ZAP up: $ZAP_VERSION (image $ZAP_IMG)"
# -silent: no add-on update / news / telemetry calls (without it ZAP 2.17 hung at start-up on this network).
# Passive scanners: make sure all are enabled; record their state.
curl -fs "$ZAP/JSON/pscan/action/enableAllScanners/" >/dev/null
curl -fs "$ZAP/JSON/pscan/view/scanners/" > "$RAW/zap_passive_scanners.json"
# Sanity check: a request through ZAP reaches the UI and the API via the forwarders.
log "through-proxy check: UI $(curl -s -o /dev/null -w '%{http_code}' -x "$ZAP" http://localhost:5181/login) API $(curl -s -o /dev/null -w '%{http_code}' -x "$ZAP" http://localhost:8000/healthz/)"

# ---------------------------------------------------------------- 2. Playwright through ZAP
cd "$ROOT/tests/team/security"
[ -d node_modules/@playwright/test ] || npm install --no-audit --no-fund
START=$(date +%s)
ZAP_PROXY="$ZAP" npx playwright test 2>&1 | tee "$RAW/playwright_console.txt"
PW_RC=${PIPESTATUS[0]}
cd "$ROOT"
log "playwright exit $PW_RC in $(( $(date +%s) - START )) s"

# ---------------------------------------------------------------- 3. wait for passive scan, export
for _ in $(seq 1 180); do
  LEFT="$(curl -fs "$ZAP/JSON/pscan/view/recordsToScan/" | python -c 'import json,sys; print(json.load(sys.stdin)["recordsToScan"])')"
  [ "$LEFT" = "0" ] && break; sleep 2
done
log "passive scan queue empty (recordsToScan=$LEFT); spider/ascan never started: spider=$(curl -fs "$ZAP/JSON/spider/view/scans/") ascan=$(curl -fs "$ZAP/JSON/ascan/view/scans/")"
MSGS="$(curl -fs -m 120 "$ZAP/JSON/core/view/numberOfMessages/" || echo '{"numberOfMessages": "unknown"}')"
curl -fs "$ZAP/JSON/core/view/alerts/?start=0&count=10000" > "$RAW/zap_alerts.json"
curl -fs "$ZAP/JSON/core/view/urls/" > "$RAW/zap_urls_seen.json"
curl -fs "$ZAP/OTHER/core/other/jsonreport/" > "$RAW/zap_report.json"
curl -fs "$ZAP/OTHER/core/other/htmlreport/" > "$RAW/zap_report.html"
curl -fs "$ZAP/OTHER/core/other/mdreport/" > "$RAW/zap_report.md"
python - "$RAW_W/zap_meta.json" "$ZAP_VERSION" "$ZAP_IMG" "$MSGS" <<'PY'
import json, sys, datetime
out, ver, img, msgs = sys.argv[1:]
alerts = json.load(open(out.replace("zap_meta.json", "zap_alerts.json"), encoding="utf-8"))["alerts"]
json.dump({"exported_at": datetime.datetime.now().isoformat(timespec="seconds"),
           "zap_version": json.loads(ver)["version"], "image": img,
           "mode": "passive only (proxy); spider and active scan not used",
           "messages_proxied": json.loads(msgs)["numberOfMessages"],
           "alert_instances": len(alerts)}, open(out, "w"), indent=2)
PY
python tests/team/security/zap_summary.py "$RAW_W" > /dev/null
docker logs area3b-zap > "$RAW/zap_container_log.txt" 2>&1
cleanup_zap
log "ZAP exported: $(cat "$RAW/zap_meta.json" | tr -d '
')"
# The raw alert list is large (one full record per instance); keep it gzipped.
gzip -f "$RAW/zap_alerts.json"

# ---------------------------------------------------------------- 4. dependency audits
if [ "${SKIP_DEPS:-0}" != "1" ]; then
  log "dependency audit: exporting pinned backend requirements from backend/uv.lock"
  docker run --rm -v "$WIN_ROOT/backend:/src:ro" -w /src --entrypoint sh repo-backend:latest -c \
    "uv export --frozen --no-hashes --no-emit-project --format requirements-txt" > "$DEPS/backend_requirements_uv_export.txt"
  docker run --rm -v "$WIN_ROOT/backend:/src:ro" -w /src --entrypoint sh repo-backend:latest -c \
    "uv export --frozen --no-hashes --no-emit-project --no-dev --format requirements-txt" > "$DEPS/backend_requirements_runtime_only.txt"
  log "pip-audit (OSV/PyPI advisory DB) on $(grep -c '==' "$DEPS/backend_requirements_uv_export.txt") pinned packages"
  docker run --rm -e UV_HTTP_TIMEOUT=600 -v area3b_tools:/tools -v "$WIN_ROOT/docs/team/results/area3b_raw/deps:/deps" \
    --entrypoint sh repo-backend:latest -c '
      test -x /tools/pa/bin/pip-audit || (uv venv /tools/pa && uv pip install --python /tools/pa/bin/python pip-audit)
      date -u; /tools/pa/bin/pip-audit --version
      /tools/pa/bin/pip-audit -r /deps/backend_requirements_uv_export.txt --disable-pip --no-deps --progress-spinner off -f json -o /deps/pip_audit_backend.json; echo "pip-audit json exit=$?"
      /tools/pa/bin/pip-audit -r /deps/backend_requirements_uv_export.txt --disable-pip --no-deps --progress-spinner off -f columns --desc on; echo "pip-audit columns exit=$?"
    ' > "$DEPS/pip_audit_backend_stdout.txt" 2>&1
  tail -5 "$DEPS/pip_audit_backend_stdout.txt" | tee -a "$RAW/run_security_console.txt"
  log "pnpm audit on frontend/pnpm-lock.yaml"
  docker run --rm -v "$WIN_ROOT/frontend:/src:ro" --entrypoint sh repo-frontend:latest -c \
    'mkdir -p /w && cp /src/package.json /src/pnpm-lock.yaml /src/pnpm-workspace.yaml /w/ && cd /w && { echo "node $(node --version) pnpm $(pnpm --version) $(date -u)" >&2; pnpm audit --json; }' \
    > "$DEPS/pnpm_audit_frontend.json" 2> "$DEPS/pnpm_audit_frontend_stderr.txt"
  log "pnpm audit: $(python -c "import json;print(json.load(open('$DEPS_W/pnpm_audit_frontend.json', encoding='utf-8'))['metadata'])")"
fi
log "done (playwright rc=$PW_RC)"
exit "$PW_RC"
