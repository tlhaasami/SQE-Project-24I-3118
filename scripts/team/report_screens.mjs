// Screenshots of EXISTING evidence reports for the final PDF (no new test run):
// each PNG is a render of a committed HTML report under docs/team/results/.
// Uses the Playwright + Chromium already installed for tests/team/e2e.
//
//   node scripts/team/report_screens.mjs            # writes docs/team/report/img/*.png
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(path.join(ROOT, 'tests/team/e2e/package.json'));
const { chromium } = require('@playwright/test');
const RES = path.join(ROOT, 'docs/team/results');
const OUT = path.join(ROOT, 'docs/team/report/img');
fs.mkdirSync(OUT, { recursive: true });

// [output name, source html (repo-relative to docs/team/results), viewport height, wait ms, optional selector to wait for]
const SHOTS = [
  ['lighthouse_before_detail.png', 'area3a_lighthouse_before_detail.report.html', 760, 2500, '.lh-gauge__percentage'],
  ['lighthouse_after_detail.png', 'area3a_lighthouse_after_detail.report.html', 760, 2500, '.lh-gauge__percentage'],
  ['axe_before_detail.png', 'area3a_axe_before_detail.html', 900, 500],
  ['axe_after_detail.png', 'area3a_axe_after_detail.html', 520, 500],
  ['zap_report.png', 'area3b_raw/security/zap_report.html', 1100, 800],
  ['playwright_report_e2e.png', 'area3a_playwright_after_fix_5190/html/index.html', 1250, 3000],
  ['playwright_report_security.png', 'area3b_raw/security/playwright-report/index.html', 1000, 3000],
  ['coverage_htmlcov.png', 'area1_htmlcov/index.html', 700, 500]
];

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.25 });
for (const [name, src, height, wait, sel] of SHOTS) {
  const file = path.join(RES, src);
  if (!fs.existsSync(file)) { console.log(`skip (missing): ${src}`); continue; }
  await page.setViewportSize({ width: 1280, height });
  await page.goto(pathToFileURL(file).href, { waitUntil: 'load' });
  if (sel) await page.waitForSelector(sel, { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(wait);
  await page.screenshot({ path: path.join(OUT, name), fullPage: false });
  console.log(`wrote docs/team/report/img/${name}  <- docs/team/results/${src}`);
}
await browser.close();
