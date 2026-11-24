# DEF-A3B-001: UI pages of both workflows are served without CSP, X-Frame-Options and X-Content-Type-Options

| Field | Value |
|---|---|
| Component | SvelteKit frontend: `frontend/vite.config.js:20-29` (`sveltekit({...})` has no `csp` option), `frontend/src/hooks.server.ts:239-` (`handle` sets no security headers); affects `/login`, `/leads`, `/leads/new`, `/leads/<id>`, `/leads/<id>/edit` |
| Found by | Area 3b: Playwright control check SC-04 (`session_controls.spec.ts`) and OWASP ZAP 2.17.0 passive scan (plugins 10038, 10020, 10021), 2026-11-24/25 |
| Requirement / rule | Security control "browser hardening headers" (OWASP ASVS V14.4 / OWASP Secure Headers); protects W1/W2 forms |
| Severity | **Major (Medium risk)**: the lead page with the "Convert lead" button and the edit form can be framed by another site (clickjacking an irreversible conversion), and there is no CSP to limit injected or third-party script (see DEF-A3B-003) |
| Priority | Medium |
| Status | Open |
| Triage decision | Accept; fix in the frontend server hook (no business-logic change) |
| Pareto category | Security configuration (headers) |
| Linked risk | **R-07** Security misconfiguration of the W1/W2 screens (headers, CORS) (`docs/team/mgmt/03_risk_register.md`) |

## Steps to reproduce

1. `bash scripts/team/run_security.sh` (Playwright through ZAP passive proxy).
2. Read `docs/team/results/area3b_raw/security/security_headers.json` (`ui_GET_leads`) and `zap_alerts_summary.md`.

## Expected

Every HTML response carries `Content-Security-Policy` (at least `frame-ancestors 'none'`, script-src limited to self + nonce), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` (the Django API already sends XFO DENY, nosniff and `Referrer-Policy: same-origin`).

## Actual

`GET /leads` (UI, HTTP 200): `content-security-policy: null, x-frame-options: null, x-content-type-options: null, referrer-policy: null` (SC-04 FAIL). ZAP: "Content Security Policy (CSP) Header Not Set" (Medium), "Missing Anti-clickjacking Header" (Medium) and "X-Content-Type-Options Header Missing" (Low) on `/leads/<id>`, `/leads/<id>/edit`, `/leads/new`, `/login`.

## Root cause

Security headers were implemented on the Django side only (`SecurityMiddleware`, `XFrameOptionsMiddleware`, `backend/crm/settings.py:91-99,622`), but the browser never talks to Django in this architecture: all pages come from the SvelteKit server, which has no header policy. The split architecture moved the trust boundary without moving the control.

## Corrective action

In `hooks.server.ts` `handle`: `response.headers.set('X-Frame-Options','DENY')`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`; and enable SvelteKit's built-in CSP (`sveltekit({ csp: { mode: 'auto', directives: { 'default-src': ['self'], 'frame-ancestors': ['none'], ... } } })`). Re-run SC-04 and ZAP (expected: the three alerts disappear).

## Preventive action

Keep SC-04 as a regression check (it fails until fixed); add a header check to CI; document the trust boundary (browser -> SvelteKit) in the threat model.

Note: measured on the dev server (`pnpm dev`); the production `node build` server uses the same `handle`, so the gap applies there too (verified in code, not run).
