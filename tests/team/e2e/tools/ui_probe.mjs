// Foundation UI probe (not a graded test): proves the W1/W2 screens and the
// selectors documented in docs/team/01_endpoints.md work in real Chromium.
//   bash scripts/team/reset_db.sh
//   node tests/team/e2e/tools/ui_probe.mjs
// Screenshots + a JSON log go to docs/team/evidence/ui/.
import { chromium } from '@playwright/test';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const UI = 'http://localhost:5181';
const OUT = path.join(ROOT, 'docs/team/evidence/ui');
fs.mkdirSync(OUT, { recursive: true });
const seed = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests/team/.auth/team_seed.json'), 'utf8'));
const log = [];
const step = (name, data = {}) => { log.push({ step: name, ...data }); console.log(name, JSON.stringify(data)); };
const tag = Date.now().toString(36);

async function cookieContext(browser, who) {
  const ctx = await browser.newContext();
  const u = seed.users[who];
  await ctx.addCookies([
    { name: 'jwt_access', value: u.access, domain: 'localhost', path: '/' },
    { name: 'jwt_refresh', value: u.refresh, domain: 'localhost', path: '/' },
    { name: 'org', value: seed.org.id, domain: 'localhost', path: '/' }
  ]);
  return ctx;
}

const browser = await chromium.launch();
try {
  // 1. Real magic-link sign-in as the regular USER.
  {
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    await page.goto(`${UI}/login`);
    await page.fill('#email', seed.users.user.email);
    await page.getByRole('button', { name: /continue with email/i }).click();
    await page.waitForTimeout(2500);
    await page.screenshot({ path: path.join(OUT, '01_login_link_sent.png') });
    const token = execSync(`bash scripts/team/magic_link_token.sh ${seed.users.user.email}`, { cwd: ROOT }).toString().trim();
    step('magic-link token read from DB', { found: token.length === 64 });
    await page.goto(`${UI}/login/verify?token=${token}`);
    await page.getByRole('button', { name: /continue to bottlecrm/i }).click();
    await page.waitForURL(/\/org/, { timeout: 20000 });
    await page.screenshot({ path: path.join(OUT, '02_org_picker.png') });
    await page.getByRole('button', { name: /SQE Team Org/i }).click();
    await page.waitForLoadState('networkidle');
    step('magic-link login landed', { url: page.url() });
    await page.screenshot({ path: path.join(OUT, '03_dashboard_after_login.png') });
    await ctx.close();
  }

  // 2. W1 as USER via cookie injection: duplicate e-mail rejected, then success.
  const ctx = await cookieContext(browser, 'user');
  const page = await ctx.newPage();
  await page.goto(`${UI}/leads/new`);
  step('new lead page', { url: page.url(), title: await page.title() });
  await page.fill('#f-first', 'Ui');
  await page.fill('#f-last', `Probe ${tag}`);
  await page.fill('#f-company', `UI Probe Co ${tag}`);
  await page.fill('#f-email', 'seed.admin.lead@example.com'); // already used in the org
  await page.getByRole('button', { name: 'Create lead' }).click();
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(1000);
  const errText = (await page.locator('.v2-error, [role=alert], .note-err').allInnerTexts()).join(' | ');
  step('W1 duplicate e-mail refused', { url: page.url(), shown: errText });
  await page.screenshot({ path: path.join(OUT, '04_w1_duplicate_email_error.png'), fullPage: true });
  await page.fill('#f-email', `ui.probe.${tag}@example.com`);
  await page.getByRole('button', { name: 'Create lead' }).click();
  await page.waitForURL(/\/leads\/[0-9a-f-]{36}$/, { timeout: 20000 });
  const leadUrl = page.url();
  step('W1 created', { url: leadUrl });
  await page.screenshot({ path: path.join(OUT, '05_w1_created_lead_page.png'), fullPage: true });

  // 3. W2 status change through the edit form.
  await page.goto(`${leadUrl}/edit`);
  await page.selectOption('#f-status', 'closed');
  await page.locator('button[type=submit]').last().click();
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(1000);
  const shownStatus = await (await ctx.request.get(`http://localhost:8000/api/leads/${leadUrl.split('/').pop()}/`, { headers: { Authorization: `Bearer ${seed.users.user.access}` } })).json();
  step('W2 status saved', { url: page.url(), api_status: shownStatus.lead_obj?.status, alerts: (await page.locator('[role=alert]').allInnerTexts()).join(' | ') });
  await page.screenshot({ path: path.join(OUT, '06_w2_status_closed.png'), fullPage: true });

  // 4. W2 convert from the lead page.
  await page.goto(leadUrl);
  await page.getByRole('button', { name: 'Convert lead' }).click();
  await page.locator('[role=status]').filter({ hasText: 'Converted' }).waitFor({ timeout: 20000 });
  step('W2 converted', { panel: await page.locator('[role=status]').filter({ hasText: 'Converted' }).innerText() });
  await page.screenshot({ path: path.join(OUT, '07_w2_converted.png'), fullPage: true });
  // Re-submitting the convert POST (browser reload of ?/convert) must be refused.
  await page.reload();
  step('W2 repeated convert POST', { shown: (await page.locator('.note-err').allInnerTexts()).join(' | ') });
  await page.goto(leadUrl);
  step('W2 lead page after convert', { alreadyConverted: await page.getByText('Already converted', { exact: true }).isVisible() });
  await page.goto(`${leadUrl}/edit`);
  step('W2 status select locked', { disabled: await page.locator('#f-status').isDisabled() });
  await page.screenshot({ path: path.join(OUT, '08_w2_edit_locked.png'), fullPage: true });

  // 5. Convert button disabled for the seeded lead without e-mail.
  await page.goto(`${UI}/leads/${seed.leads.lead_user_noemail}`);
  step('convert disabled without e-mail', {
    disabled: await page.getByRole('button', { name: 'Convert lead' }).isDisabled()
  });
  await page.screenshot({ path: path.join(OUT, '09_convert_disabled_no_email.png'), fullPage: true });

  // 6. USER opening the ADMIN's lead.
  const resp = await page.goto(`${UI}/leads/${seed.leads.lead_admin}`);
  step('USER opens ADMIN lead', { status: resp?.status(), url: page.url() });
  await page.screenshot({ path: path.join(OUT, '10_user_opens_admin_lead.png'), fullPage: true });
  await ctx.close();
} catch (e) {
  step('ERROR', { message: String(e) });
  process.exitCode = 1;
} finally {
  fs.writeFileSync(path.join(OUT, 'ui_probe_log.json'), JSON.stringify({ run_at: new Date().toISOString(), log }, null, 2));
  await browser.close();
}
