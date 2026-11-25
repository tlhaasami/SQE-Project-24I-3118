#!/usr/bin/env python3
"""Build the requirements traceability matrix from the real result files.

Reproducible: reads only committed result files (plus a pytest *collection*
of tests/team/api to read the FR/BR markers, no API needed) and writes

  docs/team/mgmt/05_traceability_long.csv    one row per (requirement, test)
  docs/team/mgmt/05_traceability_matrix.csv  one row per requirement
  docs/team/mgmt/05_traceability_matrix.md   the matrix + coverage metrics

Sources (all under docs/team/ unless noted):
  unit      results/area1_req_trace.csv              (req markers + outcome of every unit case: 440 after the review fixes)
  api       tests/team/api markers (pytest --collect-only) + results/area2_api_junit.xml outcomes
  e2e       results/area3a_playwright_after_fix_5190/results.json + usecases/use_cases.md flow table
  usab/a11y same Playwright run (USAB-*, A11Y-AXE-*)
  security  results/area3b_raw/security/access_checks.json, session_controls.json
  perf      results/area3b_raw/perf_rerun/perf_results.json  (run set 2, quiet machine; POST /api/leads/ = FR-01;
            run set 1 in area3b_raw/perf/ is contended and superseded, see results/area3b_perf_rerun_note.md)
  recovery  results/area3b_raw/recovery/test_double_junit.xml, isolated_stack_junit.xml

Usage (repo root):  python scripts/team/build_traceability.py
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEAM = ROOT / "docs" / "team"
RES = TEAM / "results"
OUT = TEAM / "mgmt"
REQ_RE = re.compile(r"\b(FR|BR)-(\d{2})\b")
LEVELS = ["unit", "api", "e2e", "usability_a11y", "security", "perf", "recovery"]


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


# --------------------------------------------------------------- requirements
def load_requirements():
    text = (TEAM / "00_system_and_scope.md").read_text(encoding="utf-8")
    reqs = {}
    for line in text.splitlines():
        m = re.match(r"^\| (FR-\d{2}|BR-\d{2}) \| ([^|]+) \| ([^|]+) \|", line)
        if m:
            rid = m.group(1)

            desc = m.group(3).strip()  # FR: requirement text, BR: rule text
            desc = re.sub(r"[*`]", "", desc)
            reqs[rid] = desc[:90]
    return dict(sorted(reqs.items(), key=lambda kv: (kv[0][:2] != "FR", kv[0])))


def reqs_in(s: str):
    return sorted({f"{a}-{b}" for a, b in REQ_RE.findall(s or "")})


# --------------------------------------------------------------------- levels
def unit_rows():
    f = RES / "area1_req_trace.csv"
    with f.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            # the 6 'skipped' rows are the strict xfails of DEF-A1-001 / DEF-A1-002 (area1_pytest_full.txt)
            o = r["outcome"]
            out = "passed" if o == "passed" else ("xfail" if o in ("skipped", "xfailed") else "failed")
            for rq in reqs_in(r["requirements"].replace(";", " ")) or [None]:
                yield rq, "unit", r["test_id"], out, rel(f)


def junit_outcomes(path: Path):
    res = {}
    for tc in ET.parse(path).getroot().iter("testcase"):
        out = "passed"
        for ch in tc:
            if ch.tag in ("failure", "error"):
                out = "failed"
            elif ch.tag == "skipped":
                msg = (ch.get("type", "") + " " + (ch.get("message") or ""))
                out = "xfail" if ("xfail" in msg or "DEF-" in msg) else "skipped"
        res[(tc.get("classname"), tc.get("name"))] = out
    return res


def api_markers():
    """Collect tests/team/api with pytest and return {nodeid: [FR/BR ids]}."""
    import pytest  # host pytest; collection only, the API is not contacted

    class Grab:
        def __init__(self):
            self.items = {}

        def pytest_collection_modifyitems(self, items):
            for it in items:
                ids = sorted({m.name.replace("_", "-") for m in it.iter_markers()
                              if re.fullmatch(r"(FR|BR)_\d{2}", m.name)})
                self.items[it.nodeid] = ids

    grab = Grab()
    cwd = os.getcwd()
    os.chdir(ROOT / "tests" / "team" / "api")
    try:
        rc = pytest.main(["--collect-only", "-q", "-p", "no:cacheprovider"], plugins=[grab])
    finally:
        os.chdir(cwd)
    if rc not in (0, 5) or not grab.items:
        sys.exit(f"API test collection failed (rc={rc})")
    return grab.items


# Operation-level requirement for generated cases that carry no FR/BR id of their
# own (e.g. the `title` field): the operation they exercise.
OP_DEFAULT = {"test_create_ep_bva": ["FR-01"], "test_patch_ep_bva": ["FR-08", "FR-09"],
              "test_put_ep_bva": ["FR-08", "FR-09"], "test_list_query_param": ["FR-03"]}


def api_rows():
    f = RES / "area2_api_junit.xml"
    outcomes = junit_outcomes(f)
    for nodeid, ids in api_markers().items():
        mod, _, name = nodeid.partition("::")
        out = outcomes.get((mod.replace(".py", ""), name))
        if out is None:
            continue  # collected but not in the final run (should not happen)
        func = name.split("[")[0]
        m = re.search(r"test_def(\d{3})", func)
        if not ids and m:  # weakness tests: trace through the defect record they evidence
            ids = defect_reqs(f"DEF-A2-{m.group(1)}")
        for rq in ids or OP_DEFAULT.get(func) or [None]:
            yield rq, "api", nodeid, out, rel(f)


def defect_reqs(def_id):
    f = TEAM / "defects" / f"{def_id}.md"
    if not f.exists():
        return []
    text = f.read_text(encoding="utf-8")
    fields = " ".join(m.group(1) for m in re.finditer(r"^\| (?:Requirement / rule|FR / BR) \| (.+) \|$", text, re.M))
    return reqs_in(fields)


def flow_reqs():
    text = (TEAM / "usecases" / "use_cases.md").read_text(encoding="utf-8")
    flows = {}
    for line in text.splitlines():
        m = re.match(r"^\| (UC-0\d-[A-Z]+\d?) \| [^|]+ \| ([^|]+) \|", line)
        if m:
            flows[m.group(1)] = reqs_in(m.group(2).replace("BR-02a", "BR-02").replace("BR-02b", "BR-02"))
    return flows


def playwright_rows():
    f = RES / "area3a_playwright_after_fix_5190" / "results.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    flows = flow_reqs()
    usab = {"USAB-W1": ["UC-01-EF1", "UC-01-MF"], "USAB-W2": ["UC-02-EF1", "UC-02-AF2"]}
    defect_reqs = {"DEF-A3A-004": ["FR-09", "FR-11", "BR-02", "BR-03"]}

    def walk(suite):
        for sp in suite.get("specs", []):
            for t in sp["tests"]:
                yield sp["title"], t
        for s in suite.get("suites", []):
            yield from walk(s)

    for s in data["suites"]:
        for title, t in walk(s):
            ok = t.get("status") == "expected"
            exp_fail = t.get("expectedStatus") == "failed"
            out = ("xfail" if exp_fail else "passed") if ok else "failed"
            tid = title.split(" ")[0]
            if tid in flows:
                for rq in flows[tid] or [None]:
                    yield rq, "e2e", title[:80], out, rel(f)
            elif tid in usab:
                for rq in sorted({r for fl in usab[tid] for r in flows.get(fl, [])}):
                    yield rq, "usability_a11y", title[:80], out, rel(f)
            elif tid in defect_reqs:
                for rq in defect_reqs[tid]:
                    yield rq, "e2e", title[:80], out, rel(f)
            elif tid.startswith("A11Y-AXE"):
                yield "NFR-A11Y", "usability_a11y", title[:80], out, rel(f)


def security_rows():
    for name in ("access_checks.json", "session_controls.json"):
        f = RES / "area3b_raw" / "security" / name
        data = json.loads(f.read_text(encoding="utf-8"))
        for c in data["checks"]:
            out = "passed" if c["result"] == "PASS" else "failed"
            ids = reqs_in(c.get("requirement", "")) or ["NFR-SEC"]
            for rq in ids:
                yield rq, "security", f"{c['id']} {c['role']}: {c['action']}"[:80], out, rel(f)


def perf_rows():
    f = RES / "area3b_raw" / "perf_rerun" / "perf_results.json"  # run set 2 (quiet machine)
    for r in json.loads(f.read_text(encoding="utf-8")):
        out = "passed" if r["meets_limits"] else "failed"
        tid = f"{r['run']} ({r['vus']} VU) p95 {r['p95_ms']} ms <= {r['p95_limit_ms']}, fail {r['unexpected_failure_pct']} %"
        for rq in ("FR-01", "NFR-PERF"):
            yield rq, "perf", tid, out, rel(f)


def recovery_rows():
    for name in ("test_double_junit.xml", "isolated_stack_junit.xml"):
        f = RES / "area3b_raw" / "recovery" / name
        for (cls, tname), out in junit_outcomes(f).items():
            ids = ["FR-10", "BR-03"] if "convert" in tname else ["FR-01", "BR-04"]
            for rq in ids + ["NFR-REC"]:
                yield rq, "recovery", f"{cls.split('.')[-1]}::{tname}", out, rel(f)


NFR = {"NFR-A11Y": "Accessibility of the key screens (axe-core, WCAG 2.1 AA)",
       "NFR-SEC": "Session / cookie controls (security)",
       "NFR-PERF": "Create-lead response time and failure rate under 1 and 5 users",
       "NFR-REC": "No partial / duplicate record after a failed write; retry reaches expected state"}


def main():
    reqs = load_requirements()
    rows = []
    for gen in (unit_rows, api_rows, playwright_rows, security_rows, perf_rows, recovery_rows):
        rows.extend(gen())
    OUT.mkdir(parents=True, exist_ok=True)

    with (OUT / "05_traceability_long.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["requirement", "level", "test_id", "outcome", "evidence_file"])
        for r in sorted(rows, key=lambda r: (r[0] or "~untraced", LEVELS.index(r[1]), r[2])):
            w.writerow(r)

    untraced = [r for r in rows if r[0] is None]
    rows_all = rows
    rows = [r for r in rows if r[0] is not None]
    agg = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for rq, lvl, _, out, _ in rows:
        agg[rq][lvl][out] += 1

    all_ids = list(reqs) + list(NFR)
    matrix = []
    for rq in all_ids:
        cells, total, failed, xfail, levels = {}, 0, 0, 0, 0
        for lvl in LEVELS:
            c = agg[rq][lvl]
            n = sum(c.values())
            total += n
            failed += c["failed"]
            xfail += c["xfail"]
            levels += 1 if n else 0
            cells[lvl] = "-" if not n else f"{n} ({c['passed']}P" + (f"/{c['xfail']}X" if c['xfail'] else "") + (f"/{c['failed']}F" if c['failed'] else "") + ")"
        status = "NOT COVERED" if not total else ("FAIL" if failed else ("PASS, known defect(s) xfail" if xfail else "PASS"))
        matrix.append({"requirement": rq, "description": reqs.get(rq) or NFR[rq], **cells,
                       "tests_total": total, "levels_covered": levels, "status": status})

    with (OUT / "05_traceability_matrix.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(matrix[0].keys()))
        w.writeheader()
        w.writerows(matrix)

    fr_br = [m for m in matrix if m["requirement"] in reqs]
    covered = [m for m in fr_br if m["tests_total"] > 0]
    multi = [m for m in fr_br if m["levels_covered"] >= 2]
    no_fail = [m for m in covered if m["status"] != "FAIL"]
    per_level = {lvl: sum(1 for m in fr_br if m[lvl] != "-") for lvl in LEVELS}
    totals = defaultdict(lambda: defaultdict(int))
    seen = set()
    for rq, lvl, tid, out, _ in rows_all:
        if (lvl, tid) in seen:
            continue
        seen.add((lvl, tid))
        totals[lvl][out] += 1

    L = []
    L.append("# 05 Traceability matrix and requirements coverage\n")
    L.append("**Generated** by `python scripts/team/build_traceability.py` from the committed result files; do not edit by hand, re-run the script. "
             "Cell format: `tests (P = passed / X = expected-fail on a recorded defect / F = failed)`. A test that traces to several requirements is listed under each of them; "
             "the per-level totals below count every test once.\n")
    L.append("Evidence: `docs/team/mgmt/05_traceability_long.csv` (one row per requirement x test, with the evidence file), `docs/team/mgmt/05_traceability_matrix.csv`.\n")
    L.append("## Requirements coverage (FR-01..FR-13, BR-01..BR-04)\n")
    L.append("| Metric | Value |\n|---|---|")
    L.append(f"| Requirements covered by at least one executed test | **{len(covered)}/{len(fr_br)} = {100*len(covered)/len(fr_br):.0f} %** |")
    L.append(f"| Requirements covered at 2 or more test levels | {len(multi)}/{len(fr_br)} = {100*len(multi)/len(fr_br):.0f} % |")
    L.append(f"| Covered requirements with no failing test (xfails = recorded open defects) | {len(no_fail)}/{len(covered)} |")
    L.append(f"| Requirements with at least one expected-fail test (open defect) | {sum(1 for m in fr_br if 'xfail' in m['status'])}/{len(fr_br)} |")
    for lvl in LEVELS:
        L.append(f"| Coverage at level `{lvl}` | {per_level[lvl]}/{len(fr_br)} = {100*per_level[lvl]/len(fr_br):.0f} % |")
    L.append("")
    L.append("## Executed tests per level (each test counted once)\n")
    L.append("| Level | Tests | Passed | Expected-fail (open defect) | Failed | Source |\n|---|---|---|---|---|---|")
    src = {"unit": "results/area1_req_trace.csv", "api": "results/area2_api_junit.xml + markers",
           "e2e": "results/area3a_playwright_after_fix_5190/results.json", "usability_a11y": "same Playwright run (USAB-*, A11Y-AXE-*)",
           "security": "area3b_raw/security/access_checks.json, session_controls.json", "perf": "area3b_raw/perf_rerun/perf_results.json (run set 2)",
           "recovery": "area3b_raw/recovery/*_junit.xml"}
    for lvl in LEVELS:
        t = totals[lvl]
        L.append(f"| {lvl} | {sum(t.values())} | {t['passed']} | {t['xfail']} | {t['failed']} | `{src[lvl]}` |")
    L.append("\nSecurity `failed` = the session/header control checks SC-04 (UI security headers missing, DEF-A3B-001) and SC-05 (CORS allow-all, DEF-A3B-002): real findings, not broken tests.\n")
    L.append("Tests that trace to no FR/BR/NFR id (counted in the totals above, not in the matrix): "
             + ("; ".join(f"`{lvl}` {tid}" for _, lvl, tid, _, _ in untraced) or "none") + ".\n")
    L.append("## Matrix\n")
    hdr = ["Req", "Description"] + LEVELS + ["Levels", "Status"]
    L.append("| " + " | ".join(hdr) + " |")
    L.append("|" + "---|" * len(hdr))
    for m in matrix:
        L.append("| " + " | ".join([m["requirement"], m["description"].replace("|", "/")] + [m[l] for l in LEVELS]
                                   + [str(m["levels_covered"]), m["status"]]) + " |")
    L.append("")
    L.append("## Mapping rules (how each level is traced)\n")
    L.append("* **unit**: `req` markers recorded per case in `area1_req_trace.csv` (Area 1).")
    L.append("* **api**: `FR_xx` / `BR_xx` pytest markers (module `pytestmark`, decorators, and per generated case from `x-requirements` / `x-business-rules` of the spec, `a2lib.case_marks`), "
             "joined with the outcome in `area2_api_junit.xml`. Generated cases of fields that carry no id (e.g. `title`) are traced to the operation they exercise: "
             "POST -> FR-01, PATCH/PUT -> FR-08, FR-09, list -> FR-03.")
    L.append("* **e2e**: Playwright test title prefix = flow id (UC-01-MF ...), FR/BR from the flow-to-test table of `usecases/use_cases.md` (BR-02a/b counted as BR-02); DEF-A3A-004 repro tests use the FR/BR of the defect record.")
    L.append("* **usability_a11y**: USAB-W1 = flows UC-01-EF1 + UC-01-MF, USAB-W2 = UC-02-EF1 + UC-02-AF2; axe scans -> NFR-A11Y. Lighthouse runs are not test cases (scores in `area3a_summary.md`).")
    L.append("* **security**: the `requirement` field of each access check (AC-01..12); session controls (SC-*) -> NFR-SEC.")
    L.append("* **perf**: the 4 measured k6 runs of run set 2 (quiet machine, `area3b_raw/perf_rerun/`; run set 1 contended and superseded) of `POST /api/leads/` -> FR-01 + NFR-PERF (pass = meets the limits fixed in `area3b_perf_targets.md`).")
    L.append("* **recovery**: conversion cases -> FR-10, BR-03; create cases -> FR-01, BR-04; all -> NFR-REC.")
    (OUT / "05_traceability_matrix.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"requirements covered {len(covered)}/{len(fr_br)}; multi-level {len(multi)}; rows {len(rows)}")
    for lvl in LEVELS:
        print(lvl, dict(totals[lvl]))


if __name__ == "__main__":
    main()
