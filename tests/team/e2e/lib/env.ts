// Shared helpers for the Area 3a Playwright suite (use cases, usability, a11y).
//
// * Fast sign-in = cookie injection of the three cookies hooks.server.ts reads
//   (jwt_access, jwt_refresh, org), using tokens minted by global-setup.ts.
// * Real sign-in = magic-link flow (UI -> token read from the local DB -> verify
//   page -> org picker), see magicLinkLogin().
// * Postconditions are read back through the REST API with the actor's own
//   Bearer token (and, where the rule is about visibility, with other actors).
// * Every record a test creates is registered and deleted in afterAll
//   (cleanupCreated), so the shared org is left as we found it.
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { expect, test, type BrowserContext, type Page } from '@playwright/test';

export const E2E_DIR = path.resolve(__dirname, '..');
export const REPO_ROOT = path.resolve(E2E_DIR, '../../..');
export const TOKENS_FILE = path.join(E2E_DIR, '.auth/tokens.json');
export const UI = process.env.E2E_UI_URL ?? 'http://localhost:5181';
export const API = process.env.E2E_API_URL ?? 'http://localhost:8000';

export type Who = 'admin' | 'user' | 'user2';
type Tokens = {
  org: { id: string; name: string };
  users: Record<Who, { email: string; role: string; user_id: string; profile_id: string; access: string; refresh: string }>;
};

let cached: Tokens | null = null;
export function tokens(): Tokens {
  if (!cached) cached = JSON.parse(fs.readFileSync(TOKENS_FILE, 'utf8')) as Tokens;
  return cached;
}

/** Unique, synthetic, clearly-ours data. */
export const uid = () => crypto.randomUUID().slice(0, 8);
export const uniqueEmail = (prefix = 'e2e') => `${prefix}.${crypto.randomUUID()}@example.com`;

/** Fast login: inject the three cookies the SvelteKit server hook reads. */
export async function loginWithCookies(context: BrowserContext, who: Who) {
  const t = tokens();
  const u = t.users[who];
  const base = { domain: 'localhost', path: '/', httpOnly: true, sameSite: 'Lax' as const };
  await context.addCookies([
    { name: 'jwt_access', value: u.access, ...base },
    { name: 'jwt_refresh', value: u.refresh, ...base },
    { name: 'org', value: t.org.id, ...base }
  ]);
}

/** Real passwordless sign-in through the UI (magic link). */
export async function magicLinkLogin(page: Page, who: Who) {
  const t = tokens();
  const email = t.users[who].email;
  await page.goto(`${UI}/login`);
  await page.fill('#email', email);
  await page.getByRole('button', { name: /continue with email/i }).click();
  // The request is async; poll the DB for the newest unused token.
  let token = '';
  for (let i = 0; i < 20 && token.length !== 64; i++) {
    await page.waitForTimeout(500);
    const r = spawnSync('bash', ['scripts/team/magic_link_token.sh', email], { cwd: REPO_ROOT, encoding: 'utf8' });
    token = (r.stdout ?? '').trim();
  }
  expect(token, 'magic-link token stored for the address').toHaveLength(64);
  await page.goto(`${UI}/login/verify?token=${token}`);
  await page.getByRole('button', { name: /continue to bottlecrm/i }).click();
  await page.waitForURL(/\/org/, { timeout: 20_000 });
  await page.getByRole('button', { name: new RegExp(t.org.name, 'i') }).click();
  await page.waitForURL((u) => !u.pathname.startsWith('/org') && !u.pathname.startsWith('/login'), { timeout: 20_000 });
  return token;
}

// ---------------------------------------------------------------- REST API
export type ApiResult = { status: number; body: any };

export async function api(who: Who, method: string, url: string, body?: unknown): Promise<ApiResult> {
  const res = await fetch(`${API}${url}`, {
    method,
    headers: {
      Authorization: `Bearer ${tokens().users[who].access}`,
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {})
    },
    body: body !== undefined ? JSON.stringify(body) : undefined
  });
  const text = await res.text();
  let parsed: any = text;
  try {
    parsed = JSON.parse(text);
  } catch {
    /* keep text */
  }
  return { status: res.status, body: parsed };
}

/** GET /api/leads/<id>/ as `who` -> lead_obj (or null with the status). */
export async function readLead(who: Who, id: string) {
  const r = await api(who, 'GET', `/api/leads/${id}/`);
  return { status: r.status, lead: r.status === 200 ? r.body.lead_obj : null };
}

/** Open leads visible to `who` whose e-mail contains `email` (converted are never listed). */
export async function leadsByEmail(who: Who, email: string) {
  const r = await api(who, 'GET', `/api/leads/?email=${encodeURIComponent(email)}&limit=100`);
  expect(r.status).toBe(200);
  return [...(r.body.open_leads?.open_leads ?? []), ...(r.body.close_leads?.close_leads ?? [])];
}

/** Open leads visible to `who` whose first or last name contains `name`. */
export async function leadsByName(who: Who, name: string) {
  const r = await api(who, 'GET', `/api/leads/?name=${encodeURIComponent(name)}&limit=100`);
  expect(r.status).toBe(200);
  return [...(r.body.open_leads?.open_leads ?? []), ...(r.body.close_leads?.close_leads ?? [])];
}

/** Accounts visible to `who` whose name contains `name`. */
export async function accountsByName(who: Who, name: string) {
  const r = await api(who, 'GET', `/api/accounts/?name=${encodeURIComponent(name)}&limit=100`);
  expect(r.status).toBe(200);
  return [...(r.body.active_accounts?.open_accounts ?? []), ...(r.body.closed_accounts?.close_accounts ?? [])];
}

/** Opportunities (deals) attached to an account, as ADMIN. */
export async function opportunitiesOfAccount(accountId: string) {
  const r = await api('admin', 'GET', `/api/opportunities/?account=${accountId}&limit=100`);
  expect(r.status).toBe(200);
  return r.body.opportunities as any[];
}

/**
 * Full read-back of a conversion: lead converted, the three records exist and
 * point at each other, the lead left the open list.
 */
export async function expectConverted(who: Who, leadId: string, email: string, company: string, ids: { account?: string | null } = {}) {
  const { lead } = await readLead(who, leadId);
  expect(lead.status).toBe('converted');
  const accounts = await accountsByName('admin', company);
  const account = accounts.find((a: any) => a.name === company);
  expect(account, `account "${company}" created by the conversion`).toBeTruthy();
  if (ids.account) expect(account.id).toBe(ids.account);
  track('accounts', account.id);
  const opps = await opportunitiesOfAccount(account.id);
  expect(opps, 'exactly one deal for the converted lead').toHaveLength(1);
  track('opportunities', opps[0].id);
  const contacts = await api('admin', 'GET', `/api/contacts/?email=${encodeURIComponent(email)}`);
  const contact = (contacts.body.results ?? []).find((c: any) => c.email === email);
  expect(contact, `contact with ${email}`).toBeTruthy();
  track('contacts', contact.id);
  expect(await leadsByEmail('admin', email), 'converted lead left the open/closed lists').toHaveLength(0);
  return { account, opportunity: opps[0], contact };
}

// ------------------------------------------------------------ cleanup
const created: { kind: 'leads' | 'accounts' | 'contacts' | 'opportunities'; id: string }[] = [];
export function track(kind: 'leads' | 'accounts' | 'contacts' | 'opportunities', id: string | null | undefined) {
  if (id) created.push({ kind, id });
}

/** Creates a lead through the API as `who` (test setup) and registers it for cleanup. */
export async function createLeadApi(who: Who, body: Record<string, unknown>) {
  const r = await api(who, 'POST', '/api/leads/', body);
  expect(r.status, JSON.stringify(r.body)).toBe(200);
  track('leads', r.body.id);
  return r.body.id as string;
}

/** Deletes everything this worker created, as ADMIN (dependants first). */
export async function cleanupCreated() {
  const order = ['opportunities', 'contacts', 'leads', 'accounts'];
  const items = created.splice(0).sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind));
  for (const it of items) {
    const r = await api('admin', 'DELETE', `/api/${it.kind}/${it.id}/`);
    if (![200, 204, 404].includes(r.status)) {
      console.warn(`[cleanup] DELETE /api/${it.kind}/${it.id}/ -> ${r.status} ${JSON.stringify(r.body).slice(0, 200)}`);
    }
  }
}

// ------------------------------------------------------- hydration waits
// The UI is SvelteKit served by the Vite dev server; the HTML (SSR) arrives
// long before the client JS hydrates (observed 5-20 s on this machine). An
// action fired before hydration submits the form natively (no client checks).
// `networkidle` is not a reliable signal (the app also calls Google
// Analytics), so readiness is proven behaviourally: a reactive hint must
// react to typing.

// If a page has not hydrated after 40 s (seen once in ~30 runs while other
// workstreams loaded the shared dev server: the page never hydrated), it is
// reloaded once and the retry is recorded as a 'hydration-retry' annotation.
async function untilHydrated(page: Page, probe: () => Promise<void>) {
  try {
    await expect(probe).toPass({ timeout: 40_000 });
  } catch {
    test.info().annotations.push({ type: 'hydration-retry', description: `reloaded ${page.url()} after 40 s without hydration` });
    await page.reload();
    await expect(probe).toPass({ timeout: 60_000 });
  }
}

/** New-lead / edit-lead form: the Estimated-value hint re-renders as you type. */
export async function waitForLeadFormReady(page: Page) {
  const amount = page.locator('#f-amount');
  const original = await amount.inputValue();
  const digit = original.includes('7') ? '3' : '7';
  const hint = page.locator('#f-amount ~ p.v2-hint');
  await untilHydrated(page, async () => {
    await amount.fill(digit);
    // SSR text is either the placeholder sentence or the original amount;
    // only the hydrated component formats the newly typed digit.
    await expect(hint).toContainText(digit, { timeout: 1_000 });
  });
  await amount.fill(original);
}

/** Lead detail page: "Add note" becomes enabled only once Svelte binds the textarea. */
export async function waitForLeadPageReady(page: Page) {
  const note = page.locator('textarea[name=comment]');
  const add = page.getByRole('button', { name: 'Add note' });
  await untilHydrated(page, async () => {
    await note.fill('x');
    await expect(add).toBeEnabled({ timeout: 1_000 });
  });
  await note.fill('');
}

/** Lead id from a /leads/<uuid> URL. */
export const leadIdFromUrl = (url: string) => url.match(/\/leads\/([0-9a-f-]{36})/)?.[1] ?? '';

/** The status pill in the lead page's right rail. */
export const statusPill = (page: Page) => page.locator('dl.v2-kv dt:text-is("Status") + dd .v2-pill');
