// Lighthouse (accessibility, best-practices, SEO) on each use case's key
// screen while signed in, using the Chromium bundled with Playwright.
//
//   node tools/lighthouse_run.mjs [before|after]     (run from tests/team/e2e)
//   env: CHROME_PATH (default: Playwright's Chromium), LH_OUT (default docs/team/results),
//        LH_PORT (default 9333)
//
// Sign-in: the three cookies the SvelteKit server hook reads (jwt_access,
// jwt_refresh, org) are put into the browser's cookie jar over CDP
// (puppeteer-core, a Lighthouse dependency) and Lighthouse runs with
// `disableStorageReset: true`, so it audits the page as the signed-in USER,
// exactly like DevTools Lighthouse in a logged-in tab.
// (First attempt used `extraHeaders: {Cookie}`; the 2nd audited page then
// ended on /login, so the header approach was dropped. See area3a_summary.md.)
// Tokens come from .auth/tokens.json (minted by global-setup.ts / run_e2e.sh).
// A fixture lead is created through the API for the detail/edit screens and
// deleted afterwards. Preset: Lighthouse desktop config (desktop web app).
import { chromium } from '@playwright/test';
import * as chromeLauncher from 'chrome-launcher';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import lighthouse from 'lighthouse';
import desktopConfig from 'lighthouse/core/config/desktop-config.js';
import puppeteer from 'puppeteer-core';

const E2E = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = path.resolve(E2E, '../../..');
const LABEL = process.argv[2] ?? 'before';
const OUT = process.env.LH_OUT ?? path.join(ROOT, 'docs/team/results');
const UI = process.env.E2E_UI_URL ?? 'http://localhost:5181';
const API = process.env.E2E_API_URL ?? 'http://localhost:8000';
const tok = JSON.parse(fs.readFileSync(path.join(E2E, '.auth/tokens.json'), 'utf8'));
const user = tok.users.user;
const auth = { Authorization: `Bearer ${user.access}`, 'Content-Type': 'application/json' };

const chromePath = process.env.CHROME_PATH || chromium.executablePath();
// Fixed debugging port: chrome-launcher's dynamic-port detection timed out on
// this Windows machine ('waiting for dynamic debugging port in chrome-err.log').
const chrome = await chromeLauncher.launch({
  chromePath,
  port: Number(process.env.LH_PORT ?? 9333),
  chromeFlags: ['--headless=new', '--no-first-run', '--disable-gpu']
});
const summary = { label: LABEL, chromePath, run_at: new Date().toISOString(), screens: [] };
let leadId = null;
let browser = null;
try {
  browser = await puppeteer.connect({ browserURL: `http://127.0.0.1:${chrome.port}` });
  const host = new URL(UI).hostname;
  const cookies = [
    ['jwt_access', user.access],
    ['jwt_refresh', user.refresh],
    ['org', tok.org.id]
  ].map(([name, value]) => ({ name, value, domain: host, path: '/', httpOnly: true, sameSite: 'Lax' }));
  await browser.setCookie(...cookies);

  const t = crypto.randomUUID().slice(0, 8);
  const created = await fetch(`${API}/api/leads/`, {
    method: 'POST',
    headers: auth,
    body: JSON.stringify({
      first_name: 'Ada', last_name: `Lighthouse ${t}`, email: `e2e.lh.${crypto.randomUUID()}@example.com`,
      company_name: `LH Audit Co ${t}`, phone: '+44 20 7946 0003', status: 'in process', opportunity_amount: '2500.00', source: 'referral'
    })
  }).then((r) => r.json());
  if (!created.id) throw new Error(`fixture lead not created: ${JSON.stringify(created)}`);
  leadId = created.id;

  const screens = [
    { key: 'create', url: `${UI}/leads/new` },
    { key: 'detail', url: `${UI}/leads/${leadId}` },
    { key: 'edit', url: `${UI}/leads/${leadId}/edit` }
  ];
  fs.mkdirSync(OUT, { recursive: true });
  for (const s of screens) {
    const r = await lighthouse(
      s.url,
      {
        port: chrome.port,
        output: ['html', 'json'],
        logLevel: 'error',
        onlyCategories: ['accessibility', 'best-practices', 'seo'],
        disableStorageReset: true
      },
      desktopConfig
    );
    const base = path.join(OUT, `area3a_lighthouse_${LABEL}_${s.key}`);
    fs.writeFileSync(`${base}.report.html`, r.report[0]);
    fs.writeFileSync(`${base}.report.json`, r.report[1]);
    const lhr = r.lhr;
    const failed = Object.values(lhr.audits)
      .filter((a) => a.score !== null && a.score < 1 && ['binary', 'numeric'].includes(a.scoreDisplayMode))
      .map((a) => a.id);
    const row = {
      key: s.key,
      requested: s.url,
      final: lhr.finalDisplayedUrl,
      lighthouse: lhr.lighthouseVersion,
      userAgent: lhr.environment?.hostUserAgent,
      scores: Object.fromEntries(Object.entries(lhr.categories).map(([k, c]) => [k, Math.round(c.score * 100)])),
      failed_audits: failed,
      runtimeError: lhr.runtimeError ?? null
    };
    summary.screens.push(row);
    console.log(JSON.stringify(row));
    if (!row.final.includes(new URL(s.url).pathname)) throw new Error(`Not signed in? ${s.url} ended at ${row.final}`);
  }
} finally {
  if (browser) await browser.disconnect();
  await chrome.kill();
  if (leadId) await fetch(`${API}/api/leads/${leadId}/`, { method: 'DELETE', headers: auth });
  fs.writeFileSync(path.join(OUT, `area3a_lighthouse_${LABEL}_summary.json`), JSON.stringify(summary, null, 2));
}
