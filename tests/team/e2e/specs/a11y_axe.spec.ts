// Full axe-core scan (@axe-core/playwright) of each use case's key screen,
// signed in as the USER (cookie injection), after the page has hydrated.
//   A11Y_LABEL=before|after  (default before)  -> file name label
//   A11Y_OUT=<dir>          (default docs/team/results)
// Raw JSON + a small HTML table per screen:
//   area3a_axe_<label>_<screen>.json / .html
// The scan is a measurement: the test fails only if the scan cannot run.
// Counts are attached to the Playwright report as annotations.
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '../lib/fixtures';
import fs from 'node:fs';
import path from 'node:path';
import { axeHtml } from '../lib/axe-html';
import {
  cleanupCreated,
  createLeadApi,
  loginWithCookies,
  REPO_ROOT,
  uid,
  uniqueEmail,
  waitForLeadFormReady,
  waitForLeadPageReady
} from '../lib/env';

const LABEL = process.env.A11Y_LABEL ?? 'before';
const OUT = process.env.A11Y_OUT ?? path.join(REPO_ROOT, 'docs/team/results');
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'];

test.afterAll(cleanupCreated);

type Screen = { key: string; name: string; path: (id: string) => string; ready: (p: import('@playwright/test').Page) => Promise<void> };
const SCREENS: Screen[] = [
  { key: 'create', name: 'UC-01 key screen: New lead form', path: () => '/leads/new', ready: waitForLeadFormReady },
  { key: 'detail', name: 'UC-02 key screen: Lead detail (status + Convert)', path: (id) => `/leads/${id}`, ready: waitForLeadPageReady },
  { key: 'edit', name: 'UC-02 secondary screen: Edit lead (status select)', path: (id) => `/leads/${id}/edit`, ready: waitForLeadFormReady }
];

test.describe('A11Y axe-core full scan', () => {
  let leadId = '';
  test.beforeAll(async () => {
    const t = uid();
    leadId = await createLeadApi('user', {
      first_name: 'Ada', last_name: `Audit ${t}`, email: uniqueEmail('e2e.a11y'), company_name: `A11y Audit Co ${t}`,
      phone: '+44 20 7946 0002', status: 'in process', opportunity_amount: '2500.00', source: 'referral'
    });
  });

  for (const s of SCREENS) {
    test(`A11Y-AXE-${s.key} ${s.name} (${LABEL})`, async ({ context, page }) => {
      await loginWithCookies(context, 'user');
      await page.goto(s.path(leadId));
      await s.ready(page);
      const results = await new AxeBuilder({ page }).withTags(TAGS).analyze();
      fs.mkdirSync(OUT, { recursive: true });
      const base = path.join(OUT, `area3a_axe_${LABEL}_${s.key}`);
      fs.writeFileSync(`${base}.json`, JSON.stringify(results, null, 2));
      fs.writeFileSync(`${base}.html`, axeHtml(`axe-core ${LABEL}: ${s.name}`, results));
      const nodes = results.violations.reduce((n, v) => n + v.nodes.length, 0);
      test.info().annotations.push({
        type: 'axe',
        description: `${results.violations.length} rules / ${nodes} nodes: ${results.violations.map((v) => `${v.id}(${v.impact},${v.nodes.length})`).join(', ') || 'none'}`
      });
      await test.info().attach(`axe-${s.key}.json`, { path: `${base}.json`, contentType: 'application/json' });
      expect(results.testEngine.name).toBe('axe-core');
    });
  }
});
