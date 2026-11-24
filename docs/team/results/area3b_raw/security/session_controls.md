# Security checks verified by Playwright (session_controls)

* run_at: `2026-11-24T20:05:03.584Z`
* ui: `http://localhost:5181`
* api: `http://localhost:8000`
* zap_proxy: `http://localhost:8090`

| ID | Role | Action | Channel | Req. | Expected | Observed | Result | Evidence |
|---|---|---|---|---|---|---|---|---|
| SC-01 | USER (sqe.user2, real sign-in) | Cookie jwt_access attributes | UI | Session control | HttpOnly=true, SameSite=Lax\|Strict, Secure=true on HTTPS deployments (dev over http: false by design) | HttpOnly=true, SameSite=Lax, Secure=false, lifetime=1.0 d | **PASS** | session_set_cookie_headers.json |
| SC-02 | USER (sqe.user2, real sign-in) | Cookie jwt_refresh attributes | UI | Session control | HttpOnly=true, SameSite=Lax\|Strict, Secure=true on HTTPS deployments (dev over http: false by design) | HttpOnly=true, SameSite=Lax, Secure=false, lifetime=365.0 d | **PASS** | session_set_cookie_headers.json |
| SC-03 | USER (sqe.user2) | Cookie org attributes | UI | Session control | SameSite=Strict; holds only the org id (not a credential); HttpOnly not required | HttpOnly=true, SameSite=Strict, Secure=false, lifetime=365.0 d | **PASS** | session_set_cookie_headers.json |
| SC-04 | USER | UI page /leads security headers | UI | Security headers | CSP, X-Frame-Options (or frame-ancestors), X-Content-Type-Options, Referrer-Policy present | missing: content-security-policy, x-frame-options, x-content-type-options, referrer-policy | **FAIL** | security_headers.json |
| SC-05 | any | API CORS pre-flight from a foreign origin (OPTIONS /api/leads/) | API | CORS | foreign origin not allowed (no Access-Control-Allow-Origin for http://evil.example) | HTTP 200, Access-Control-Allow-Origin=*, Allow-Credentials=absent; API X-Frame-Options=DENY, X-Content-Type-Options=nosniff | **FAIL** | security_headers.json |

Totals: 3 PASS / 2 FAIL of 5.
