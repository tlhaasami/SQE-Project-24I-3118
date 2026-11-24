"""Summarise the OWASP ZAP passive-scan export into a Markdown table.

    python tests/team/security/zap_summary.py <raw dir>

Reads <raw dir>/zap_alerts.json (ZAP API /JSON/core/view/alerts/) and
<raw dir>/zap_meta.json, writes <raw dir>/zap_alerts_summary.md
(one row per alert type: risk, confidence, CWE, count, example URLs and
evidence). No interpretation here; triage is in area3b_security.md.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

raw = Path(sys.argv[1])
alerts = json.loads((raw / "zap_alerts.json").read_text(encoding="utf-8"))["alerts"]
meta = json.loads((raw / "zap_meta.json").read_text(encoding="utf-8"))
groups = defaultdict(list)
for a in alerts:
    groups[(a["pluginId"], a["alert"])].append(a)
order = {"High": 0, "Medium": 1, "Low": 2, "Informational": 3}
rows = sorted(groups.items(), key=lambda kv: (order.get(kv[1][0]["risk"], 9), kv[0][1]))


def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


lines = [
    "# OWASP ZAP passive scan - alert summary",
    "",
    *[f"* {k}: `{v}`" for k, v in meta.items()],
    f"* alert instances: {len(alerts)}, alert types: {len(groups)}",
    "",
    "| Risk | Confidence | Plugin | Alert | CWE | Instances | Example URL(s) | Param / evidence (first instance) |",
    "|---|---|---|---|---|---|---|---|",
]
for (pid, name), items in rows:
    first = items[0]
    urls = sorted({i["url"] for i in items})
    ev = " / ".join(x for x in (first.get("param", ""), first.get("evidence", "")[:120]) if x)
    lines.append(
        f"| {first['risk']} | {first['confidence']} | {pid} | {esc(name)} | {first.get('cweid', '')} | {len(items)} | "
        f"{esc('<br>'.join(urls[:3]))}{' (+%d more)' % (len(urls) - 3) if len(urls) > 3 else ''} | {esc(ev)} |"
    )
(raw / "zap_alerts_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
