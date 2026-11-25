#!/usr/bin/env python
"""Check that the key numbers printed in the final PDF equal the committed result files.

    .venv-report/Scripts/python scripts/team/check_report_consistency.py [--pdf PATH]

Every expected value is computed here from the raw / generated files (junit XML,
coverage XML, mutation gate file, k6 JSON, access checks, SonarQube metrics,
docs/team/mgmt/generated_metrics.json), never typed. The script extracts the PDF
text with PyMuPDF and fails (exit 1) when an expected string is missing or a
known stale string (numbers from before the review fixes, used without a label)
is present. Output: docs/team/report/consistency_check.txt (committed).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEAM = ROOT / "docs" / "team"
RES = TEAM / "results"
OUT = TEAM / "report" / "consistency_check.txt"


def junit(path: Path) -> dict:
    r = ET.parse(path).getroot()
    s = r if r.tag == "testsuite" else r.find("testsuite")
    a = {k: int(s.get(k, 0)) for k in ("tests", "failures", "errors", "skipped")}
    a["passed"] = a["tests"] - a["failures"] - a["errors"] - a["skipped"]
    return a


def expected() -> list[tuple[str, str]]:
    """(label, regex) pairs that must occur in the PDF text (whitespace-normalised)."""
    E: list[tuple[str, str]] = []
    num = lambda n: r"\b" + r"[  ]?".join(re.escape(d) for d in _group(n)) + r"\b"  # 1181 or "1 181"
    gm = json.loads((TEAM / "mgmt" / "generated_metrics.json").read_text(encoding="utf-8"))
    u = junit(RES / "area1_junit.xml")
    E.append(("unit tests", rf"{u['tests']} tests: {u['passed']} passed, {u['skipped']} strict xfail"))
    cov = ET.parse(RES / "area1_coverage_scope.xml").getroot()
    E.append(("statement coverage", rf"statement {cov.get('lines-covered')}/{cov.get('lines-valid')}"))
    E.append(("branch coverage", rf"branch {cov.get('branches-covered')}/{cov.get('branches-valid')}"))
    E.append(("coverage 100 %", r"= 100 % on the scope"))
    g = (RES / "area1_raw" / "mutation" / "gate_review_after.txt").read_text(encoding="utf-8-sig")
    m = re.search(r"mutmut score = (\d+)/(\d+) = ([\d.]+)%", g)
    t = re.search(r"targeted mutants[^:]*: killed (\d+), survived (\d+)", g)
    o = re.search(r"rule operators: (\d+)/(\d+) detected.*?score ([\d.]+)%", g)
    E.append(("mutmut score", rf"mutmut {m.group(1)}/{m.group(2)} = {re.escape(m.group(3))} %"))
    E.append(("targeted mutants", rf"targeted mutants {t.group(1)}/{int(t.group(1)) + int(t.group(2))}"))
    E.append(("rule operators", rf"rule operators {o.group(1)}/{o.group(2)} = {re.escape(o.group(3))} %"))
    a = junit(RES / "area2_api_junit.xml")
    E.append(("API tests", rf"{num(a['tests'])} tests: {num(a['passed'])} passed, {a['skipped']} strict xfail"))
    E.append(("API failed", rf"{a['failures']} failed; generator"))
    summ = json.loads((ROOT / "tools" / "datagen" / "out" / "summary.json").read_text(encoding="utf-8"))
    cases = sum(o_["cases"] for o_ in summ["operations"].values())
    E.append(("generated cases", rf"generator {num(cases)} cases"))
    perf = json.loads((RES / "area3b_raw" / "perf_rerun" / "perf_results.json").read_text(encoding="utf-8"))
    E.append(("perf p95 run set 2", "k6 run set 2 \\(quiet machine\\) p95 " + ", ".join(re.escape(str(r["p95_ms"])) for r in perf) + " ms"))
    w1 = max(r["p95_ms"] for r in perf if r["vus"] == 1)
    w5 = max(r["p95_ms"] for r in perf if r["vus"] == 5)
    E.append(("RC-2 actual", rf"max p95 {re.escape(str(w1))} ms \(1 VU\), {re.escape(str(w5))} ms \(5 VUs\)"))
    ac = json.loads((RES / "area3b_raw" / "security" / "access_checks.json").read_text(encoding="utf-8"))["checks"]
    al = sum(1 for x in ac if x["expected"].lower().startswith("allowed"))
    de = sum(1 for x in ac if x["expected"].lower().startswith("denied"))
    E.append(("access counts", rf"{al} allowed, {de} denied, {len(ac) - al - de} mixed"))
    E.append(("defect records", rf"{gm['defects_records']} defect records \({gm['defects_unique']} unique\)"))
    E.append(("open defects", rf"{sum(gm['open_by_severity'].values())} open \({gm['open_by_severity']['Major']} Major\)"))
    E.append(("defect density", rf"density {re.escape(str(gm['density_scope_per_kloc']))}/KLOC"))
    E.append(("requirements coverage", rf"requirements coverage {re.escape(gm['req_coverage'])}"))
    import csv
    rows = list(csv.DictReader((TEAM / "mgmt" / "06_defect_log.csv").open(encoding="utf-8")))
    rc1 = [d["id"] for d in rows if d["status"] == "Open" and d["severity"] in ("Critical", "Major") and d["risk"] in ("R-01", "R-05", "R-06")]
    E.append(("RC-1 count", rf"{len(rc1)} open Major defects on R-01/R-05/R-06"))
    for i in rc1:
        E.append((f"RC-1 id {i}", re.escape(i)))
    s = json.loads((RES / "area1_sonar_metrics.json").read_text(encoding="utf-8"))["projects"]
    b, sc = s["sqe-crm-backend"]["measures"], s["sqe-crm-leads-scope"]["measures"]
    E.append(("Sonar backend", rf"{b['bugs']} bugs, {b['vulnerabilities']} vulnerabilities"))
    E.append(("Sonar scope", rf"{sc['files']} files, {sc['ncloc']} ncloc\): {sc['bugs']} bugs, {sc['vulnerabilities']} vulnerabilities"))
    E.append(("decision", r"Decision: HOLD"))
    E.append(("student verification pending", r"Student verification status: PENDING"))
    return E


def _group(n: int) -> list[str]:
    s = str(n)
    if len(s) <= 3:
        return [s]
    head = len(s) % 3 or 3
    return [s[:head]] + [s[i:i + 3] for i in range(head, len(s), 3)]


Q = r"(?<![\"“])"  # a quoted occurrence ("...") is a labelled historical mention, not a current claim
STALE = [  # strings from before the review fixes that must not be printed as current values
    ("old access split 5/7", Q + r"5 allowed, 7 denied"),
    ("old access split 6/6", Q + r"6 allowed, 6 denied"),
    ("old defect count", Q + r"\b35 defect records\b"),
    ("old 'set before the tests' claim", Q + r"set (from the test basis and code reading )?before the tests"),
    ("old 'nothing was relaxed' claim", Q + r"nothing was relaxed after seeing the results"),
    ("truncated root cause", r"\w \.\.\. \| "),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", default=str(ROOT.parent / "submission" / "Project_24I-3118_B.pdf"))
    pdf = Path(ap.parse_args().pdf)
    import pymupdf
    doc = pymupdf.open(pdf)
    text = " ".join(page.get_text() for page in doc)
    text = re.sub(r"\s+", " ", text.replace("­", ""))
    print(f"PDF size: {pdf.stat().st_size} bytes")
    lines, bad = [f"PDF: {pdf.name} ({len(doc)} pages)", ""], 0
    for label, rx in expected():
        hit = re.search(rx, text)
        lines.append(f"{'OK  ' if hit else 'FAIL'} expected  {label:32s} /{rx}/" + (f"  -> '{hit.group(0)}'" if hit else ""))
        bad += 0 if hit else 1
    for label, rx in STALE:
        hit = re.search(rx, text, flags=re.I)
        lines.append(f"{'FAIL' if hit else 'OK  '} absent    {label:32s} /{rx}/" + (f"  -> found '{hit.group(0)}'" if hit else ""))
        bad += 1 if hit else 0
    lines += ["", f"RESULT: {'PASS' if bad == 0 else 'FAIL'} ({bad} problem(s))"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
