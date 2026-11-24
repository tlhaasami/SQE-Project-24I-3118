// UC-02 Change a lead's status / convert it (workflow W2). One test per
// use-case flow; ids match docs/team/usecases/use_cases.md. Each test sets up
// its own lead through the API, drives the UI, asserts what the UI shows and
// reads the postcondition back through the REST API and by reloading.
import { type Page } from '@playwright/test';
import { expect, test } from '../lib/fixtures';
import {
  accountsByName,
  api,
  cleanupCreated,
  createLeadApi,
  expectConverted,
  loginWithCookies,
  opportunitiesOfAccount,
  readLead,
  statusPill,
  track,
  uid,
  uniqueEmail,
  waitForLeadFormReady,
  waitForLeadPageReady
} from '../lib/env';

test.afterAll(cleanupCreated);

async function openLead(page: Page, id: string) {
  await page.goto(`/leads/${id}`);
  await waitForLeadPageReady(page);
}
async function openEdit(page: Page, id: string) {
  await page.getByRole('link', { name: 'Edit' }).click();
  await expect(page).toHaveURL(new RegExp(`/leads/${id}/edit$`));
  await waitForLeadFormReady(page);
}
const save = (page: Page) => page.getByRole('button', { name: 'Save changes' }).click();

test.describe('UC-02 Change a lead status / convert it', () => {
  test.beforeEach(async ({ context }) => {
    await loginWithCookies(context, 'user');
  });

  test('UC-02-MF main flow: owner changes status Assigned -> In process on the edit form', async ({ page }) => {
    const t = uid();
    const email = uniqueEmail('e2e.uc02mf');
    const id = await createLeadApi('user', { first_name: 'Sam', last_name: `Status ${t}`, email, company_name: `UC02 MF Co ${t}`, status: 'assigned' });
    await openLead(page, id);
    await expect(statusPill(page)).toHaveText('Assigned');
    await openEdit(page, id);
    await expect(page.locator('#f-status')).toHaveValue('assigned');
    await page.selectOption('#f-status', 'in process');
    await expect(page.getByText('Assigned → In process')).toBeVisible();
    await save(page);

    const ok = page.getByRole('status');
    await expect(ok).toContainText('Saved.');
    await expect(ok).toContainText(`Changes to “Sam Status ${t}” are on the record.`);
    await ok.getByRole('link', { name: 'Back to the lead' }).click();
    await expect(statusPill(page)).toHaveText('In process');

    const { lead } = await readLead('user', id);
    expect(lead).toMatchObject({ status: 'in process', email, company_name: `UC02 MF Co ${t}` });
    await page.reload();
    await expect(statusPill(page)).toHaveText('In process');
  });

  test('UC-02-AF1 alternative: convert from the lead page', async ({ page }) => {
    const t = uid();
    const email = uniqueEmail('e2e.uc02af1');
    const company = `UC02 AF1 Co ${t}`;
    const id = await createLeadApi('user', { first_name: 'Cora', last_name: `Convert ${t}`, email, company_name: company, status: 'in process', opportunity_amount: '1500.00' });
    await openLead(page, id);
    await page.getByRole('button', { name: 'Convert lead' }).click();

    const panel = page.getByRole('status').filter({ hasText: 'Converted' });
    await expect(panel).toContainText('The account, contact and deal are ready.');
    const accountHref = await panel.getByRole('link', { name: 'View account' }).getAttribute('href');
    await expect(panel.getByRole('link', { name: 'View contact' })).toBeVisible();
    await expect(panel.getByRole('link', { name: 'View deal' })).toBeVisible();

    const { account } = await expectConverted('user', id, email, company, { account: accountHref?.split('/').pop() });
    expect(account.name).toBe(company);
    // Reload with GET (not a re-POST): the page now says it is converted.
    await page.goto(`/leads/${id}`);
    await expect(page.getByText('Already converted', { exact: true })).toBeVisible();
    await expect(statusPill(page)).toHaveText('Converted');
    await expect(page.getByRole('button', { name: 'Convert lead' })).toHaveCount(0);
  });

  test('UC-02-AF2 alternative: convert through the edit form (status = Converted)', async ({ page }) => {
    const t = uid();
    const email = uniqueEmail('e2e.uc02af2');
    const company = `UC02 AF2 Co ${t}`;
    const id = await createLeadApi('user', { last_name: `EditConvert ${t}`, email, company_name: company, status: 'assigned' });
    await openLead(page, id);
    await openEdit(page, id);
    await page.selectOption('#f-status', 'converted');
    // The consequence is shown before saving.
    await expect(page.getByText('Converting creates three records')).toBeVisible();
    await expect(page.locator('label[for=f-email]')).toContainText(/required to convert/i);
    await save(page);

    const ok = page.getByRole('status');
    await expect(ok).toContainText('Converted.');
    await expect(ok.getByRole('link', { name: 'View account' })).toBeVisible();
    await expect(ok.getByRole('link', { name: 'View deal' })).toBeVisible();
    await expectConverted('user', id, email, company);
    await page.goto(`/leads/${id}/edit`);
    await expect(page.locator('#f-status')).toBeDisabled();
    await expect(page.locator('label[for=f-status]')).toContainText(/settled/i);
  });

  test('UC-02-AF3 alternative: close the lead, then reopen it (closed is reversible)', async ({ page }) => {
    const t = uid();
    const id = await createLeadApi('user', { last_name: `Reopen ${t}`, email: uniqueEmail('e2e.uc02af3'), status: 'assigned' });
    await openLead(page, id);
    await openEdit(page, id);
    await page.selectOption('#f-status', 'closed');
    await expect(page.getByText('Assigned → Closed · reversible, nothing is created')).toBeVisible();
    await save(page);
    await expect(page.getByRole('status')).toContainText('Saved.');
    expect((await readLead('user', id)).lead.status).toBe('closed');

    await page.goto(`/leads/${id}`);
    await expect(statusPill(page)).toHaveText('Closed');
    await waitForLeadPageReady(page);
    await openEdit(page, id);
    await page.selectOption('#f-status', 'recycled');
    await expect(page.getByText('Closed → Recycled')).toBeVisible();
    await save(page);
    await expect(page.getByRole('status')).toContainText('Saved.');
    expect((await readLead('user', id)).lead.status).toBe('recycled');
    await page.goto(`/leads/${id}`);
    await expect(statusPill(page)).toHaveText('Recycled');
  });

  test('UC-02-EF1 exception: converting a lead without an e-mail is refused, lead unchanged (BR-02b)', async ({ page }) => {
    const t = uid();
    const id = await createLeadApi('user', { last_name: `NoEmail ${t}`, company_name: `UC02 EF1 Co ${t}`, phone: '+44 20 7946 0000', status: 'assigned' });
    await openLead(page, id);
    // Lead page: the Convert button is disabled and the reason is visible text.
    await expect(page.getByRole('button', { name: 'Convert lead' })).toBeDisabled();
    await expect(page.getByText('Add an email address first. The contact record is created from it.')).toBeVisible();
    // Edit form: choosing Converted without an e-mail is refused before sending.
    await openEdit(page, id);
    await page.selectOption('#f-status', 'converted');
    await save(page);
    await expect(page.getByRole('alert')).toContainText('1 field still needs you');
    await expect(page.locator('#e-email')).toHaveText('Converting creates a Contact, and a contact without an email cannot be reached.');
    await expect(page.locator('#f-email')).toBeFocused();

    const { lead } = await readLead('user', id);
    expect(lead.status).toBe('assigned');
    expect(await accountsByName('admin', `UC02 EF1 Co ${t}`)).toHaveLength(0);
    await page.goto(`/leads/${id}`);
    await expect(statusPill(page)).toHaveText('Assigned');
  });

  test('UC-02-EF2 exception: an already converted lead cannot be converted again or moved (BR-03)', async ({ context, page }) => {
    const t = uid();
    const email = uniqueEmail('e2e.uc02ef2');
    const company = `UC02 EF2 Co ${t}`;
    const id = await createLeadApi('user', { last_name: `Twice ${t}`, email, company_name: company, status: 'assigned' });
    // A second tab opened before the conversion still offers "Convert lead"
    // (the same situation as a colleague converting the lead meanwhile).
    const stale = await context.newPage();
    await openLead(stale, id);
    await openLead(page, id);
    await page.getByRole('button', { name: 'Convert lead' }).click();
    await expect(page.getByRole('status').filter({ hasText: 'Converted' })).toBeVisible();
    // Repeat the conversion from the stale tab: the server refuses it.
    await stale.getByRole('button', { name: 'Convert lead' }).click();
    await expect(stale.locator('p.note-err')).toHaveText(
      'status: This lead is already converted. Converting it again would create a second opportunity against the same account.'
    );
    // The status control is locked on the edit form, with the reason.
    await page.goto(`/leads/${id}/edit`);
    await expect(page.locator('#f-status')).toBeDisabled();
    await expect(page.locator('#status-locked')).toContainText('This lead has already been converted');

    const { account } = await expectConverted('user', id, email, company);
    expect(await opportunitiesOfAccount(account.id), 'still exactly one deal after the repeat').toHaveLength(1);
  });

  test('UC-02-EF3 exception: a USER cannot open or change another USER\'s lead (BR-02a, 404)', async ({ page }) => {
    const t = uid();
    const id = await createLeadApi('user2', { last_name: `Foreign ${t}`, email: uniqueEmail('e2e.uc02ef3'), status: 'assigned' });
    const view = await page.goto(`/leads/${id}`);
    expect(view?.status()).toBe(404);
    await expect(page.getByText('That record is not here')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Convert lead' })).toHaveCount(0);
    const edit = await page.goto(`/leads/${id}/edit`);
    expect(edit?.status()).toBe(404);
    await expect(page.locator('#f-status')).toHaveCount(0);
    // Postcondition: unchanged for its owner; the API gives the actor the same 404.
    expect((await readLead('user2', id)).lead.status).toBe('assigned');
    expect((await api('user', 'PATCH', `/api/leads/${id}/`, { status: 'closed' })).status).toBe(404);
    expect((await readLead('user2', id)).lead.status).toBe('assigned');
  });

  test('UC-02-EF4 exception: conversion refused when a same-named account exists that the USER cannot open (BR-02b)', async ({ page }) => {
    const t = uid();
    const company = `UC02 EF4 Locked Co ${t}`;
    const acc = await api('admin', 'POST', '/api/accounts/', { name: company });
    expect(acc.status).toBe(200);
    track('accounts', acc.body.id);
    const email = uniqueEmail('e2e.uc02ef4');
    const id = await createLeadApi('user', { last_name: `Collide ${t}`, email, company_name: company, status: 'in process' });
    await openLead(page, id);
    await page.getByRole('button', { name: 'Convert lead' }).click();
    await expect(page.locator('p.note-err')).toHaveText(
      `status: An account named '${company}' already exists and you don't have access to it. Ask an admin to convert this lead or give you access.`
    );
    await expect(page.getByRole('status').filter({ hasText: 'Converted' })).toHaveCount(0);

    expect((await readLead('user', id)).lead.status).toBe('in process');
    expect(await accountsByName('admin', company), 'no second account created').toHaveLength(1);
    expect(await opportunitiesOfAccount(acc.body.id)).toHaveLength(0);
    await page.goto(`/leads/${id}`);
    await expect(statusPill(page)).toHaveText('In process');
    await expect(page.getByRole('button', { name: 'Convert lead' })).toBeEnabled();
  });
});
