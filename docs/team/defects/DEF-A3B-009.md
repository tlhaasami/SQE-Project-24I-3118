# DEF-A3B-009: Session cookies outlive the tokens they carry (refresh cookie 365 days vs 14-day token; access cookie 1 day vs 1-hour token); Secure only when NODE_ENV=production

| Field | Value |
|---|---|
| Component | `frontend/src/routes/(no-layout)/login/verify/+page.server.ts:61-74` and `frontend/src/routes/(no-layout)/org/+page.server.ts:101-121` (`maxAge: 60*60*24` for `jwt_access`, `60*60*24*365` for `jwt_refresh` and `org`, `secure: NODE_ENV === 'production'`); token lifetimes `backend/crm/settings.py:647-648` (`ACCESS_TOKEN_LIFETIME` 1 h, `REFRESH_TOKEN_LIFETIME` 14 d) |
| Found by | Area 3b: real magic-link sign-in through ZAP, Set-Cookie headers recorded by `session_controls.spec.ts` (SC-01..SC-03, `session_set_cookie_headers.json`) |
| Requirement / rule | Session management control (cookie attributes match token lifetime; Secure on HTTPS) |
| Severity | **Minor (Low risk)** |
| Priority | Low |
| Status | Open |
| Triage decision | Accept; align in the next frontend change |
| Pareto category | Session management |
| Linked risk | **R-09** Authentication / session handling weaknesses (`docs/team/mgmt/03_risk_register.md`) |

## Verified controls (good)

`jwt_access`, `jwt_refresh`: `HttpOnly`, `SameSite=Lax`, `Path=/`; `org`: `HttpOnly`, `SameSite=Strict` (SvelteKit's default HttpOnly). Tokens are never readable by page script. Refresh tokens rotate and are blacklisted after rotation (`settings.py:650-651`).

## Observation

```
/login/verify?token=<redacted>  303  jwt_access=<redacted>; Max-Age=86400; Path=/; HttpOnly; SameSite=Lax
                                     jwt_refresh=<redacted>; Max-Age=31536000; Path=/; HttpOnly; SameSite=Lax
/org?/selectOrg                 303  ... org=<redacted>; Max-Age=31536000; Path=/; HttpOnly; SameSite=Strict
```
No `Secure` attribute: expected on the local http dev server, but the flag depends on `NODE_ENV` rather than on the request scheme, so an HTTPS deployment that does not set `NODE_ENV=production` (e.g. running `pnpm dev`/preview behind TLS) sends the JWTs without `Secure`.

## Impact

A browser keeps a dead refresh token for up to a year (harmless by itself, server rejects it) but the mismatch shows the cookie lifetime is not derived from the token lifetime; a future increase of the token lifetime would silently be honoured for a year. Missing `Secure` would expose the JWTs on any plain-HTTP request to the same host.

## Corrective / preventive action

Derive `maxAge` from the token `exp` claim (or from shared constants: 3600 / 14 days); set `secure: url.protocol === 'https:'` or always `true` outside localhost; keep SC-01/02 in the security suite.
