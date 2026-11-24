// Area 3b - security controls observed through normal application actions:
//   * a REAL passwordless sign-in (magic link) as sqe.user2, so the session
//     cookies are issued by the application itself (Set-Cookie seen by ZAP),
//   * the attributes of the issued cookies (HttpOnly / Secure / SameSite / expiry),
//   * the security response headers of the UI and of the API.
// Observations only (no attack). Output:
// docs/team/results/area3b_raw/security/session_controls.{json,md}
import { test, expect } from '@playwright/test';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { uiAs, api, tokens, writeChecks, RAW_DIR, REPO_ROOT, UI, API, ZAP_PROXY, type CheckRecord } from './lib';

test.describe.configure({ mode: 'serial' });
const checks: CheckRecord[] = [];
const rec = (c: Omit<CheckRecord, 'at'>) => checks.push({ ...c, at: new Date().toISOString() });

test.afterAll(() => {
  writeChecks('session_controls', checks, { run_at: new Date().toISOString(), ui: UI, api: API, zap_proxy: ZAP_PROXY ?? 'none' });
});

test('SC-01..03 cookies issued by the real magic-link sign-in', async ({ browser }) => {
  const email = tokens().users.user2.email;
  const ctx = await uiAs(browser);
  const page = await ctx.newPage();
  const setCookies: { url: string; status: number; setCookie: string[] }[] = [];
  page.on('response', async (r) => {
    const sc = (await r.headersArray()).filter((h) => h.name.toLowerCase() === 'set-cookie').map((h) => h.value);
    // Never persist token values: keep the cookie name and attributes only.
    if (sc.length) setCookies.push({ url: r.url().replace(UI, '').replace(/token=[0-9a-f]+/, 'token=<redacted>'), status: r.status(), setCookie: sc.map((v) => v.replace(/=([^;]*)/, '=<redacted>')) });
  });
  await page.goto(`${UI}/login`);
  await page.fill('#email', email);
  await page.getByRole('button', { name: /continue with email/i }).click();
  await page.waitForTimeout(2500);
  const tok = spawnSync('bash', ['scripts/team/magic_link_token.sh', email], { cwd: REPO_ROOT, encoding: 'utf8' }).stdout.trim();
  expect(tok, 'magic-link token (rate limit: 5 per address per hour)').toMatch(/^[0-9a-f]{64}$/);
  await page.goto(`${UI}/login/verify?token=${tok}`);
  await page.getByRole('button', { name: /continue to bottlecrm/i }).click();
  await page.waitForURL(/\/org/, { timeout: 30_000 });
  await page.getByRole('button', { name: new RegExp(tokens().org.name, 'i') }).click();
  await page.waitForLoadState('networkidle');
  // Normal actions inside the session (both workflows' screens).
  await page.goto(`${UI}/leads`);
  await page.goto(`${UI}/leads/new`);
  const jar = await ctx.cookies(UI);
  await ctx.close();
  fs.writeFileSync(path.join(RAW_DIR, 'session_set_cookie_headers.json'), JSON.stringify({
    run_at: new Date().toISOString(), note: 'cookie values redacted', set_cookie: setCookies,
    jar: jar.map((c) => ({ ...c, value: '<redacted>' }))
  }, null, 2));
  const c = (n: string) => jar.find((x) => x.name === n);
  const days = (x?: { expires: number }) => (x && x.expires > 0 ? ((x.expires * 1000 - Date.now()) / 86_400_000).toFixed(1) : 'session');
  for (const [id, name] of [['SC-01', 'jwt_access'], ['SC-02', 'jwt_refresh']] as const) {
    const k = c(name);
    rec({
      id, role: 'USER (sqe.user2, real sign-in)', action: `Cookie ${name} attributes`, channel: 'UI', requirement: 'Session control',
      expected: 'HttpOnly=true, SameSite=Lax|Strict, Secure=true on HTTPS deployments (dev over http: false by design)',
      observed: k ? `HttpOnly=${k.httpOnly}, SameSite=${k.sameSite}, Secure=${k.secure}, lifetime=${days(k)} d` : 'cookie not set',
      result: k && k.httpOnly && k.sameSite !== 'None' ? 'PASS' : 'FAIL', evidence: 'session_set_cookie_headers.json'
    });
  }
  const o = c('org');
  rec({
    id: 'SC-03', role: 'USER (sqe.user2)', action: 'Cookie org attributes', channel: 'UI', requirement: 'Session control',
    expected: 'SameSite=Strict; holds only the org id (not a credential); HttpOnly not required',
    observed: o ? `HttpOnly=${o.httpOnly}, SameSite=${o.sameSite}, Secure=${o.secure}, lifetime=${days(o)} d` : 'cookie not set',
    result: o && o.sameSite === 'Strict' ? 'PASS' : 'FAIL', evidence: 'session_set_cookie_headers.json'
  });
  expect(c('jwt_access')?.httpOnly).toBe(true);
  expect(c('jwt_refresh')?.httpOnly).toBe(true);
});

test('SC-04..05 security response headers of the UI and the API', async ({ browser }) => {
  const ctx = await uiAs(browser, 'user');
  const page = await ctx.newPage();
  const resp = await page.goto(`${UI}/leads`);
  const uiH = resp ? await resp.allHeaders() : {};
  await ctx.close();
  const a = await api('user');
  const r = await a.get('/api/leads/?limit=1');
  const apiH = r.headers();
  // CORS: what does the API answer to a foreign Origin? (a normal browser pre-flight, no attack)
  const pre = await a.fetch('/api/leads/', { method: 'OPTIONS', headers: { Origin: 'http://evil.example', 'Access-Control-Request-Method': 'POST' } });
  const preH = pre.headers();
  await a.dispose();
  const pick = (h: Record<string, string>) => Object.fromEntries(
    ['content-security-policy', 'x-frame-options', 'x-content-type-options', 'referrer-policy', 'strict-transport-security',
      'cross-origin-opener-policy', 'permissions-policy', 'access-control-allow-origin', 'access-control-allow-credentials', 'server', 'vary']
      .map((k) => [k, h[k] ?? null]));
  fs.writeFileSync(path.join(RAW_DIR, 'security_headers.json'), JSON.stringify({
    run_at: new Date().toISOString(),
    ui_GET_leads: { status: resp?.status(), headers: pick(uiH) },
    api_GET_leads: { status: r.status(), headers: pick(apiH) },
    api_OPTIONS_foreign_origin: { status: pre.status(), headers: pick(preH) }
  }, null, 2));
  const missing = (h: Record<string, string>, ks: string[]) => ks.filter((k) => !h[k]);
  const uiMissing = missing(uiH, ['content-security-policy', 'x-frame-options', 'x-content-type-options', 'referrer-policy']);
  rec({
    id: 'SC-04', role: 'USER', action: 'UI page /leads security headers', channel: 'UI', requirement: 'Security headers',
    expected: 'CSP, X-Frame-Options (or frame-ancestors), X-Content-Type-Options, Referrer-Policy present',
    observed: uiMissing.length ? `missing: ${uiMissing.join(', ')}` : 'all present', result: uiMissing.length ? 'FAIL' : 'PASS',
    evidence: 'security_headers.json'
  });
  const acao = preH['access-control-allow-origin'];
  rec({
    id: 'SC-05', role: 'any', action: 'API CORS pre-flight from a foreign origin (OPTIONS /api/leads/)', channel: 'API', requirement: 'CORS',
    expected: 'foreign origin not allowed (no Access-Control-Allow-Origin for http://evil.example)',
    observed: `HTTP ${pre.status()}, Access-Control-Allow-Origin=${acao ?? 'absent'}, Allow-Credentials=${preH['access-control-allow-credentials'] ?? 'absent'}; API X-Frame-Options=${apiH['x-frame-options'] ?? 'absent'}, X-Content-Type-Options=${apiH['x-content-type-options'] ?? 'absent'}`,
    result: acao ? 'FAIL' : 'PASS', evidence: 'security_headers.json'
  });
});
