#!/usr/bin/env python3
"""Per-function complexity reported by SonarQube itself (probe profile:
S1541 FunctionComplexity threshold 1, S3776 cognitive threshold 0), as a
markdown table. Input: api/issues/search JSON."""
import json
import re
import sys

issues = json.load(open(sys.argv[1], encoding="utf-8"))["issues"]
rows = {}
for i in issues:
    f = i["component"].split(":", 1)[1]
    line = i.get("line")
    m = re.search(r"complexity of (\d+)", i["message"]) if i["rule"].endswith("FunctionComplexity") else \
        re.search(r"Complexity from (\d+)", i["message"])
    if not m:
        continue
    key = (f, line)
    rows.setdefault(key, {})["cc" if i["rule"].endswith("FunctionComplexity") else "cog"] = int(m.group(1))
print("# SonarQube per-function complexity (probe profile, real scan)\n")
print("Source: `docs/team/results/area1_raw/sonar/cc_probe_issues.json` (rules python:FunctionComplexity "
      "with threshold 1 and python:S3776 with threshold 0, so every function with cyclomatic > 1 or "
      "cognitive > 0 is reported with its value). Functions with cyclomatic 1 and cognitive 0 are absent.\n")
print("| File | Line (def) | Cyclomatic (S1541) | Cognitive (S3776) |")
print("|---|---|---|---|")
for (f, line), v in sorted(rows.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0)):
    print(f"| {f} | {line} | {v.get('cc', '1 (not reported)')} | {v.get('cog', '0 (not reported)')} |")
