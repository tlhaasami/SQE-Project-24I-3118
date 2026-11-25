#!/usr/bin/env bash
# Collect the REAL version strings of every tool the team used and write them,
# verbatim, to docs/team/results/tool_versions_raw.txt (docs/team/tool_versions.md
# summarises that file). Read-only: no stack is started or reset; Docker images
# already pulled are run with --rm. A tool that cannot be queried prints
# "UNAVAILABLE" instead of a guess.
#
#   bash scripts/team/tool_versions.sh
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT" || exit 1
OUT="docs/team/results/tool_versions_raw.txt"
export MSYS_NO_PATHCONV=1

run() {  # run <label> <command...>
  local label="$1"; shift
  local out
  if out="$("$@" 2>&1)"; then
    printf '## %s\n$ %s\n%s\n\n' "$label" "$*" "$out"
  else
    printf '## %s\n$ %s\nUNAVAILABLE (exit %s): %s\n\n' "$label" "$*" "$?" "$(printf '%s' "$out" | head -3)"
  fi
}

{
  echo "# Tool versions collected $(date '+%Y-%m-%d %H:%M:%S %z') on $(uname -s) by scripts/team/tool_versions.sh"
  echo "# git HEAD $(git rev-parse --short HEAD)"
  echo
  run "host python (API tests, generator, mgmt scripts)" python --version
  run "host node" node --version
  run "host npm" npm --version
  run "git" git --version
  run "docker" docker --version
  run "docker compose" docker compose version
  run "backend container python (unit tests)" docker compose exec -T backend python --version
  run "pytest (backend container)" docker compose exec -T backend python -m pytest --version
  run "coverage.py (backend container)" docker compose exec -T backend python -m coverage --version
  run "django (backend container)" docker compose exec -T backend python -c "import django; print('Django', django.get_version())"
  run "uv (backend image)" docker run --rm --entrypoint uv repo-backend:latest --version
  run "pip-audit (area3b_tools venv)" docker run --rm -v area3b_tools:/tools --entrypoint /tools/pa/bin/pip-audit repo-backend:latest --version
  run "mutmut (area1-mutmut image)" docker run --rm --entrypoint sh area1-mutmut:latest -c "python -c \"import importlib.metadata as m; print('mutmut', m.version('mutmut'))\"; python --version"
  run "SonarQube server (recorded from the running server before shutdown)" cat docs/team/results/area1_raw/sonar/server_version.txt
  run "SonarQube image (pinned digest, SONAR_VERSION env)" docker image inspect --format '{{range .Config.Env}}{{println .}}{{end}}' sonarqube@sha256:7b2296713a92b8ea0dd7a083a25faadc59376c9a1e6daf2744a89711c54ea1ba
  run "SonarScanner CLI (pinned digest)" docker run --rm --entrypoint sonar-scanner sonarsource/sonar-scanner-cli@sha256:8bb84373f00346f9a579adb7ccb2999f8cd050ab7167fa9ae08a16069de03c84 --version
  run "OWASP ZAP" docker run --rm zaproxy/zap-stable:latest sh -c "ls /zap | grep -E '^zap-[0-9].*\.jar$'"
  run "Grafana k6" docker run --rm grafana/k6:1.4.2 version
  run "actionlint" docker run --rm rhysd/actionlint:latest -version
  run "shellcheck" docker run --rm --entrypoint shellcheck koalaman/shellcheck-alpine:stable --version
  run "Playwright" bash -c "cd tests/team/e2e && npx --no-install playwright --version"
  run "Lighthouse" bash -c "cd tests/team/e2e && npx --no-install lighthouse --version"
  run "@axe-core/playwright + axe-core" bash -c "cd tests/team/e2e && node -e \"console.log('@axe-core/playwright', JSON.parse(require('fs').readFileSync('node_modules/@axe-core/playwright/package.json')).version); console.log('axe-core', JSON.parse(require('fs').readFileSync('node_modules/axe-core/package.json')).version)\""
  run "host python packages (API tests / mgmt / report build)" python -c "import importlib.metadata as m
for p in ('pytest','requests','PyYAML','jsonschema','openapi-spec-validator','matplotlib','Markdown','playwright','pypdf','PyMuPDF'):
    try: print(p, m.version(p))
    except Exception: print(p, 'not installed')"
} > "$OUT"
echo "wrote $OUT"
