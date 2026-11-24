# DEF-A3B-007: Frontend ships dependencies with known advisories (@sveltejs/kit 3.0.1, follow-redirects 1.16.0 via axios, @sveltejs/adapter-node 6.0.0)

| Field | Value |
|---|---|
| Component | `frontend/package.json` / `frontend/pnpm-lock.yaml` (lockfile lines 792/2813 `@sveltejs/kit@3.0.1`, 1329/3360 `follow-redirects@1.16.0`); the SvelteKit server renders every W1/W2 screen and proxies every call to Django; axios is the server-side HTTP client used for those calls (e.g. `frontend/src/routes/(no-layout)/login/verify/+page.server.ts`) |
| Found by | Area 3b dependency audit, `pnpm audit --json` (pnpm 11.17.0, node v24.22.3), 2026-11-24 18:32 UTC |
| Requirement / rule | Security quality criterion: no known High-severity advisory in runtime dependencies of the W1/W2 path |
| Severity | **Major** (5 High + 6 Moderate advisories; the SvelteKit ones affect the server that handles both workflows) |
| Priority | High (patch releases exist: kit >= 3.1.1, adapter-node >= 6.0.1, follow-redirects >= 1.16.2) |
| Status | Open |
| Triage decision | Accept: upgrade in a dependency PR; no code change expected |
| Pareto category | Vulnerable / outdated dependency |
| Linked risk | **R-08** Known-vulnerable third-party components (`docs/team/mgmt/03_risk_register.md`) |

## Evidence (raw: `docs/team/results/area3b_raw/deps/pnpm_audit_frontend.json`)

`metadata.vulnerabilities = {high: 5, moderate: 6, low: 0, critical: 0}`, 419 packages in the lockfile (121 prod, 197 dev, 124 optional).

| Package @ version (path) | Advisory | Severity | Fixed in | Likely impact here |
|---|---|---|---|---|
| @sveltejs/kit 3.0.1 (direct) | GHSA-m9j8-jcmv-hp69 server-only module import guard can fail, server secrets statically replaced in client bundle | High | 3.1.1 | Build-time: a server env value (e.g. API URL, Sentry token) could end up in the browser bundle |
| @sveltejs/kit 3.0.1 | GHSA-3r8g-jcqq-3p5j DoS parsing form data of a remote-functions `form` | High | 3.1.1 | Availability of the UI server (W1/W2 forms are SvelteKit form actions) |
| @sveltejs/kit 3.0.1 | GHSA-rqp5-r3wg-vg35 protocol-relative module import during route resolution | Moderate | 3.1.1 | Cross-origin script execution under specific routing |
| @sveltejs/kit 3.0.1 | GHSA-mw6w-2fmv-pvw3 adapter-node crash on malformed rerouted path; GHSA-6cf5-gc4q-fm3x query.batch collision | Moderate | 3.1.1 | Crash / wrong function call |
| @sveltejs/adapter-node 6.0.0 (direct) | GHSA-rqw3-x7hx-mm3p crash when proxying certain requests via fetch | Moderate | 6.0.1 | Production server availability |
| follow-redirects 1.16.0 (axios 1.20.0 -> follow-redirects) | GHSA-q3jh-wrc6-jgq8, GHSA-8r9p-f939-6h3c, GHSA-mrwp-f3q8-3g9p credential headers can survive cross-origin redirects | High (3) | 1.16.2 | The SvelteKit server calls Django with `Authorization: Bearer <JWT>` through axios; if a redirect to another origin were followed, the JWT could leak |
| glob 13.0.6, minimatch 10.2.6 (via @sentry/bundler-plugins, eslint) | GHSA-3g3m-2fjr-6pw4, GHSA-g3hv-75wg-m249 | Moderate | 14.0.2 / 11.0.1 | Build/dev tooling only, not in the runtime path |

## Root cause

The lockfile pins versions published before the advisories; there is no automated dependency-update or audit gate in the project's CI.

## Corrective action

`pnpm up @sveltejs/kit@^3.1.1 @sveltejs/adapter-node@^6.0.1 axios@latest` (pulls follow-redirects >= 1.16.2), regenerate the lockfile, rerun `pnpm audit`, the team's Playwright suites and `scripts/team/run_security.sh`.

## Preventive action

Add `pnpm audit --audit-level=high` and `pip-audit` as CI steps (fail on High), enable Dependabot/Renovate for `frontend/` and `backend/`.
