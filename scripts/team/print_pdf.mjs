// HTML -> PDF with the Chromium of the Playwright install in tests/team/e2e.
// Called by scripts/team/build_report.py:  node scripts/team/print_pdf.mjs <config.json>
// config: {"html": <path>, "pdf": <path>, "footer": <html template>}
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(path.join(ROOT, 'tests/team/e2e/package.json'));
const { chromium } = require('@playwright/test');
const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(pathToFileURL(cfg.html).href, { waitUntil: 'load', timeout: 120000 });
await page.evaluate(async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map((i) => (i.complete ? null : new Promise((r) => { i.onload = i.onerror = r; }))));
});
await page.pdf({
  path: cfg.pdf,
  format: 'A4',
  printBackground: true,
  displayHeaderFooter: true,
  headerTemplate: '<div></div>',
  footerTemplate: cfg.footer,
  margin: { top: '15mm', bottom: '17mm', left: '13mm', right: '13mm' },
  tagged: true
});
await browser.close();
console.log(`printed ${cfg.pdf}`);
