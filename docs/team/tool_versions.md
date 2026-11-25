# Tool versions

Collected with `bash scripts/team/tool_versions.sh` on 2026-11-25 (last run in the final packaging pass; values unchanged from the earlier run) (Windows 11 host, Git Bash, Docker Desktop / WSL2). Every value below is copied from the verbatim command output in [`results/tool_versions_raw.txt`](results/tool_versions_raw.txt); re-run the script to refresh it. All tools are free and open source.

| Activity | Tool | Version | Where it runs |
|---|---|---|---|
| Runtime of the system under test | Python / Django | 3.12.16 / 6.1.2 | backend container (`repo-backend` image, `python:3.12-slim-bookworm`) |
| Dependency manager | uv | 0.11.33 | backend image |
| Unit tests | pytest | 9.1.1 | backend container |
| Coverage (statement + branch) | coverage.py | 7.16.2 (C extension) | backend container |
| Static analysis | SonarQube Community Build | 26.11.0.134175 (server API and the image's `SONAR_VERSION`) | `sonarqube@sha256:7b2296713a92...` container, pinned by digest (stopped after the evidence was saved) |
| Static analysis | SonarScanner CLI | 8.5.0.16571 | `sonarsource/sonar-scanner-cli@sha256:8bb84373f003...` container, pinned by digest |
| Mutation | mutmut | 3.8.1 (Python 3.12.16) | `area1-mutmut` image (`tools/mutation/Dockerfile`) |
| Mutation (custom) | targeted mutants + 5 parametric rule operators (Python `ast`) | team code: `tools/mutation/custom_mutants.py`, `rule_operators.py` | `area1-mutmut` image |
| CI lint | actionlint | 1.7.12 | `rhysd/actionlint` container |
| CI lint | ShellCheck | 0.11.0 | `koalaman/shellcheck-alpine:stable` container |
| API tests, data generator, management scripts | Python (host) | 3.14.7 | host |
| API tests | pytest / requests / PyYAML / jsonschema | 9.1.1 / 2.34.2 / 6.0.3 / 4.26.0 | host |
| OpenAPI validation | openapi-spec-validator | 0.9.0 (recorded in `results/area2_raw_output.txt`; installed in `tests/team/api/.venv`, not in the host interpreter) | API test venv |
| Charts (Pareto, fishbone, risk matrix) | matplotlib | 3.11.2 | host |
| Browser / e2e | Playwright (`@playwright/test`) with Chromium | 1.64.0 | host, `tests/team/e2e` |
| Accessibility | axe-core / `@axe-core/playwright` | 4.14.1 / 4.14.1 | host, `tests/team/e2e` |
| Accessibility, best practices, SEO | Google Lighthouse | 13.6.0 | host, `tests/team/e2e` |
| Passive security scan | OWASP ZAP | 2.17.0 (`zaproxy/zap-stable`) | container |
| Dependency audit (Python) | pip-audit | 2.10.1 | `area3b_tools` venv in the backend image |
| Dependency audit (frontend) | pnpm audit (pnpm 11.17.0, node 24.22.3) | see `results/area3b_raw/deps/tool_versions.txt` | frontend container |
| Performance | Grafana k6 | 1.4.2 (`grafana/k6:1.4.2`) | container |
| Host tooling | Node.js / npm | 24.18.1 / 11.16.0 | host |
| Host tooling | Git | 2.55.0.windows.5 | host |
| Host tooling | Docker / Docker Compose | 29.7.2 / v5.5.1 | host |
| Report build | python-markdown, PyMuPDF, pypdf; Chromium via Playwright | see `scripts/team/build_report.py` header | host |

CI (GitHub Actions, `ubuntu-24.04` runners) uses Python 3.12 (`actions/setup-python` / `astral-sh/setup-uv`), the locked backend dependencies (`backend/uv.lock`), mutmut 3.8.1 and the SonarQube / scanner images pinned by the digests above; see `.github/workflows/pr-quality-gate.yml`.
