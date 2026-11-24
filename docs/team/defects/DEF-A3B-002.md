# DEF-A3B-002: API answers any Origin with `Access-Control-Allow-Origin: *` (CORS allow-all in the shipped Docker env)

| Field | Value |
|---|---|
| Component | `.env.docker:34` `CORS_ALLOW_ALL=True` -> `backend/crm/settings.py:606` `CORS_ORIGIN_ALLOW_ALL`; the explicit allow-list at lines 607-612 (`http://localhost:5181,http://127.0.0.1:5181`) is therefore ignored |
| Found by | Area 3b: Playwright control check SC-05 (pre-flight `OPTIONS /api/leads/` with `Origin: http://evil.example`), ZAP plugin 10098 "Cross-Domain Misconfiguration" on `GET /api/leads/` |
| Requirement / rule | Security control "CORS restricted to the application's own origin" |
| Severity | **Minor (Low risk)**: credentials are not allowed (`Access-Control-Allow-Credentials` absent) and the API authenticates with a Bearer header, not cookies, so a foreign page cannot read data without already holding a token; it does widen the attack surface (any site can script the API with a stolen token, and the allow-list is silently bypassed if a deployment copies `.env.docker`) |
| Priority | Low |
| Status | Open |
| Triage decision | Accept for the deployment config; keep for local dev only with a warning |
| Pareto category | Security configuration (CORS) |
| Linked risk | **R-07** Security misconfiguration of the W1/W2 screens (headers, CORS) (`docs/team/mgmt/03_risk_register.md`) |

## Evidence

`security_headers.json` -> `api_OPTIONS_foreign_origin`: HTTP 200, `access-control-allow-origin: *`, `access-control-allow-credentials: null`. ZAP: "Cross-Domain Misconfiguration", evidence `access-control-allow-origin: *`.

## Root cause

The Docker env file is written for convenience in development and is also the documented quick-start configuration; the safe default in `settings.py` (allow-list) is overridden by it.

## Corrective / preventive action

Set `CORS_ALLOW_ALL=False` in `.env.docker` and rely on `CORS_ALLOWED_ORIGINS`; refuse `CORS_ALLOW_ALL=True` when `ENV_TYPE != dev` (same pattern the settings already use for `SECRET_KEY`, lines 24-28); keep SC-05 as a regression check.
