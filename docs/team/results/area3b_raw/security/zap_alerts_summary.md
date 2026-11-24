# OWASP ZAP passive scan - alert summary

* exported_at: `2026-11-25T01:06:14`
* zap_version: `2.17.0`
* image: `zaproxy/zap-stable:latest`
* mode: `passive only (proxy); spider and active scan not used`
* messages_proxied: `14315`
* alert_instances: `4734`
* alert instances: 4734, alert types: 15

| Risk | Confidence | Plugin | Alert | CWE | Instances | Example URL(s) | Param / evidence (first instance) |
|---|---|---|---|---|---|---|---|
| Medium | Low | 10202 | Absence of Anti-CSRF Tokens | 352 | 11 | http://localhost:5181/leads<br>http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213<br>http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (+6 more) | <form method="POST" style="display:flex;flex-direction:column;gap:9px"> |
| Medium | High | 10038 | Content Security Policy (CSP) Header Not Set | 693 | 14 | http://localhost:5181/<br>http://localhost:5181/leads<br>http://localhost:5181/leads/0faa2dd2-6da5-4d1e-a80a-4e813b36824a (+10 more) |  |
| Medium | Medium | 10098 | Cross-Domain Misconfiguration | 264 | 1 | http://localhost:8000/api/leads/ | access-control-allow-origin: * |
| Medium | Medium | 10020 | Missing Anti-clickjacking Header | 1021 | 11 | http://localhost:5181/<br>http://localhost:5181/leads<br>http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213 (+7 more) | x-frame-options |
| Medium | High | 90003 | Sub Resource Integrity Attribute Missing | 345 | 24 | http://localhost:5181/<br>http://localhost:5181/leads<br>http://localhost:5181/leads/0faa2dd2-6da5-4d1e-a80a-4e813b36824a (+8 more) | <link       href="https://fonts.googleapis.com/css2?family=Geist:wght@100..900&family=Geist+Mono:wght@100..900&family=I |
| Low | Medium | 10017 | Cross-Domain JavaScript Source File Inclusion | 829 | 12 | http://localhost:5181/<br>http://localhost:5181/leads<br>http://localhost:5181/leads/0faa2dd2-6da5-4d1e-a80a-4e813b36824a (+8 more) | https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN / <script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script> |
| Low | Medium | 2 | Private IP Disclosure | 497 | 1 | http://localhost:5181/node_modules/.pnpm/@sentry+conventions@0.27.0/node_modules/@sentry/conventions/dist/attributes.mjs?v=07d62b93 | 10.1.2.80 |
| Low | High | 10036 | Server Leaks Version Information via "Server" HTTP Response Header Field | 497 | 18 | http://localhost:8000/api/accounts/942e74ed-317e-4c16-bce4-60b88e432c3d/<br>http://localhost:8000/api/contacts/eee513c9-1963-4323-805b-bb1ec573e165/<br>http://localhost:8000/api/leads/ (+7 more) | WSGIServer/0.2 CPython/3.12.16 |
| Low | Low | 10096 | Timestamp Disclosure - Unix | 497 | 1 | http://localhost:5181/node_modules/.pnpm/@sentry+conventions@0.27.0/node_modules/@sentry/conventions/dist/attributes.mjs?v=07d62b93 | 1732847252 |
| Low | Medium | 10021 | X-Content-Type-Options Header Missing | 693 | 4474 | http://localhost:5181/<br>http://localhost:5181/.svelte-kit/generated/dev/client/matchers.js<br>http://localhost:5181/.svelte-kit/generated/dev/client/nodes/0.js (+4470 more) | x-content-type-options |
| Informational | Low | 10029 | Cookie Poisoning | 565 | 1 | http://localhost:5181/org?/selectOrg | org_id |
| Informational | Medium | 10024 | Information Disclosure - Sensitive Information in URL | 598 | 3 | http://localhost:5181/?token=4lwWvaD-4GPT<br>http://localhost:5181/login/verify?token=d5bf89b4ee1193066418424b252036a277845aa379070e05130b080277f0a99c | token / token |
| Informational | Medium | 10027 | Information Disclosure - Suspicious Comments | 615 | 147 | http://localhost:5181/@vite/client<br>http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/Icon.svelte?v=07d62b93<br>http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/prefixed.js?v=07d62b93 (+86 more) | {SvelteKitPayload} from 'types'; */ |
| Informational | Medium | 10112 | Session Management Response Identified | -1 | 4 | http://localhost:5181/login<br>http://localhost:5181/login/verify?token=d5bf89b4ee1193066418424b252036a277845aa379070e05130b080277f0a99c<br>http://localhost:5181/org?/selectOrg | oauth_code_verifier / oauth_code_verifier |
| Informational | Low | 10031 | User Controllable HTML Element Attribute (Potential XSS) | 20 | 12 | http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save | first_name |
