// UC-01 Create a lead (workflow W1). One test per use-case flow; ids match
// docs/team/usecases/use_cases.md. Each test asserts what the UI shows AND the
// postcondition read back through the REST API (and by reloading the page).
import { type Page } from '@playwright/test';
import { expect, test } from '../lib/fixtures';
import {
  cleanupCreated,
  createLeadApi,
  leadIdFromUrl,
  leadsByEmail,
  leadsByName,
  loginWithCookies,
  magicLinkLogin,
  readLead,
  statusPill,
  tokens,
  track,
  uid,
  uniqueEmail,
  waitForLeadFormReady
} from '../lib/env';

test.afterAll(cleanupCreated);

async function openNewLeadForm(page: Page) {
  await page.goto('/leads');
  await page.getByRole('link', { name: /new lead/i }).first().click();
  await expect(page).toHaveURL(/\/leads\/new$/);
  await expect(page.getByRole('heading', { name: 'New lead' })).toBeVisible();
  await waitForLeadFormReady(page);
}

test.describe('UC-01 Create a lead', () => {
  test('UC-01-MF main flow: USER signs in with a magic link and creates a lead', async ({ page }) => {
    const t = uid();
    const email = uniqueEmail('e2e.uc01mf');
    // Real passwordless sign-in (no cookie injection in this test).
    await magicLinkLogin(page, 'user2');

    await openNewLeadForm(page);
    // Defaults shown by the system (step 2).
    await expect(page.locator('#f-status')).toHaveValue('assigned');
    await expect(page.locator('#f-owner')).toHaveValue(tokens().users.user2.profile_id);

    await page.fill('#f-first', 'Mona');
    await page.fill('#f-last', `Main ${t}`);
    await page.fill('#f-company', `UC01 MF Co ${t}`);
    await page.fill('#f-email', email);
    await page.getByRole('button', { name: 'Create lead' }).click();

    // Result shown: redirect to the new lead's page with its data.
    await page.waitForURL(/\/leads\/[0-9a-f-]{36}$/);
    const id = leadIdFromUrl(page.url());
    track('leads', id);
    await expect(page.getByRole('heading', { name: `Mona Main ${t}` })).toBeVisible();
    await expect(statusPill(page)).toHaveText('Assigned');
    await expect(page.getByRole('link', { name: email })).toBeVisible();

    // Postconditions (API read-back): stored once, created_by = actor, owner = actor.
    const { lead } = await readLead('user2', id);
    expect(lead).toMatchObject({ email, status: 'assigned', company_name: `UC01 MF Co ${t}`, first_name: 'Mona' });
    expect(lead.created_by.email).toBe(tokens().users.user2.email);
    expect(lead.assigned_to.map((a: any) => a.id)).toEqual([tokens().users.user2.profile_id]);
    expect(await leadsByEmail('admin', email)).toHaveLength(1);
    // FR-03 visibility: ADMIN sees it, another USER does not (404).
    expect((await readLead('admin', id)).status).toBe(200);
    expect((await readLead('user', id)).status).toBe(404);
    // Reload: the record is persistent, not a client-side echo.
    await page.reload();
    await expect(statusPill(page)).toHaveText('Assigned');
  });

  test('UC-01-AF1 alternative: minimal lead with only a last name', async ({ context, page }) => {
    await loginWithCookies(context, 'user');
    const t = uid();
    await openNewLeadForm(page);
    await page.fill('#f-last', `Minimal ${t}`);
    await page.getByRole('button', { name: 'Create lead' }).click();
    await page.waitForURL(/\/leads\/[0-9a-f-]{36}$/);
    const id = leadIdFromUrl(page.url());
    track('leads', id);

    // Shown: the lead page warns that the lead cannot be reached yet and the
    // Convert button is disabled with the reason (no e-mail).
    await expect(page.getByText('Cannot reach', { exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Convert lead' })).toBeDisabled();
    await expect(page.getByText('Add an email address first. The contact record is created from it.')).toBeVisible();

    const { lead } = await readLead('user', id);
    expect(lead).toMatchObject({ last_name: `Minimal ${t}`, email: null, status: 'assigned' });
    expect(lead.company_name ?? '').toBe('');
    expect(await leadsByName('user', `Minimal ${t}`)).toHaveLength(1);
    await page.reload();
    await expect(page.getByText('Cannot reach', { exact: true })).toBeVisible();
  });

  test('UC-01-AF2 alternative: fully qualified lead (status, source, value at upper limit, owner = colleague)', async ({ context, page }) => {
    await loginWithCookies(context, 'user');
    const t = uid();
    const email = uniqueEmail('e2e.uc01af2');
    await openNewLeadForm(page);
    await page.fill('#f-first', 'Quinn');
    await page.fill('#f-last', `Qualified ${t}`);
    await page.fill('#f-company', `UC01 AF2 Co ${t}`);
    await page.fill('#f-email', email);
    await page.selectOption('#f-owner', tokens().users.user2.profile_id);
    await page.selectOption('#f-status', 'in process');
    await page.selectOption('#f-source', 'referral');
    await page.fill('#f-amount', '9999999999.99'); // BR-01: exactly at the upper limit
    await page.getByRole('button', { name: 'Create lead' }).click();
    await page.waitForURL(/\/leads\/[0-9a-f-]{36}$/);
    const id = leadIdFromUrl(page.url());
    track('leads', id);

    await expect(statusPill(page)).toHaveText('In process');
    await expect(page.locator('dl.v2-kv dt:text-is("Source") + dd')).toHaveText('Referral');
    await expect(page.locator('dl.v2-kv dt:text-is("Est. value") + dd')).toContainText('9,999,999,999.99');

    const { lead } = await readLead('user', id);
    expect(lead).toMatchObject({ status: 'in process', source: 'referral', opportunity_amount: '9999999999.99' });
    expect(lead.created_by.email).toBe(tokens().users.user.email);
    expect(lead.assigned_to.map((a: any) => a.id)).toEqual([tokens().users.user2.profile_id]);
    // FR-03: the assignee (another USER) can open it.
    expect((await readLead('user2', id)).status).toBe(200);
  });

  test('UC-01-AF3 alternative: user cancels, nothing is stored', async ({ context, page }) => {
    await loginWithCookies(context, 'user');
    const t = uid();
    await openNewLeadForm(page);
    await page.fill('#f-last', `Cancelled ${t}`);
    await page.fill('#f-email', uniqueEmail('e2e.uc01af3'));
    await page.getByRole('link', { name: 'Cancel' }).click();
    await expect(page).toHaveURL(/\/leads$/);
    await expect(page.getByText(`Cancelled ${t}`)).toHaveCount(0);
    expect(await leadsByName('admin', `Cancelled ${t}`)).toHaveLength(0);
  });

  test('UC-01-EF1 exception: duplicate e-mail (different case) is refused, nothing stored (BR-04)', async ({ context, page }) => {
    await loginWithCookies(context, 'user');
    const t = uid();
    const existing = uniqueEmail('e2e.uc01ef1');
    await createLeadApi('admin', { last_name: `Existing ${t}`, email: existing }); // other member's lead
    await openNewLeadForm(page);
    await page.fill('#f-last', `Duplicate ${t}`);
    await page.fill('#f-email', existing.toUpperCase());
    await page.getByRole('button', { name: 'Create lead' }).click();

    const alert = page.getByRole('alert');
    await expect(alert).toContainText('The server refused this lead');
    await expect(alert).toContainText('email: Another lead in this organisation already uses that email address.');
    await expect(page).toHaveURL(/\/leads\/new/);
    // The typed values are kept so the user only fixes the e-mail.
    await expect(page.locator('#f-last')).toHaveValue(`Duplicate ${t}`);
    await expect(page.locator('#f-email')).toHaveValue(existing.toUpperCase());

    expect(await leadsByEmail('admin', existing)).toHaveLength(1);
    expect(await leadsByName('admin', `Duplicate ${t}`)).toHaveLength(0);
  });

  test('UC-01-EF2 exception: no name, client check refuses and focuses the field', async ({ context, page }) => {
    await loginWithCookies(context, 'user');
    const t = uid();
    const email = uniqueEmail('e2e.uc01ef2');
    let posted = 0;
    page.on('request', (r) => { if (r.method() === 'POST' && r.url().includes('/leads/new')) posted++; });
    await openNewLeadForm(page);
    await page.fill('#f-company', `UC01 EF2 Co ${t}`);
    await page.fill('#f-email', email);
    await page.getByRole('button', { name: 'Create lead' }).click();

    await expect(page.getByRole('alert')).toContainText('1 field still needs you');
    await expect(page.getByRole('alert')).toContainText('Nothing has been saved.');
    await expect(page.locator('#e-last')).toHaveText('A lead needs a name to be findable. First or last will do.');
    await expect(page.locator('#f-last')).toHaveAttribute('aria-invalid', 'true');
    await expect(page.locator('#f-last')).toBeFocused();
    expect(posted, 'no request reached the server').toBe(0);
    expect(await leadsByEmail('admin', email)).toHaveLength(0);
  });

  test('UC-01-EF3 exception: estimated value just below the lower limit (-0.01) is refused (BR-01)', async ({ context, page }) => {
    await loginWithCookies(context, 'user');
    const t = uid();
    await openNewLeadForm(page);
    await page.fill('#f-last', `Negative ${t}`);
    await page.fill('#f-amount', '-0.01');
    await page.getByRole('button', { name: 'Create lead' }).click();
    await expect(page.getByRole('alert')).toContainText('1 field still needs you');
    await expect(page.locator('#e-amount')).toHaveText('Estimated value cannot be negative.');
    await expect(page.locator('#f-amount')).toBeFocused();
    expect(await leadsByName('admin', `Negative ${t}`)).toHaveLength(0);
  });

  test('UC-01-EF4 exception: estimated value just above the upper limit (10000000000.00) is refused by the server (BR-01)', async ({ context, page }) => {
    await loginWithCookies(context, 'user');
    const t = uid();
    await openNewLeadForm(page);
    await page.fill('#f-last', `TooBig ${t}`);
    await page.fill('#f-amount', '10000000000.00');
    await page.getByRole('button', { name: 'Create lead' }).click();
    const alert = page.getByRole('alert');
    await expect(alert).toContainText('The server refused this lead');
    await expect(alert).toContainText('opportunity_amount: Ensure that there are no more than 10 digits before the decimal point.');
    await expect(page).toHaveURL(/\/leads\/new/);
    expect(await leadsByName('admin', `TooBig ${t}`)).toHaveLength(0);
  });
});
