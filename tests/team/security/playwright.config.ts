// Area 3b security suite. Run through scripts/team/run_security.sh (which also
// starts OWASP ZAP in passive mode and sets ZAP_PROXY), or directly:
//   cd tests/team/security && npx playwright test
import { defineConfig } from '@playwright/test';

const OUT = '../../../docs/team/results/area3b_raw/security';

export default defineConfig({
  testDir: '.',
  testMatch: '*.spec.ts',
  workers: 1,
  fullyParallel: false,
  retries: 0,
  timeout: 90_000,
  globalSetup: './global-setup.ts',
  outputDir: `${OUT}/test-output`,
  reporter: [
    ['list'],
    ['json', { outputFile: `${OUT}/playwright_results.json` }],
    ['html', { outputFolder: `${OUT}/playwright-report`, open: 'never' }]
  ],
  use: {
    // ZAP re-signs nothing here (plain http on localhost), so no TLS options are needed.
    proxy: process.env.ZAP_PROXY ? { server: process.env.ZAP_PROXY } : undefined,
    trace: 'retain-on-failure'
  }
});
