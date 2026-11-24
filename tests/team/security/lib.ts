// Shared helpers for the area-3b security suite.
import { request, type APIRequestContext, type Browser, type BrowserContext } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { randomUUID } from 'node:crypto';

export const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
export const TOKENS_FILE = path.join(REPO_ROOT, 'tests/team/.auth/area3b_tokens.json');
export const RAW_DIR = path.join(REPO_ROOT, 'docs/team/results/area3b_raw/security');
export const UI = process.env.UI_URL ?? 'http://localhost:5181';
export const API = process.env.API_URL ?? 'http://localhost:8000';
/** When set (e.g. http://localhost:8090) every browser and API request goes through OWASP ZAP. */
export const ZAP_PROXY = process.env.ZAP_PROXY || undefined;

export type Role = 'admin' | 'user' | 'user2';
export interface Tokens {
  org: { id: string; name: string };
  users: Record<Role, { email: string; role: string; user_id: string; profile_id: string; access: string; refresh: string }>;
}
export const tokens = (): Tokens => JSON.parse(fs.readFileSync(TOKENS_FILE, 'utf8'));

/** Unique synthetic e-mail for this workstream (never collides with other agents' data). */
export const secEmail = () => `sec.${randomUUID()}@example.com`;

const proxy = ZAP_PROXY ? { server: ZAP_PROXY } : undefined;

/** API client for a role (undefined = anonymous), through ZAP when configured. */
export async function api(role?: Role): Promise<APIRequestContext> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (role) headers.Authorization = `Bearer ${tokens().users[role].access}`;
  return request.newContext({ baseURL: API, extraHTTPHeaders: headers, proxy });
}

/** Browser context signed in as `role` by injecting the three cookies hooks.server.ts reads. */
export async function uiAs(browser: Browser, role?: Role): Promise<BrowserContext> {
  const ctx = await browser.newContext({ proxy });
  if (role) {
    const t = tokens();
    const u = t.users[role];
    await ctx.addCookies([
      { name: 'jwt_access', value: u.access, domain: 'localhost', path: '/', httpOnly: true, sameSite: 'Lax' },
      { name: 'jwt_refresh', value: u.refresh, domain: 'localhost', path: '/', httpOnly: true, sameSite: 'Lax' },
      { name: 'org', value: t.org.id, domain: 'localhost', path: '/', sameSite: 'Strict' }
    ]);
  }
  return ctx;
}

export interface CheckRecord {
  id: string;
  role: string;
  action: string;
  channel: 'UI' | 'API';
  requirement: string;
  expected: string;
  observed: string;
  result: 'PASS' | 'FAIL';
  evidence: string;
  at: string;
}

/** Write the access-check table (JSON + Markdown) produced by the run. */
export function writeChecks(file: string, checks: CheckRecord[], meta: Record<string, unknown>) {
  fs.mkdirSync(RAW_DIR, { recursive: true });
  fs.writeFileSync(path.join(RAW_DIR, `${file}.json`), JSON.stringify({ ...meta, checks }, null, 2));
  const esc = (s: string) => s.replace(/\|/g, '\\|').replace(/\n/g, ' ');
  const lines = [
    `# Security checks verified by Playwright (${file})`,
    '',
    ...Object.entries(meta).map(([k, v]) => `* ${k}: \`${typeof v === 'string' ? v : JSON.stringify(v)}\``),
    '',
    '| ID | Role | Action | Channel | Req. | Expected | Observed | Result | Evidence |',
    '|---|---|---|---|---|---|---|---|---|',
    ...checks.map((c) =>
      `| ${c.id} | ${c.role} | ${esc(c.action)} | ${c.channel} | ${c.requirement} | ${esc(c.expected)} | ${esc(c.observed)} | **${c.result}** | ${esc(c.evidence)} |`
    ),
    '',
    `Totals: ${checks.filter((c) => c.result === 'PASS').length} PASS / ${checks.filter((c) => c.result === 'FAIL').length} FAIL of ${checks.length}.`,
    ''
  ];
  fs.writeFileSync(path.join(RAW_DIR, `${file}.md`), lines.join('\n'));
}
