import { defineConfig, devices } from '@playwright/test';

// Area 3a: use-case (UC-01 / UC-02) browser tests, Section-3 usability tests
// and the axe-core scans, against the local Docker stack (UI :5181, API :8000).
// Reports: HTML + JSON + JUnit + list; trace/screenshot/video kept on failure.
const RESULTS = process.env.E2E_RESULTS_DIR ?? 'playwright-report';

export default defineConfig({
  testDir: './specs',
  globalSetup: './global-setup.ts',
  // The shared org is used by other workstreams at the same time; one worker
  // keeps our own runs deterministic and the load on the dev server low.
  workers: 1,
  fullyParallel: false,
  retries: 0,
  timeout: 90_000,
  expect: { timeout: 15_000 },
  outputDir: 'test-results',
  reporter: [
    ['list'],
    ['html', { outputFolder: `${RESULTS}/html`, open: 'never' }],
    ['json', { outputFile: `${RESULTS}/results.json` }],
    ['junit', { outputFile: `${RESULTS}/junit.xml` }]
  ],
  use: {
    baseURL: process.env.E2E_UI_URL ?? 'http://localhost:5181',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    actionTimeout: 20_000,
    navigationTimeout: 45_000
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }]
});
