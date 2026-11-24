// Section 3 automated usability tests (one per workflow).
//   USAB-W1: create a lead with the KEYBOARD ONLY (Tab / Shift+Tab / Enter),
//            first with a duplicate e-mail that BR-04 rejects, then corrected.
//   USAB-W2: convert a lead on the edit form, first without the e-mail BR-02b
//            requires, then corrected.
// Each test records simple task metrics (time on task, keystrokes, errors
// before success) as annotations, so they appear in the HTML/JSON report.
import { expect, test } from '../lib/fixtures';
import {
  cleanupCreated,
  createLeadApi,
  expectConverted,
  leadIdFromUrl,
  leadsByEmail,
  loginWithCookies,
  readLead,
  statusPill,
  tokens,
  track,
  uid,
  uniqueEmail,
  waitForLeadFormReady,
  waitForLeadPageReady
} from '../lib/env';

test.afterAll(cleanupCreated);

/** Describes the focused element: its id, or "button:<text>" / "a:<text>". */
const focused = (page: import('@playwright/test').Page) =>
  page.evaluate(() => {
    const a = document.activeElement as HTMLElement | null;
    if (!a) return 'none';
    if (a.id) return a.id;
    return `${a.tagName.toLowerCase()}:${(a.textContent ?? '').trim()}`;
  });

// The order a sighted keyboard user meets the form controls (DOM order of the
// visible form). Required by the business rules: a name (first OR last), and
// the e-mail (unique, BR-04). The submit button closes the sequence.
const EXPECTED_ORDER = [
  'f-first', 'f-last', 'f-company', 'f-email', 'f-owner', 'f-jobtitle', 'f-phone', 'f-website',
  'f-status', 'f-source', 'f-source-detail', 'f-source-ref', 'f-industry', 'f-amount', 'f-notes',
  'button:Create lead'
];

test('USAB-W1 keyboard-only lead creation: duplicate e-mail refused with an explanation, corrected, created', async ({ context, page }) => {
  await loginWithCookies(context, 'user');
  const t = uid();
  const taken = uniqueEmail('e2e.usabw1.taken');
  await createLeadApi('admin', { last_name: `Taken ${t}`, email: taken });
  const fresh = uniqueEmail('e2e.usabw1');
  let keys = 0;
  const press = async (k: string) => { keys++; await page.keyboard.press(k); };
  const type = async (s: string) => { keys += s.length; await page.keyboard.type(s); };

  await page.goto('/leads/new');
  await waitForLeadFormReady(page);
  const started = Date.now();

  // 1. Forward focus order: Tab from the first field to the submit button.
  await page.locator('#f-first').focus();
  const forward = [await focused(page)];
  for (let i = 1; i < EXPECTED_ORDER.length; i++) {
    await press('Tab');
    forward.push(await focused(page));
  }
  expect(forward, 'Tab order through the form').toEqual(EXPECTED_ORDER);
  // Required fields come before every optional one, and the button is last.
  expect(forward.indexOf('f-last')).toBeLessThan(forward.indexOf('f-email'));
  expect(forward.indexOf('f-email')).toBeLessThan(forward.indexOf('button:Create lead'));
  // 2. Reverse order: Shift+Tab walks back the same way.
  const backward: string[] = [];
  for (let i = 0; i < 3; i++) {
    await press('Shift+Tab');
    backward.push(await focused(page));
  }
  expect(backward).toEqual(['f-notes', 'f-amount', 'f-industry']);

  // 3. Fill the required fields from the keyboard and submit with Enter.
  await page.locator('#f-first').focus();
  await type('Kay');
  await press('Tab');
  await type(`Board ${t}`);
  await press('Tab');
  await type(`USAB W1 Co ${t}`);
  await press('Tab');
  expect(await focused(page)).toBe('f-email');
  await type(taken); // value the business rule (BR-04) rejects
  await press('Enter'); // implicit submission from a text field

  // 4. The refusal explains which field and what is wrong.
  const alert = page.getByRole('alert');
  await expect(alert).toContainText('The server refused this lead');
  await expect(alert).toContainText('email: Another lead in this organisation already uses that email address.');
  await expect(page.locator('#f-email')).toHaveValue(taken); // nothing to retype except the e-mail
  expect(await leadsByEmail('admin', taken)).toHaveLength(1);

  // 5. Correct it from the keyboard: back to the e-mail field, replace, Tab to
  //    the button and press Enter on it.
  await page.locator('#f-first').focus();
  for (let i = 0; i < 3; i++) await press('Tab');
  expect(await focused(page)).toBe('f-email');
  await press('Control+A');
  await type(fresh);
  for (let i = 0; i < EXPECTED_ORDER.length - 4; i++) await press('Tab');
  expect(await focused(page)).toBe('button:Create lead');
  await press('Enter');

  // 6. Expected confirmation: the new lead's page.
  await page.waitForURL(/\/leads\/[0-9a-f-]{36}$/);
  const id = leadIdFromUrl(page.url());
  track('leads', id);
  await expect(page.getByRole('heading', { name: `Kay Board ${t}` })).toBeVisible();
  await expect(statusPill(page)).toHaveText('Assigned');
  const { lead } = await readLead('user', id);
  expect(lead).toMatchObject({ email: fresh, last_name: `Board ${t}`, status: 'assigned' });
  expect(lead.created_by.email).toBe(tokens().users.user.email);

  const seconds = ((Date.now() - started) / 1000).toFixed(1);
  test.info().annotations.push(
    { type: 'metric', description: `time on task (focus order checks + 2 submits): ${seconds}s` },
    { type: 'metric', description: `keystrokes: ${keys}` },
    { type: 'metric', description: 'rejected submits before success: 1 (duplicate e-mail, BR-04)' },
    { type: 'metric', description: `focus order observed: ${forward.join(' > ')}` }
  );
});

test('USAB-W2 convert on the edit form: missing e-mail refused with an explanation, corrected, converted', async ({ context, page }) => {
  await loginWithCookies(context, 'user');
  const t = uid();
  const company = `USAB W2 Co ${t}`;
  const id = await createLeadApi('user', { first_name: 'Lee', last_name: `Convert ${t}`, company_name: company, phone: '+44 20 7946 0001', status: 'in process' });
  const email = uniqueEmail('e2e.usabw2');

  await page.goto(`/leads/${id}`);
  await waitForLeadPageReady(page);
  const started = Date.now();
  await page.getByRole('link', { name: 'Edit' }).click();
  await waitForLeadFormReady(page);
  await page.selectOption('#f-status', 'converted');
  await expect(page.getByText('Converting creates three records')).toBeVisible();
  await page.getByRole('button', { name: 'Save changes' }).click();

  // Refused (BR-02b: conversion needs an e-mail); the message says what to do,
  // is attached to the field and focus is moved there.
  await expect(page.getByRole('alert')).toContainText('1 field still needs you');
  const err = page.locator('#e-email');
  await expect(err).toHaveText('Converting creates a Contact, and a contact without an email cannot be reached.');
  await expect(page.locator('#f-email')).toHaveAttribute('aria-invalid', 'true');
  await expect(page.locator('#f-email')).toHaveAttribute('aria-describedby', 'e-email');
  await expect(page.locator('#f-email')).toBeFocused();
  expect((await readLead('user', id)).lead.status).toBe('in process');

  // Correct and save again.
  await page.locator('#f-email').fill(email);
  await page.getByRole('button', { name: 'Save changes' }).click();
  const ok = page.getByRole('status');
  await expect(ok).toContainText('Converted.');
  await expect(ok.getByRole('link', { name: 'View account' })).toBeVisible();
  await expectConverted('user', id, email, company);

  const seconds = ((Date.now() - started) / 1000).toFixed(1);
  test.info().annotations.push(
    { type: 'metric', description: `time on task (edit -> refused -> corrected -> converted): ${seconds}s` },
    { type: 'metric', description: 'rejected submits before success: 1 (no e-mail, BR-02b)' }
  );
});
