// Real screenshots of the local SonarQube dashboards (Playwright + Chromium).
// usage (repo root, after tools/sonar/run_sonar.sh):
//   NODE_PATH=tests/team/e2e/node_modules SONAR_ADMIN_PASSWORD=... node tools/sonar/screenshots.mjs
// Output: docs/team/results/area1_raw/sonar/screenshots/*.png
import { createRequire } from "node:module";
import { mkdirSync } from "node:fs";
import path from "node:path";

const require = createRequire(path.resolve("tests/team/e2e/package.json"));
const { chromium } = require("@playwright/test");

const URL = process.env.SONAR_URL || "http://localhost:9000";
// placeholder default for a fresh local server (see tools/sonar/run_sonar.sh); set SONAR_ADMIN_PASSWORD otherwise
const PW = process.env.SONAR_ADMIN_PASSWORD || "Local-Only-Placeholder-Sonar-1!";
const OUT = "docs/team/results/area1_raw/sonar/screenshots";
mkdirSync(OUT, { recursive: true });

const pages = [
  ["01_scope_overview", "/summary/overall?id=sqe-crm-leads-scope"],
  ["02_scope_measures_complexity", "/component_measures?id=sqe-crm-leads-scope&metric=complexity&view=list"],
  ["03_scope_issues", "/project/issues?id=sqe-crm-leads-scope&resolved=false"],
  ["04_scope_hotspots", "/security_hotspots?id=sqe-crm-leads-scope"],
  ["05_backend_overview", "/summary/overall?id=sqe-crm-backend"],
  ["06_backend_measures_maintainability", "/component_measures?id=sqe-crm-backend&metric=Maintainability"],
  ["07_backend_issues_leads", "/project/issues?id=sqe-crm-backend&resolved=false&directories=backend%2Fleads"],
  ["08_quality_gate", "/quality_gates/show/Area1%20Leads%20Gate"],
  ["09_ccprobe_issues", "/project/issues?id=area1-cc-probe&resolved=false&files=backend%2Fleads%2Fserializer.py"],
];

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
const page = await ctx.newPage();
await page.goto(`${URL}/sessions/new`);
await page.fill("#login-input", "admin");
await page.fill("#password-input", PW);
await page.keyboard.press("Enter");
await page.waitForURL((u) => !u.pathname.startsWith("/sessions"), { timeout: 60000 });
for (const [name, rel] of pages) {
  await page.goto(URL + rel, { waitUntil: "networkidle" });
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true });
  console.log("saved", name, page.url());
}
await browser.close();
