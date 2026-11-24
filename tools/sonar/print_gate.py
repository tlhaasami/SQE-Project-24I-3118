#!/usr/bin/env python3
"""Print a quality-gate status JSON (api/qualitygates/project_status) as a table."""
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))["projectStatus"]
print(f"gate status: {d['status']}")
for c in d.get("conditions", []):
    print(f"  {c['status']:5s} {c['metricKey']:28s} {c['comparator']} {c.get('errorThreshold')}  actual={c.get('actualValue')}")
