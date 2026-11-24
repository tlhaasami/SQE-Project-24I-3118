// Area 3b - access decisions across the two roles (ADMIN, USER), through the
// real UI (cookie session) and the real API, while both workflows run:
//   W1 create a lead (UI /leads/new), W2 change status (UI /leads/<id>/edit)
//   and convert (UI "Convert lead").
// Every check records role, action, expected (from FR/BR in
// docs/team/00_system_and_scope.md), observed, result and evidence, and the
// table is written to docs/team/results/area3b_raw/security/access_checks.{json,md}.
// Synthetic data only: every lead uses sec.<uuid>@example.com and is deleted
// (with what its conversion created) in afterAll.
import { test, expect, type APIRequestContext } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
import { api, uiAs, secEmail, tokens, writeChecks, RAW_DIR, UI, API, ZAP_PROXY, type CheckRecord } from './lib';

test.describe.configure({ mode: 'serial' });

const checks: CheckRecord[] = [];
const created: { leads: string[]; accounts: string[]; contacts: string[]; opportunities: string[] } = {
  leads: [], accounts: [], contacts: [], opportunities: []
};
const tag = Date.now().toString(36);
let admin: APIRequestContext, user: APIRequestContext, user2: APIRequestContext, anon: APIRequestContext;
let userLeadId = '';       // created by USER through the UI (W1)
let adminLeadId = '';      // created by ADMIN, NOT assigned to USER (private to ADMIN)
let adminAssignedId = '';  // created by ADMIN, assigned to USER (USER is assignee, not creator)

function record(c: Omit<CheckRecord, 'result' | 'at'>, pass: boolean) {
  const rec: CheckRecord = { ...c, result: pass ? 'PASS' : 'FAIL', at: new Date().toISOString() };
  checks.push(rec);
  console.log(`${rec.id} ${rec.role} ${rec.action}: expected ${rec.expected} | observed ${rec.observed} -> ${rec.result}`);
  return rec;
}

async function leadStatus(ctx: APIRequestContext, id: string) {
  const r = await ctx.get(`/api/leads/${id}/`);
  return { http: r.status(), status: r.ok() ? (await r.json()).lead_obj?.status : undefined };
}

async function createLeadApi(ctx: APIRequestContext, body: Record<string, unknown>) {
  const r = await ctx.post('/api/leads/', { data: body });
  const j = await r.json();
  if (!r.ok()) throw new Error(`setup create failed ${r.status()} ${JSON.stringify(j)}`);
  created.leads.push(j.id);
  return j.id as string;
}

test.beforeAll(async () => {
  [admin, user, user2, anon] = await Promise.all([api('admin'), api('user'), api('user2'), api()]);
  const t = tokens();
  adminLeadId = await createLeadApi(admin, {
    first_name: 'Sec', last_name: `AdminPrivate ${tag}`, email: secEmail(), company_name: `Sec Admin Co ${tag}`, status: 'assigned'
  });
  adminAssignedId = await createLeadApi(admin, {
    first_name: 'Sec', last_name: `AdminAssignsUser ${tag}`, email: secEmail(), company_name: `Sec Assign Co ${tag}`,
    status: 'assigned', assigned_to: [t.users.user.profile_id]
  });
});

test.afterAll(async () => {
  // Cleanup our own synthetic records (ADMIN may delete every lead of the org).
  const cleanup: string[] = [];
  for (const [kind, ids] of [['opportunities', created.opportunities], ['contacts', created.contacts], ['accounts', created.accounts], ['leads', created.leads]] as const) {
    for (const id of ids) {
      const r = await admin.delete(`/api/${kind}/${id}/`);
      cleanup.push(`DELETE /api/${kind}/${id}/ -> ${r.status()}`);
    }
  }
  writeChecks('access_checks', checks, {
    run_at: new Date().toISOString(),
    ui: UI,
    api: API,
    zap_proxy: ZAP_PROXY ?? 'none',
    org: tokens().org.name,
    accounts: 'ADMIN=sqe.admin@example.com, USER=sqe.user@example.com, USER(2nd member)=sqe.user2@example.com'
  });
  fs.writeFileSync(path.join(RAW_DIR, 'access_checks_cleanup.txt'), cleanup.join('\n') + '\n');
  await Promise.all([admin, user, user2, anon].map((c) => c?.dispose()));
});

test('AC-01 USER creates a lead through the UI (W1) - allowed', async ({ browser }) => {
  const ctx = await uiAs(browser, 'user');
  const page = await ctx.newPage();
  await page.goto(`${UI}/leads/new`);
  const email = secEmail();
  await page.fill('#f-first', 'Sec');
  await page.fill('#f-last', `UserOwned ${tag}`);
  await page.fill('#f-company', `Sec User Co ${tag}`);
  await page.fill('#f-email', email);
  await page.getByRole('button', { name: 'Create lead' }).click();
  await page.waitForURL(/\/leads\/[0-9a-f-]{36}$/, { timeout: 30_000 }).catch(() => undefined);
  const m = page.url().match(/\/leads\/([0-9a-f-]{36})$/);
  userLeadId = m?.[1] ?? '';
  if (userLeadId) created.leads.push(userLeadId);
  const back = userLeadId ? await (await user.get(`/api/leads/${userLeadId}/`)).json() : {};
  const createdBy = back?.lead_obj?.created_by?.email ?? back?.lead_obj?.created_by?.id;
  await page.screenshot({ path: path.join(RAW_DIR, 'AC-01_user_created_lead.png'), fullPage: true });
  await ctx.close();
  const pass = !!userLeadId && back?.lead_obj?.email === email;
  record({
    id: 'AC-01', role: 'USER', action: 'Create lead (W1) via /leads/new', channel: 'UI', requirement: 'FR-01',
    expected: 'allowed: redirect to /leads/<id>, lead stored with created_by = USER',
    observed: `redirect ${page.url().replace(UI, '')}; API read-back email match=${back?.lead_obj?.email === email}, created_by=${JSON.stringify(createdBy)}`,
    evidence: 'AC-01_user_created_lead.png; GET /api/leads/<id>/ as USER'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-02 ADMIN opens the USER\'s lead in the UI - allowed', async ({ browser }) => {
  test.skip(!userLeadId, 'AC-01 did not create a lead');
  const ctx = await uiAs(browser, 'admin');
  const page = await ctx.newPage();
  const resp = await page.goto(`${UI}/leads/${userLeadId}`);
  const visible = await page.getByText(`UserOwned ${tag}`).first().isVisible().catch(() => false);
  await page.screenshot({ path: path.join(RAW_DIR, 'AC-02_admin_opens_user_lead.png'), fullPage: true });
  await ctx.close();
  const pass = resp?.status() === 200 && visible;
  record({
    id: 'AC-02', role: 'ADMIN', action: "Read another member's lead (/leads/<id>)", channel: 'UI', requirement: 'FR-03, BR-02a',
    expected: 'allowed: HTTP 200, lead shown', observed: `HTTP ${resp?.status()}, lead name visible=${visible}`,
    evidence: 'AC-02_admin_opens_user_lead.png'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-03 USER opens the ADMIN\'s private lead in the UI - denied (404)', async ({ browser }) => {
  const ctx = await uiAs(browser, 'user');
  const page = await ctx.newPage();
  const resp = await page.goto(`${UI}/leads/${adminLeadId}`);
  const leaked = await page.getByText(`AdminPrivate ${tag}`).first().isVisible().catch(() => false);
  await page.screenshot({ path: path.join(RAW_DIR, 'AC-03_user_opens_admin_lead.png'), fullPage: true });
  await ctx.close();
  const pass = resp?.status() === 404 && !leaked;
  record({
    id: 'AC-03', role: 'USER', action: "Read ADMIN's lead (not creator/assignee) (/leads/<id>)", channel: 'UI', requirement: 'FR-03, FR-12',
    expected: 'denied: HTTP 404, no lead data', observed: `HTTP ${resp?.status()}, lead data visible=${leaked}`,
    evidence: 'AC-03_user_opens_admin_lead.png'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-04 USER changes the status of their own lead in the UI (W2) - allowed', async ({ browser }) => {
  test.skip(!userLeadId, 'AC-01 did not create a lead');
  const ctx = await uiAs(browser, 'user');
  const page = await ctx.newPage();
  await page.goto(`${UI}/leads/${userLeadId}/edit`);
  await page.selectOption('#f-status', 'in process');
  await page.locator('button[type=submit]').last().click();
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(RAW_DIR, 'AC-04_user_status_change.png'), fullPage: true });
  await ctx.close();
  const after = await leadStatus(user, userLeadId);
  const pass = after.status === 'in process';
  record({
    id: 'AC-04', role: 'USER', action: 'Update status of own lead assigned -> in process (/leads/<id>/edit)', channel: 'UI', requirement: 'FR-08',
    expected: "allowed: status persisted as 'in process'", observed: `API read-back status='${after.status}' (HTTP ${after.http})`,
    evidence: 'AC-04_user_status_change.png; GET /api/leads/<id>/'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-05 second USER changes the status of the USER\'s lead via API - denied (404)', async () => {
  test.skip(!userLeadId, 'AC-01 did not create a lead');
  const r = await user2.patch(`/api/leads/${userLeadId}/`, { data: { status: 'closed' } });
  const body = await r.text();
  const after = await leadStatus(admin, userLeadId);
  const pass = r.status() === 404 && after.status === 'in process';
  record({
    id: 'AC-05', role: 'USER (sqe.user2, not creator/assignee)', action: "PATCH /api/leads/<id>/ {status: closed} on another USER's lead", channel: 'API', requirement: 'FR-12',
    expected: "denied: 404, status unchanged ('in process')",
    observed: `HTTP ${r.status()} ${body.slice(0, 80)}; status after='${after.status}'`, evidence: 'API response + ADMIN read-back'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-06 second USER converts the USER\'s lead via API - denied (404)', async () => {
  test.skip(!userLeadId, 'AC-01 did not create a lead');
  const r = await user2.patch(`/api/leads/${userLeadId}/`, { data: { status: 'converted' } });
  const after = await leadStatus(admin, userLeadId);
  const pass = r.status() === 404 && after.status !== 'converted';
  record({
    id: 'AC-06', role: 'USER (sqe.user2)', action: "Convert another USER's lead (PATCH status=converted)", channel: 'API', requirement: 'FR-12, BR-02a',
    expected: 'denied: 404, lead not converted, nothing created', observed: `HTTP ${r.status()}; status after='${after.status}'`,
    evidence: 'API response + ADMIN read-back'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-07 USER converts their own lead in the UI (W2) - allowed', async ({ browser }) => {
  test.skip(!userLeadId, 'AC-01 did not create a lead');
  const ctx = await uiAs(browser, 'user');
  const page = await ctx.newPage();
  await page.goto(`${UI}/leads/${userLeadId}`);
  await page.getByRole('button', { name: 'Convert lead' }).click();
  const panel = page.locator('[role=status]').filter({ hasText: 'Converted' });
  const ok = await panel.waitFor({ timeout: 30_000 }).then(() => true).catch(() => false);
  // Record what the conversion created so afterAll can remove it.
  for (const [kind, re] of [['accounts', /\/accounts\/([0-9a-f-]{36})/], ['contacts', /\/contacts\/([0-9a-f-]{36})/], ['opportunities', /\/(?:pipeline|deals|opportunities)\/([0-9a-f-]{36})/]] as const) {
    const hrefs = await page.locator('[role=status] a').evaluateAll((as) => as.map((a) => (a as HTMLAnchorElement).href));
    const id = hrefs.map((h) => h.match(re)?.[1]).find(Boolean);
    if (id) created[kind].push(id);
  }
  await page.screenshot({ path: path.join(RAW_DIR, 'AC-07_user_converts_own_lead.png'), fullPage: true });
  await ctx.close();
  const after = await leadStatus(user, userLeadId);
  const pass = ok && after.status === 'converted';
  record({
    id: 'AC-07', role: 'USER', action: 'Convert own lead ("Convert lead" on /leads/<id>)', channel: 'UI', requirement: 'FR-10',
    expected: "allowed: 'Converted' panel, status 'converted'", observed: `panel shown=${ok}; status after='${after.status}'`,
    evidence: 'AC-07_user_converts_own_lead.png'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-08 USER lists leads via API - only own/assigned leads', async () => {
  const ids = async (ctx: APIRequestContext) => {
    const j = await (await ctx.get('/api/leads/?limit=100')).json();
    return [...(j.open_leads?.open_leads ?? []), ...(j.close_leads?.close_leads ?? [])].map((l: { id: string }) => l.id);
  };
  const u = await ids(user);
  const a = await ids(admin);
  const pass = !u.includes(adminLeadId) && u.includes(adminAssignedId) && a.includes(adminLeadId) && a.includes(adminAssignedId);
  record({
    id: 'AC-08', role: 'USER vs ADMIN', action: 'List leads (GET /api/leads/)', channel: 'API', requirement: 'FR-03, BR-02a',
    expected: "USER list excludes ADMIN's private lead, includes the lead assigned to USER; ADMIN list includes both",
    observed: `USER: private=${u.includes(adminLeadId)}, assigned=${u.includes(adminAssignedId)} (${u.length} rows); ADMIN: private=${a.includes(adminLeadId)}, assigned=${a.includes(adminAssignedId)} (${a.length} rows)`,
    evidence: 'GET /api/leads/?limit=100 as USER and ADMIN'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-09 USER (assignee, not creator) deletes the ADMIN\'s lead - denied (403)', async () => {
  const r = await user.delete(`/api/leads/${adminAssignedId}/`);
  const body = await r.text();
  const still = await leadStatus(admin, adminAssignedId);
  const pass = r.status() === 403 && still.http === 200;
  record({
    id: 'AC-09', role: 'USER (assignee)', action: 'DELETE /api/leads/<id>/ of a lead ADMIN created and assigned to USER', channel: 'API', requirement: 'FR-13',
    expected: 'denied: 403, lead still exists', observed: `HTTP ${r.status()} ${body.slice(0, 90)}; lead still readable=${still.http === 200}`,
    evidence: 'API response + ADMIN read-back'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-10 ADMIN deletes a lead created by someone else - allowed', async () => {
  // A throw-away lead created by USER, deleted by ADMIN.
  const id = await createLeadApi(user, { first_name: 'Sec', last_name: `ToDelete ${tag}`, email: secEmail(), status: 'assigned' });
  const r = await admin.delete(`/api/leads/${id}/`);
  const after = await admin.get(`/api/leads/${id}/`);
  if (r.ok()) created.leads.splice(created.leads.indexOf(id), 1);
  const pass = r.status() === 200 && after.status() === 404;
  record({
    id: 'AC-10', role: 'ADMIN', action: "DELETE /api/leads/<id>/ of a USER's lead", channel: 'API', requirement: 'FR-13',
    expected: 'allowed: 200, lead gone (404 afterwards)', observed: `HTTP ${r.status()}; GET afterwards ${after.status()}`,
    evidence: 'API responses'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-11 anonymous client creates a lead via API - denied', async () => {
  const email = secEmail();
  const r = await anon.post('/api/leads/', { data: { first_name: 'Sec', last_name: 'Anon', email } });
  const body = await r.text();
  const list = await (await admin.get(`/api/leads/?limit=100`)).json();
  const rows = [...(list.open_leads?.open_leads ?? []), ...(list.close_leads?.close_leads ?? [])];
  const stored = rows.some((l: { email?: string }) => l.email === email);
  const pass = (r.status() === 401 || r.status() === 403) && !stored;
  record({
    id: 'AC-11', role: 'anonymous (no JWT)', action: 'POST /api/leads/', channel: 'API', requirement: 'FR-02',
    expected: 'denied: 401/403, nothing stored', observed: `HTTP ${r.status()} ${body.slice(0, 90)}; stored=${stored}`,
    evidence: 'API response + ADMIN list'
  }, pass);
  expect(pass).toBe(true);
});

test('AC-12 anonymous browser opens /leads - redirected to sign-in', async ({ browser }) => {
  const ctx = await uiAs(browser);
  const page = await ctx.newPage();
  await page.goto(`${UI}/leads`);
  await page.waitForLoadState('networkidle');
  const url = page.url();
  await page.screenshot({ path: path.join(RAW_DIR, 'AC-12_anonymous_leads.png') });
  await ctx.close();
  const pass = /\/login/.test(url);
  record({
    id: 'AC-12', role: 'anonymous (no cookies)', action: 'Open /leads', channel: 'UI', requirement: 'FR-02',
    expected: 'denied: redirect to /login', observed: `final URL ${url.replace(UI, '')}`, evidence: 'AC-12_anonymous_leads.png'
  }, pass);
  expect(pass).toBe(true);
});
