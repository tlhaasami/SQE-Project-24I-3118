#!/usr/bin/env python3
"""Export SonarQube metrics, issues and hotspots via the web API.

usage: export_metrics.py URL user:password OUT.json RAW_DIR
Writes OUT.json (summary per project + per in-scope file) and the raw API
responses to RAW_DIR (measures_*.json, issues_*.json, hotspots_*.json).
"""
import base64
import json
import os
import sys
import urllib.parse
import urllib.request

URL, AUTH, OUT, RAW = sys.argv[1:5]
HDR = {"Authorization": "Basic " + base64.b64encode(AUTH.encode()).decode()}

METRICS = [
    "ncloc", "lines", "functions", "classes", "files", "statements",
    "complexity", "cognitive_complexity",
    "duplicated_lines_density", "duplicated_lines", "duplicated_blocks",
    "code_smells", "bugs", "vulnerabilities", "security_hotspots",
    "security_hotspots_reviewed", "security_review_rating",
    "coverage", "line_coverage", "branch_coverage", "lines_to_cover",
    "uncovered_lines", "conditions_to_cover", "uncovered_conditions",
    "sqale_index", "sqale_debt_ratio", "sqale_rating",
    "reliability_rating", "security_rating",
    "reliability_remediation_effort", "security_remediation_effort",
    "tests", "alert_status",
]
FILE_METRICS = ["ncloc", "functions", "complexity", "cognitive_complexity", "coverage",
                "line_coverage", "branch_coverage", "code_smells", "bugs", "vulnerabilities",
                "security_hotspots", "duplicated_lines_density", "sqale_index"]
RATING = {"1.0": "A", "2.0": "B", "3.0": "C", "4.0": "D", "5.0": "E"}


def get(path, **params):
    q = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{URL}{path}?{q}", headers=HDR)
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def _scrub(obj):
    """Drop personal data (SCM author e-mails) from the raw API dumps."""
    if isinstance(obj, dict):
        return {k: _scrub(v) for k, v in obj.items() if k not in ("author", "assignee", "email")}
    if isinstance(obj, list):
        return [_scrub(v) for v in obj]
    return obj


def dump(name, data):
    data = _scrub(data)
    with open(os.path.join(RAW, name), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


summary = {"server": urllib.request.urlopen(f"{URL}/api/server/version").read().decode(), "projects": {}}
for key in ("sqe-crm-backend", "sqe-crm-leads-scope"):
    m = get("/api/measures/component", component=key, metricKeys=",".join(METRICS))
    dump(f"measures_{key}.json", m)
    values = {x["metric"]: x.get("value") for x in m["component"]["measures"]}
    for r in ("sqale_rating", "reliability_rating", "security_rating", "security_review_rating"):
        if values.get(r) in RATING:
            values[r + "_letter"] = RATING[values[r]]
    tree = get("/api/measures/component_tree", component=key, qualifiers="FIL",
               metricKeys=",".join(FILE_METRICS), ps=500, s="metric", metricSort="complexity", asc="false")
    dump(f"measures_tree_{key}.json", tree)
    files = {}
    for c in tree["components"]:
        files[c["path"]] = {x["metric"]: x.get("value") for x in c["measures"]}
    leads_files = {p: v for p, v in files.items() if p.startswith("backend/leads/") or p == "backend/common/permissions.py"}
    issues = get("/api/issues/search", componentKeys=key, ps=500, resolved="false")
    dump(f"issues_{key}.json", issues)
    hotspots = get("/api/hotspots/search", project=key, ps=500)
    dump(f"hotspots_{key}.json", hotspots)
    by_type, by_sev = {}, {}
    for i in issues["issues"]:
        by_type[i["type"]] = by_type.get(i["type"], 0) + 1
        sev = i.get("severity", "?")
        by_sev[sev] = by_sev.get(sev, 0) + 1
    in_leads = [
        {"rule": i["rule"], "type": i["type"], "severity": i.get("severity"),
         "file": i["component"].split(":", 1)[1], "line": i.get("line"), "message": i["message"],
         "effort": i.get("effort")}
        for i in issues["issues"]
        if i["component"].split(":", 1)[1].startswith(("backend/leads/", "backend/common/permissions.py"))
    ]
    hs = [
        {"rule": h.get("ruleKey"), "category": h.get("securityCategory"), "probability": h.get("vulnerabilityProbability"),
         "file": h["component"].split(":", 1)[1], "line": h.get("line"), "message": h["message"], "status": h.get("status")}
        for h in hotspots["hotspots"]
    ]
    gate = get("/api/qualitygates/project_status", projectKey=key)
    summary["projects"][key] = {
        "measures": values,
        "issues_total": issues["total"],
        "issues_by_type": by_type,
        "issues_by_severity": by_sev,
        "issues_in_leads_and_permissions": in_leads,
        "hotspots_total": hotspots["paging"]["total"],
        "hotspots": hs if key == "sqe-crm-leads-scope" else [h for h in hs if h["file"].startswith("backend/leads/")],
        "top_complexity_files": dict(list(files.items())[:15]),
        "leads_files": leads_files,
        "quality_gate": gate["projectStatus"],
    }
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=2)
print(f"wrote {OUT}")
for k, p in summary["projects"].items():
    m = p["measures"]
    print(k, {x: m.get(x) for x in ("ncloc", "complexity", "cognitive_complexity", "coverage", "bugs",
                                    "vulnerabilities", "code_smells", "security_hotspots",
                                    "duplicated_lines_density", "sqale_index", "alert_status")})
