// `test` with an automatic fixture that records browser console errors and
// uncaught page errors of every test as annotations (visible in the HTML and
// JSON reports). It does not fail tests; it makes client-side breakage visible.
import { test as base } from '@playwright/test';

export const test = base.extend<{ consoleWatch: void }>({
  consoleWatch: [
    async ({ page }, use, testInfo) => {
      const seen: string[] = [];
      page.on('pageerror', (e) => seen.push(`pageerror: ${e.message}`.slice(0, 400)));
      page.on('console', (m) => {
        if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) seen.push(`console.error: ${m.text()}`.slice(0, 400));
      });
      await use();
      for (const s of seen) testInfo.annotations.push({ type: 'browser-error', description: s });
    },
    { auto: true }
  ]
});
export { expect } from '@playwright/test';
