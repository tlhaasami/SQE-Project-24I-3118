// Merge axe-core and Lighthouse results (before / after) into one de-duplicated
// issue list and a before/after comparison.
//
//   node tools/a11y_merge.mjs          (run from tests/team/e2e, after both tools ran)
//
// De-duplication rule: Lighthouse's accessibility audits run axe-core, so an
// issue is the same when the rule id matches AND the element matches (the
// axe node's HTML starts with Lighthouse's node snippet, or the selectors are
// equal). Such an issue is counted ONCE (source "both"). Lighthouse audits
// that are not axe rules (SEO, best-practices) are "Lighthouse only"; axe
// rules that Lighthouse does not run (e.g. best-practice `region`) are
// "axe only". Writes docs/team/results/area3a_a11y_compare.{json,md}.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const R = path.join(ROOT, 'docs/team/results');
const SCREENS = ['create', 'detail', 'edit'];
// Optional (review fix G3): A11Y_RUNS="label=dir,label=dir" (dir relative to
// the repo root) compares other runs, e.g. before (:5181) vs after_restart_5181
// (:5181) like for like; A11Y_COMPARE_OUT sets the output base name.
// Default = the original before/after comparison in docs/team/results.
const RUNS = (process.env.A11Y_RUNS ?? 'before=docs/team/results,after=docs/team/results')
  .split(',').map((x) => x.split('=')).map(([label, dir]) => ({ label, dir: path.join(ROOT, dir) }));
const LABELS = RUNS.map((r) => r.label);
const DIR_OF = Object.fromEntries(RUNS.map((r) => [r.label, r.dir]));
const OUT_BASE = process.env.A11Y_COMPARE_OUT ?? 'area3a_a11y_compare';
const readIn = (L, f) => JSON.parse(fs.readFileSync(path.join(DIR_OF[L], f), 'utf8'));
const norm = (s) => String(s ?? '').replace(/\s+/g, ' ').trim();

const out = { generated_at: new Date().toISOString(), screens: {} };
for (const s of SCREENS) {
  out.screens[s] = {};
  for (const L of LABELS) {
    const axe = readIn(L, `area3a_axe_${L}_${s}.json`);
    const lh = readIn(L, `area3a_lighthouse_${L}_${s}.report.json`);
    const issues = [];
    for (const v of axe.violations) {
      for (const n of v.nodes) {
        issues.push({ rule: v.id, impact: v.impact, target: n.target.join(' '), html: norm(n.html).slice(0, 160), summary: norm(n.failureSummary).slice(0, 240), axe: true, lighthouse: false });
      }
    }
    const lhFailed = Object.values(lh.audits).filter((a) => a.score !== null && a.score < 1 && ['binary', 'numeric'].includes(a.scoreDisplayMode));
    for (const a of lhFailed) {
      const items = (a.details?.items ?? []).map((it) => it.node ?? it.source).filter(Boolean);
      if (items.length === 0) items.push({ selector: '(page)', snippet: '' });
      for (const node of items) {
        const snip = norm(node.snippet);
        // Element match: same HTML start, same selector, or the classes of the
        // axe target's last compound selector all appear on Lighthouse's last
        // compound (".v2-avatar" vs "span.v2-avatar"; the two tools ran on
        // fixture leads with different names, so title attributes differ).
        const lastLh = String(node.selector ?? '').split(/\s*>\s*|\s+/).pop() ?? '';
        const sameEl = (i) => {
          if (snip && i.html.startsWith(snip.replace(/>$/, ''))) return true;
          if (i.target === node.selector) return true;
          const lastAxe = i.target.split(/\s*>\s*|\s+/).pop() ?? '';
          const cls = lastAxe.match(/\.[\w-]+/g) ?? [];
          return cls.length > 0 && cls.every((c) => lastLh.includes(c));
        };
        const hit = issues.find((i) => i.rule === a.id && !i.lighthouse && sameEl(i));
        if (hit) {
          hit.lighthouse = true;
          hit.lh_selector = node.selector;
        } else {
          issues.push({ rule: a.id, impact: null, target: node.selector, html: snip.slice(0, 160), summary: norm(a.title), axe: false, lighthouse: true });
        }
      }
    }
    const nodes = (pred) => issues.filter(pred).length;
    out.screens[s][L] = {
      url_axe: axe.url,
      url_lighthouse: lh.finalDisplayedUrl,
      lighthouse_scores: Object.fromEntries(Object.entries(lh.categories).map(([k, c]) => [k, Math.round(c.score * 100)])),
      axe_rules: axe.violations.length,
      axe_nodes: axe.violations.reduce((n, v) => n + v.nodes.length, 0),
      axe_by_impact: axe.violations.reduce((m, v) => ({ ...m, [v.impact]: (m[v.impact] ?? 0) + v.nodes.length }), {}),
      lighthouse_failed_audits: lhFailed.map((a) => a.id),
      merged_unique_issues: issues.length,
      found_by_both: nodes((i) => i.axe && i.lighthouse),
      axe_only: nodes((i) => i.axe && !i.lighthouse),
      lighthouse_only: nodes((i) => !i.axe && i.lighthouse),
      issues
    };
  }
}
out.runs = RUNS.map((r) => ({ label: r.label, dir: path.relative(ROOT, r.dir).replace(/\\/g, '/') }));
fs.writeFileSync(path.join(R, `${OUT_BASE}.json`), JSON.stringify(out, null, 2));

const md = [];
md.push('# Area 3a accessibility: before / after comparison (generated by `tests/team/e2e/tools/a11y_merge.mjs`)', '');
md.push(`Generated: ${out.generated_at}. Raw inputs: \`area3a_axe_<run>_<screen>.json\` and \`area3a_lighthouse_<run>_<screen>.report.json\` from ${out.runs.map((r) => `${r.label} = \`${r.dir}/\``).join(', ')}.`, '');
md.push('| Screen | Run | LH accessibility | LH best practices | LH SEO | axe rules / nodes | axe by impact | merged unique issues | both / axe only / LH only |');
md.push('|---|---|---|---|---|---|---|---|---|');
for (const s of SCREENS) {
  for (const L of LABELS) {
    const x = out.screens[s][L];
    md.push(`| ${s} | ${L} | ${x.lighthouse_scores.accessibility} | ${x.lighthouse_scores['best-practices']} | ${x.lighthouse_scores.seo} | ${x.axe_rules} / ${x.axe_nodes} | ${JSON.stringify(x.axe_by_impact).replace(/[{}"]/g, '') || '-'} | ${x.merged_unique_issues} | ${x.found_by_both} / ${x.axe_only} / ${x.lighthouse_only} |`);
  }
}
md.push('', '## Merged issue list (each issue once)', '');
md.push('| Screen | Run | Rule / audit | Impact (axe) | Element | Found by |', '|---|---|---|---|---|---|');
for (const s of SCREENS) {
  for (const L of LABELS) {
    for (const i of out.screens[s][L].issues) {
      md.push(`| ${s} | ${L} | ${i.rule} | ${i.impact ?? '-'} | \`${i.target.replace(/\|/g, '\\|')}\` | ${i.axe && i.lighthouse ? 'both' : i.axe ? 'axe' : 'Lighthouse'} |`);
    }
  }
}
fs.writeFileSync(path.join(R, `${OUT_BASE}.md`), md.join('\n') + '\n');
console.log(md.slice(0, 12).join('\n'));
