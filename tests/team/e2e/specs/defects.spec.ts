// Reproductions of defects found while automating the use cases. Each test
// states the EXPECTED behaviour; a test for an open defect is marked
// `test.fail()` with the defect id, so the suite stays green while the defect
// is open and turns red (unexpected pass) the day it is fixed.
import { expect, test } from '../lib/fixtures';
import { cleanupCreated, createLeadApi, loginWithCookies, readLead, uid, UI, uniqueEmail } from '../lib/env';

test.afterAll(cleanupCreated);

test('DEF-A3A-004 edit form keeps the chosen status after a refused save (no-JS / pre-hydration path)', async ({ browser }) => {
  test.fail(true, 'DEF-A3A-004 open: the edit form re-renders from the stored lead, the chosen status is lost');
  // Without client JS (also what happens when a user clicks before the page
  // has hydrated) the form posts natively and the page is re-rendered from
  // the server's answer.
  const context = await browser.newContext({ javaScriptEnabled: false });
  await loginWithCookies(context, 'user');
  const page = await context.newPage();
  const t = uid();
  const id = await createLeadApi('user', { last_name: `NoJs ${t}`, company_name: `NoJs Co ${t}`, status: 'assigned' });
  await page.goto(`${UI}/leads/${id}/edit`);
  await page.selectOption('#f-status', 'converted');
  await page.getByRole('button', { name: 'Save changes' }).click();
  await page.waitForURL(/\?\/save$/);
  // The refusal itself is correct and explains the rule ...
  await expect(page.getByRole('alert')).toContainText(
    'email: This lead needs an email address before it can be converted. The contact record is created from it.'
  );
  expect((await readLead('user', id)).lead.status).toBe('assigned');
  // ... but the user's choice must survive it, as the typed values do on the
  // New-lead form (UC-01-EF1). Observed: the select is back on "assigned", so
  // adding an e-mail and saving again stores the e-mail, says "Saved." and
  // does NOT convert.
  await expect(page.locator('#f-status')).toHaveValue('converted', { timeout: 5_000 });
  await context.close();
});

test('DEF-A3A-004 consequence: correcting the e-mail after the refusal saves without converting (no-JS)', async ({ browser }) => {
  test.fail(true, 'DEF-A3A-004 open');
  const context = await browser.newContext({ javaScriptEnabled: false });
  await loginWithCookies(context, 'user');
  const page = await context.newPage();
  const t = uid();
  const id = await createLeadApi('user', { last_name: `NoJs2 ${t}`, company_name: `NoJs2 Co ${t}`, status: 'assigned' });
  await page.goto(`${UI}/leads/${id}/edit`);
  await page.selectOption('#f-status', 'converted');
  await page.getByRole('button', { name: 'Save changes' }).click();
  await page.waitForURL(/\?\/save$/);
  await page.fill('#f-email', uniqueEmail('e2e.def004'));
  await page.getByRole('button', { name: 'Save changes' }).click();
  await page.waitForURL(/\?\/save$/);
  // Expected: the user asked for a conversion; it should happen (or the form
  // should at least still show the request). Observed: "Saved." and the lead
  // stays "assigned".
  await expect(page.getByRole('status')).toContainText('Converted.', { timeout: 5_000 });
  await context.close();
});
