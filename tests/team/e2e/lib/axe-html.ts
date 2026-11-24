// Minimal self-contained HTML rendering of an axe-core result (no extra
// dependency): one table row per violation with impact, rule, help, WCAG tags
// and every affected node's target selector and failure summary.
const esc = (s: unknown) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);

export function axeHtml(title: string, results: any): string {
  const rows = (results.violations ?? [])
    .map(
      (v: any) => `<tr><td>${esc(v.impact)}</td><td><a href="${esc(v.helpUrl)}">${esc(v.id)}</a></td><td>${esc(v.help)}</td>
<td>${esc(v.tags.filter((t: string) => /^wcag|best-practice/.test(t)).join(', '))}</td><td>${v.nodes.length}</td>
<td><ul>${v.nodes
        .map((n: any) => `<li><code>${esc(n.target.join(' '))}</code><br><small>${esc(n.failureSummary)}</small></li>`)
        .join('')}</ul></td></tr>`
    )
    .join('\n');
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${esc(title)}</title>
<style>body{font:14px system-ui,sans-serif;margin:24px;color:#111}table{border-collapse:collapse;width:100%}
td,th{border:1px solid #bbb;padding:6px;vertical-align:top;text-align:left}th{background:#eee}code{font-size:12px}</style></head>
<body><h1>${esc(title)}</h1>
<p>URL: <code>${esc(results.url)}</code><br>Time: ${esc(results.timestamp)}<br>Engine: axe-core ${esc(results.testEngine?.version)}
<br>Run tags: ${esc((results.toolOptions?.runOnly?.values ?? []).join(', '))}</p>
<p>Violations: <b>${results.violations.length}</b> rules / <b>${results.violations.reduce((n: number, v: any) => n + v.nodes.length, 0)}</b> nodes;
passes: ${results.passes.length}; incomplete (needs review): ${results.incomplete.length}; inapplicable: ${results.inapplicable.length}</p>
<table><thead><tr><th>Impact</th><th>Rule</th><th>Help</th><th>Tags</th><th>Nodes</th><th>Targets</th></tr></thead>
<tbody>${rows || '<tr><td colspan="6">No violations</td></tr>'}</tbody></table></body></html>`;
}
