#!/usr/bin/env python3
"""Create / reset the "Area1 Leads Gate" quality gate (idempotent).

usage: setup_gate.py URL user:password [coverage_floor]

SonarQube 26.x adds its "Clean as You Code" new-code conditions to every new
gate (new_violations, new_coverage, new_duplicated_lines_density,
new_security_hotspots_reviewed). They are kept; new_coverage is tightened to
100 and the overall-code conditions below are added or updated. Justification
of every threshold: docs/team/results/area1_sonar_analysis.md section 5.
"""
import base64
import json
import sys
import urllib.parse
import urllib.request

URL, AUTH = sys.argv[1], sys.argv[2]
COVERAGE_FLOOR = sys.argv[3] if len(sys.argv) > 3 else "85"
GATE = "Area1 Leads Gate"
HDR = {"Authorization": "Basic " + base64.b64encode(AUTH.encode()).decode()}

WANTED = [  # metric, op, error
    ("bugs", "GT", "0"),
    ("vulnerabilities", "GT", "0"),
    ("reliability_rating", "GT", "1"),   # A
    ("security_rating", "GT", "1"),      # A
    ("sqale_rating", "GT", "1"),         # maintainability A
    ("security_hotspots_reviewed", "LT", "100"),
    ("duplicated_lines_density", "GT", "3"),
    ("coverage", "LT", COVERAGE_FLOOR),
    ("new_coverage", "LT", "100"),
    ("new_violations", "GT", "0"),
    ("new_duplicated_lines_density", "GT", "3"),
    ("new_security_hotspots_reviewed", "LT", "100"),
]


def call(method, path, **params):
    data = urllib.parse.urlencode(params).encode() if method == "POST" else None
    url = f"{URL}{path}" + ("" if method == "POST" else "?" + urllib.parse.urlencode(params))
    req = urllib.request.Request(url, data=data, headers=HDR, method=method)
    with urllib.request.urlopen(req) as r:
        body = r.read()
        return json.loads(body) if body else {}


gates = call("GET", "/api/qualitygates/list")["qualitygates"]
if not any(g["name"] == GATE for g in gates):
    call("POST", "/api/qualitygates/create", name=GATE)
show = call("GET", "/api/qualitygates/show", name=GATE)
existing = {c["metric"]: c for c in show["conditions"]}
for metric, op, error in WANTED:
    if metric in existing:
        c = existing[metric]
        if (c["op"], c["error"]) != (op, error):
            call("POST", "/api/qualitygates/update_condition", id=c["id"], metric=metric, op=op, error=error)
    else:
        call("POST", "/api/qualitygates/create_condition", gateName=GATE, metric=metric, op=op, error=error)
final = call("GET", "/api/qualitygates/show", name=GATE)
for c in final["conditions"]:
    print(f"  condition {c['metric']:32s} {c['op']} {c['error']}")
