#!/usr/bin/env python3
"""Explicit threshold check of the in-scope SonarQube metrics (review fix F5 iv).

Why this exists: in CI the SonarQube server is EPHEMERAL (started inside the
job), so every CI analysis is a *first* analysis of the project and SonarQube
evaluates only the overall-code conditions of the quality gate; the
"Clean as You Code" new-code conditions (new_violations, new_coverage, ...)
have no new-code period to compare against and are silently not applied.
Relying on the gate status alone would therefore hide that weakness. This
script is the compensating control: it reads the measures of the scope
project from the Sonar Web API and fails (exit 1) unless EVERY threshold
holds, independent of how the gate was configured or evaluated.

usage: check_scope_metrics.py URL user:password PROJECT_KEY COVERAGE_FLOOR [OUT_JSON]

Thresholds (justification: docs/team/results/area1_sonar_analysis.md s.5):
  bugs = 0, vulnerabilities = 0, security_hotspots = 0,
  reliability / security / maintainability rating = A (1.0),
  duplicated_lines_density <= 3.0, coverage >= COVERAGE_FLOOR
"""
import base64
import json
import sys
import urllib.parse
import urllib.request

URL, AUTH, KEY, FLOOR = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
OUT = sys.argv[5] if len(sys.argv) > 5 else None
HDR = {"Authorization": "Basic " + base64.b64encode(AUTH.encode()).decode()}
METRICS = ["bugs", "vulnerabilities", "security_hotspots", "reliability_rating",
           "security_rating", "sqale_rating", "duplicated_lines_density", "coverage",
           "line_coverage", "branch_coverage", "ncloc"]

q = urllib.parse.urlencode({"component": KEY, "metricKeys": ",".join(METRICS)})
with urllib.request.urlopen(urllib.request.Request(f"{URL}/api/measures/component?{q}", headers=HDR)) as r:
    measures = {m["metric"]: m.get("value") for m in json.load(r)["component"]["measures"]}

RULES = [  # metric, predicate text, check(value)
    ("bugs", "== 0", lambda v: v == 0),
    ("vulnerabilities", "== 0", lambda v: v == 0),
    ("security_hotspots", "== 0", lambda v: v == 0),
    ("reliability_rating", "== 1.0 (A)", lambda v: v == 1.0),
    ("security_rating", "== 1.0 (A)", lambda v: v == 1.0),
    ("sqale_rating", "== 1.0 (A)", lambda v: v == 1.0),
    ("duplicated_lines_density", "<= 3.0", lambda v: v <= 3.0),
    ("coverage", f">= {FLOOR}", lambda v: v >= FLOOR),
]
failed = []
report = {"project": KEY, "coverage_floor": FLOOR, "measures": measures, "checks": []}
for metric, text, ok in RULES:
    raw = measures.get(metric)
    good = raw is not None and ok(float(raw))
    report["checks"].append({"metric": metric, "value": raw, "threshold": text, "ok": good})
    print(f"  {metric:26s} {str(raw):>8s}  required {text:12s} {'OK' if good else 'FAIL'}")
    if not good:
        failed.append(metric)
report["result"] = "FAIL" if failed else "PASS"
if OUT:
    json.dump(report, open(OUT, "w", encoding="utf-8"), indent=2)
print(f"SCOPE METRICS CHECK: {report['result']}" + (f" ({', '.join(failed)})" if failed else ""))
sys.exit(1 if failed else 0)
