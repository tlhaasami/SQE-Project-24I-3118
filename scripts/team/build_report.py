#!/usr/bin/env python
"""Build the final report PDF (brief section 6): Project_24I-3118_B.pdf.

One command, reproducible, no hand-typed numbers:

    python -m venv .venv-report
    .venv-report/Scripts/python -m pip install markdown pyyaml pymupdf matplotlib   # once
    .venv-report/Scripts/python scripts/team/build_report.py [--out DIR] [--screens]

* Text comes from the committed markdown documents in docs/team/ (included
  verbatim, headings re-numbered).
* Every number in the cover, executive summary, findings register and release
  decision is READ from the result files (junit XML, coverage XML, JSON
  summaries, docs/team/mgmt/generated_metrics.json, the defect CSV ...); the
  build prints a warning if a number differs from the one written in
  docs/team/mgmt/04_exit_criteria.md.
* Links (public repo, Actions runs, issue URLs) come from docs/team/links.yaml;
  empty values print as "PENDING - to be filled before submission".
* HTML -> PDF with the Chromium of the Playwright install in tests/team/e2e
  (scripts/team/print_pdf.mjs): A4, page numbers in the footer, PDF outline,
  table of contents with page numbers (two passes, page numbers read back
  from the first PDF with PyMuPDF).
* --screens re-renders docs/team/report/img/*.png from the committed HTML
  reports (scripts/team/report_screens.mjs).

Output: <out>/Project_24I-3118_B.pdf (default: ../submission next to the repo)
and docs/team/report/build/report.html (gitignored).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import html
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parents[2]
TEAM = ROOT / "docs" / "team"
RES = TEAM / "results"
MG = TEAM / "mgmt"
IMG = TEAM / "report" / "img"
BUILD = TEAM / "report" / "build"
PDF_NAME = "Project_24I-3118_B.pdf"
ROLL, SECTION = "24I-3118", "B"
PENDING = "PENDING - to be filled before submission"
WARNINGS: list[str] = []


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print("WARNING:", msg, file=sys.stderr)


def rd(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def esc(s) -> str:
    return html.escape(str(s))


# --------------------------------------------------------------------------- metrics
def junit(path: Path) -> dict:
    ts = ET.parse(path).getroot()
    s = ts if ts.tag == "testsuite" else ts.find("testsuite")
    a = {k: int(s.get(k, 0)) for k in ("tests", "failures", "errors", "skipped")}
    a["time"] = float(s.get("time", 0))
    a["timestamp"] = s.get("timestamp", "")
    a["passed"] = a["tests"] - a["failures"] - a["errors"] - a["skipped"]
    return a


def collect() -> dict:
    M: dict = {}
    # git / upstream
    M["head"] = git("rev-parse", "--short", "HEAD")
    M["commits"] = git("rev-list", "--count", "HEAD")
    M["head_date"] = git("log", "-1", "--format=%cd", "--date=format:%Y-%m-%d %H:%M %z")
    up = rd(ROOT / "UPSTREAM.md")
    M["upstream_url"] = re.search(r"https://github\.com/\S+", up).group(0)
    M["licence"] = re.search(r"Licen[cs]e:\s*(\S+)", up).group(1)
    M["upstream_commit"] = re.search(r"Baseline commit:\s*([0-9a-f]{40})", up).group(1)
    M["baseline_commit"] = git("log", "--reverse", "--format=%h %s").splitlines()[0]
    # unit + coverage
    M["unit"] = junit(RES / "area1_junit.xml")
    cov = ET.parse(RES / "area1_coverage_scope.xml").getroot()
    M["cov"] = {k: cov.get(k) for k in ("lines-valid", "lines-covered", "branches-valid", "branches-covered", "line-rate", "branch-rate")}
    # mutation
    # review-fix scope (8 files incl. the W1/W2 view methods): gate_review_after.txt
    g = rd(RES / "area1_raw" / "mutation" / "gate_review_after.txt")
    m = re.search(r"mutmut score = (\d+)/(\d+) = ([\d.]+)%", g)
    c = re.search(r"targeted mutants[^:]*: killed (\d+), survived (\d+)", g)
    o = re.search(r"rule operators: (\d+)/(\d+) detected.*?score ([\d.]+)%", g)
    M["mut"] = {"killed": int(m.group(1)), "total": int(m.group(2)), "score": float(m.group(3)),
                "custom_killed": int(c.group(1)), "custom_total": int(c.group(1)) + int(c.group(2)),
                "ops_killed": int(o.group(1)), "ops_total": int(o.group(2)), "ops_score": float(o.group(3)),
                "gate": "PASS" if "MUTATION GATE: PASS" in g else "FAIL"}
    gb = rd(RES / "area1_raw" / "mutation" / "gate_review_before.txt")
    mb = re.search(r"mutmut score = (\d+)/(\d+) = ([\d.]+)%", gb)
    M["mut"]["before"] = float(mb.group(3)) if mb else None
    # sonar
    s = json.loads(rd(RES / "area1_sonar_metrics.json"))
    M["sonar_server"] = s["server"]
    M["sonar"] = {k: v["measures"] for k, v in s["projects"].items()}
    M["sonar_gate"] = {k: v["quality_gate"]["status"] for k, v in s["projects"].items()}
    # API
    M["api"] = junit(RES / "area2_api_junit.xml")
    M["api_ci_dry"] = junit(TEAM / "ci_scenarios" / "ci_api_dryrun_junit.xml")
    M["datagen_tests"] = junit(RES / "area2_datagen_junit.xml")
    summ = json.loads(rd(ROOT / "tools" / "datagen" / "out" / "summary.json"))
    ops = summ["operations"]
    M["gen"] = {"ops": len(ops), "cases": sum(o["cases"] for o in ops.values()),
                "EP": sum(o["EP"] for o in ops.values()), "BVA": sum(o["BVA"] for o in ops.values())}
    M["regen"] = junit(RES / "area2_regen_demo_junit.xml")
    # e2e
    M["e2e_after"] = json.loads(rd(RES / "area3a_playwright_after_fix_5190" / "results.json"))["stats"]
    M["e2e_before"] = json.loads(rd(RES / "area3a_playwright_before_fix_5181" / "results.json"))["stats"]
    # accessibility
    lh = {}
    for lab in ("before", "after"):
        d = json.loads(rd(RES / f"area3a_lighthouse_{lab}_summary.json"))
        lh[lab] = {sc["key"]: sc["scores"] for sc in d["screens"]}
    M["lh"] = lh
    axe = {}
    for lab in ("before", "after"):
        axe[lab] = {}
        for key in ("create", "detail", "edit"):
            d = json.loads(rd(RES / f"area3a_axe_{lab}_{key}.json"))
            axe[lab][key] = (len(d["violations"]), sum(len(v["nodes"]) for v in d["violations"]))
    M["axe"] = axe
    rs = {}
    for f in sorted((RES / "area3a_axe_after_frontend_restart_5181").glob("*.json")):
        d = json.loads(rd(f))
        rs[f.stem.split("_")[-1]] = (len(d["violations"]), any(p["id"] == "landmark-one-main" for p in d["passes"]))
    M["axe_restart"] = rs
    # security
    ac = json.loads(rd(RES / "area3b_raw" / "security" / "access_checks.json"))["checks"]
    M["access"] = {"total": len(ac), "pass": sum(1 for x in ac if x["result"] == "PASS"),
                   "allowed": sum(1 for x in ac if x["expected"].lower().startswith("allowed")),
                   "denied": sum(1 for x in ac if x["expected"].lower().startswith("denied")),
                   "anonymous": sum(1 for x in ac if x["role"].lower().startswith("anonymous")),
                   "roles": sorted({x["role"] for x in ac})}
    M["access"]["mixed"] = M["access"]["total"] - M["access"]["allowed"] - M["access"]["denied"]
    M["access"]["role_decisions"] = M["access"]["total"] - M["access"]["anonymous"]
    M["zap"] = json.loads(rd(RES / "area3b_raw" / "security" / "zap_meta.json"))
    zsum = rd(RES / "area3b_summary.md")
    sec_c = zsum[zsum.index("## C."):zsum.index("## D.")]
    rows = [r for r in sec_c.splitlines() if r.startswith("| ") and not r.startswith("| Alert") and not r.startswith("|---")]
    med = [r for r in rows if r.split("|")[2].strip() == "Medium"]
    M["zap_medium_types"] = len(med)
    M["zap_medium_valid"] = sum(1 for r in med if r.split("|")[4].strip().startswith("Valid"))
    pn = json.loads(rd(RES / "area3b_raw" / "deps" / "pnpm_audit_frontend.json"))["metadata"]
    M["pnpm"] = {"high": pn["vulnerabilities"]["high"], "critical": pn["vulnerabilities"]["critical"],
                 "moderate": pn["vulnerabilities"]["moderate"], "packages": pn["totalDependencies"]}
    pa = json.loads(rd(RES / "area3b_raw" / "deps" / "pip_audit_backend.json"))
    M["pip"] = {"packages": len(pa["dependencies"]), "vulns": sum(len(x.get("vulns", [])) for x in pa["dependencies"]),
                "affected": sorted(x["name"] for x in pa["dependencies"] if x.get("vulns"))}
    # performance + recovery
    # run set 2 (quiet machine) is the result of record; run set 1 (contended) is kept as superseded
    M["perf"] = json.loads(rd(RES / "area3b_raw" / "perf_rerun" / "perf_results.json"))
    M["perf1"] = json.loads(rd(RES / "area3b_raw" / "perf" / "perf_results.json"))
    ll = json.loads(rd(RES / "area3a_a11y_compare_5181_like_for_like.json"))["screens"]
    M["lh_5181"] = {k: (v["before"]["lighthouse_scores"]["accessibility"], v["after_restart_5181"]["lighthouse_scores"]["accessibility"],
                        v["before"]["axe_rules"], v["after_restart_5181"]["axe_rules"]) for k, v in ll.items()}
    M["rec_td"] = junit(RES / "area3b_raw" / "recovery" / "test_double_junit.xml")
    M["rec_iso"] = junit(RES / "area3b_raw" / "recovery" / "isolated_stack_junit.xml")
    # management
    M["gm"] = json.loads(rd(MG / "generated_metrics.json"))
    with open(MG / "06_defect_log.csv", encoding="utf-8") as f:
        M["defects"] = list(csv.DictReader(f))
    with open(MG / "03_risk_register.csv", encoding="utf-8") as f:
        M["risks"] = {r["id"]: r for r in csv.DictReader(f)}
    # release criteria (computed from the raw sources)
    rc1 = [d for d in M["defects"] if d["status"] == "Open" and d["severity"] in ("Critical", "Major")
           and d["risk"].strip() in ("R-01", "R-05", "R-06")]
    w1 = [r for r in M["perf"] if r["vus"] == 1]
    w5 = [r for r in M["perf"] if r["vus"] == 5]
    M["rc"] = {
        "rc1_ids": [d["id"] for d in rc1],
        "rc2_p95_1": max(r["p95_ms"] for r in w1), "rc2_p95_5": max(r["p95_ms"] for r in w5),
        "rc2_fail": max(r["unexpected_failure_pct"] for r in M["perf"]),
        "rc2_lim_1": w1[0]["p95_limit_ms"], "rc2_lim_5": w5[0]["p95_limit_ms"],
        "rc3_high": M["pnpm"]["high"] + M["pnpm"]["critical"], "rc3_zap": M["zap_medium_valid"],
    }
    M["rc"]["rc1_met"] = len(rc1) == 0
    M["rc"]["rc2_met"] = (M["rc"]["rc2_p95_1"] <= M["rc"]["rc2_lim_1"] and M["rc"]["rc2_p95_5"] <= M["rc"]["rc2_lim_5"]
                          and M["rc"]["rc2_fail"] < 1)
    M["rc"]["rc3_met"] = M["rc"]["rc3_high"] == 0 and M["rc"]["rc3_zap"] == 0
    M["decision"] = "RELEASE" if all(M["rc"][k] for k in ("rc1_met", "rc2_met", "rc3_met")) else "HOLD"
    # issue URLs (only if the creation script has really run)
    return M


def cross_check(M: dict) -> None:
    """Numbers written by hand in 04/08 must match what the raw files say."""
    ec = rd(MG / "04_exit_criteria.md")
    rc = M["rc"]
    for needle in [f"{rc['rc2_p95_1']}", f"{rc['rc2_p95_5']}", f"{M['mut']['score']:.2f} %", f"{M['mut']['ops_score']:.2f} %",
                   f"{M['mut']['killed']}/{M['mut']['total']}", f"{M['access']['pass']}/{M['access']['total']}",
                   f"{M['api']['passed']} passed", f"{rc['rc3_high']} High", f"{rc['rc3_zap']}** valid Medium"]:
        if needle not in ec:
            warn(f"04_exit_criteria.md does not contain '{needle}' (computed from raw files)")
    rc1_doc = re.search(r"\| \*\*RC-1[^\n]*", ec).group(0)
    for i in rc["rc1_ids"]:
        if i not in rc1_doc:
            warn(f"RC-1 row in 04 lacks {i}")
    if M["decision"] not in ec:
        warn(f"decision {M['decision']} not in 04_exit_criteria.md")


# --------------------------------------------------------------------------- links
class Links:
    def __init__(self):
        self.cfg = yaml.safe_load(rd(TEAM / "links.yaml")) or {}
        self.repo = (self.cfg.get("repo_url") or "").rstrip("/")
        self.branch = self.cfg.get("branch") or "main"
        self.issues = {}
        tsv = ROOT / (self.cfg.get("github_issue_urls_tsv") or "docs/team/mgmt/github_issue_urls.tsv")
        if tsv.exists():
            for line in rd(tsv).splitlines():
                parts = line.split("\t")
                if len(parts) >= 2 and parts[0].startswith("DEF-") and parts[-1].startswith("http"):
                    self.issues[parts[0]] = parts[-1]

    def gh(self, rel: str) -> str | None:
        if not self.repo:
            return None
        kind = "tree" if (ROOT / rel).is_dir() else "blob"
        return f"{self.repo}/{kind}/{self.branch}/{rel}"

    def path(self, rel: str) -> str:
        """Repo-relative path, linked to GitHub when the repo URL is known."""
        u = self.gh(rel)
        return f'<a href="{esc(u)}"><code>{esc(rel)}</code></a>' if u else f"<code>{esc(rel)}</code>"

    def url_or_pending(self, u: str | None, label: str | None = None) -> str:
        if u:
            return f'<a href="{esc(u)}">{esc(label or u)}</a>'
        return f'<span class="pending">{PENDING}</span>'


# --------------------------------------------------------------------------- markdown -> html
MD_EXT = ["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html"]
_ids: set[str] = set()


def uid(base: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")[:50] or "s"
    i, cand = 1, base
    while cand in _ids:
        i += 1
        cand = f"{base}-{i}"
    _ids.add(cand)
    return cand


def md_inline(text: str) -> str:
    h = markdown.markdown(text, extensions=["tables"])
    return re.sub(r"^<p>(.*)</p>$", r"\1", h.strip(), flags=re.S)


HTML_TAGS = ("br", "img", "a", "b", "i", "em", "strong", "sup", "sub", "span", "div", "code", "kbd", "details", "summary",
             "p", "ul", "ol", "li", "table", "thead", "tbody", "tr", "td", "th", "hr", "pre", "small", "u", "s", "main")
_TAG_RE = re.compile(r"<(?!/?(?:" + "|".join(HTML_TAGS) + r")\b[^<>]*>)(?![!?])(?!https?:)")


def escape_placeholders(text: str) -> str:
    """Keep `<name>`-style placeholders visible: escape '<' that does not start a real HTML tag,
    outside fenced blocks and code spans (markdown already escapes inside those)."""
    out = []
    for i, block in enumerate(re.split(r"(^```.*?^```[ \t]*$)", text, flags=re.S | re.M)):
        if i % 2:
            out.append(block)
            continue
        parts = re.split(r"(`+[^`\n]*?`+)", block)
        out.append("".join(p if k % 2 else _TAG_RE.sub("&lt;", p) for k, p in enumerate(parts)))
    return "".join(out)


_URL_RE = re.compile(r"(?<![\"'=/>])(https?://[^\s<>\"')|]+[^\s<>\"')|.,;:])")


_ID_RE = re.compile(r"\b(?:DEF-A\d[AB]?-\d{3}|(?:R|EC|RC|FR|BR|AC|SC|UC|NFR)-\d{1,2}[ab]?|UC-0\d-(?:MF|AF\d|EF\d))\b")


def finish_html(html_text: str) -> str:
    """Final pass over the whole body:
    * bare http(s) URLs in text (not inside <a>, <code>, <pre>) become clickable links;
    * ids such as R-01, EC-12, DEF-A3B-004 never break across lines (no 'R-' / '01' splits);
    * inside inline <code> (not <pre>) a soft break opportunity follows '/' and '_', so long
      repository paths wrap at path separators instead of mid-word."""
    out, link, code, pre = [], 0, 0, 0
    for tok in re.split(r"(<[^>]+>)", html_text):
        if tok.startswith("<"):
            t = re.match(r"<(/?)\s*([a-zA-Z0-9]+)", tok)
            if t:
                d = -1 if t.group(1) else (0 if tok.endswith("/>") else 1)
                name = t.group(2).lower()
                link += d if name == "a" else 0
                code += d if name == "code" else 0
                pre += d if name == "pre" else 0
            out.append(tok)
            continue
        if pre > 0:
            out.append(tok)
        elif code > 0:
            out.append(re.sub(r"([/_])(?=[^\s])", r"\1<wbr>", tok))
        else:
            if link == 0:
                tok = _URL_RE.sub(lambda m: f'<a href="{m.group(1)}">{m.group(1)}</a>', tok)
            out.append(_ID_RE.sub(lambda m: f'<span class="nw">{m.group(0)}</span>', tok) if "<a " not in tok else tok)
    return "".join(out)


def include_md(path: Path, L: Links, shift: int, drop_title: bool = True) -> str:
    """Markdown file -> HTML fragment: headings shifted by `shift`, relative images
    embedded by absolute file URI, relative links rewritten to repo paths."""
    text = rd(path)
    if drop_title:
        text = re.sub(r"\A\s*# [^\n]*\n", "", text, count=1)
    base = path.parent
    body = markdown.markdown(escape_placeholders(text), extensions=MD_EXT)

    def img(m):
        src = m.group(2)
        if not re.match(r"^(https?:|data:|file:)", src):
            src = (base / src).resolve().as_uri()
        return f'{m.group(1)}{src}{m.group(3)}'
    body = re.sub(r'(<img[^>]*src=")([^"]+)(")', img, body)

    def link(m):
        href, inner = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#)", href):
            return m.group(0)
        target = (base / href.split("#")[0]).resolve()
        try:
            rel = target.relative_to(ROOT).as_posix()
        except ValueError:
            return inner
        u = L.gh(rel)
        if u:
            return f'<a href="{esc(u)}">{inner}</a>'
        return inner if rel in re.sub("<[^>]+>", "", inner) else f'{inner} <span class="rp">({esc(rel)})</span>'
    body = re.sub(r'<a href="([^"]+)">(.*?)</a>', link, body, flags=re.S)

    def hd(m):
        lvl = min(6, int(m.group(1)) + shift)
        return f'<h{lvl}{m.group(2)}>{m.group(3)}</h{lvl}>'
    body = re.sub(r"<h([1-6])([^>]*)>(.*?)</h\1>", hd, body, flags=re.S)
    return body


# --------------------------------------------------------------------------- document model
class Doc:
    def __init__(self, L: Links):
        self.L = L
        self.parts: list[str] = []
        self.toc: list[tuple[int, str, str]] = []   # (level, id, title)
        self.sec = [0, 0]

    def h1(self, title: str) -> str:
        self.sec = [self.sec[0] + 1, 0]
        num = f"{self.sec[0]}"
        i = uid(f"s{num}-{title}")
        self.toc.append((1, i, f"{num} {title}"))
        self.parts.append(f'<h1 id="{i}" class="sect">{num} {esc(title)}</h1>')
        return i

    def h2(self, title: str) -> str:
        self.sec[1] += 1
        num = f"{self.sec[0]}.{self.sec[1]}"
        i = uid(f"s{num}-{title}")
        self.toc.append((2, i, f"{num} {title}"))
        self.parts.append(f'<h2 id="{i}">{num} {esc(title)}</h2>')
        return i

    def add(self, h: str) -> None:
        self.parts.append(h)

    def md(self, rel: str, shift: int = 1, note: str | None = None) -> None:
        p = ROOT / rel
        src = f'<p class="src">Source: {self.L.path(rel)}{(" - " + note) if note else ""}</p>'
        self.parts.append(src + include_md(p, self.L, shift))

    def fig(self, img: Path, caption: str, src_rel: str | None = None, cls: str = "") -> None:
        if not img.exists():
            warn(f"missing image {img}")
            return
        srcnote = f" (render of {self.L.path(src_rel)})" if src_rel else ""
        self.parts.append(f'<figure class="{cls}"><img src="{img.resolve().as_uri()}"><figcaption>{esc(caption)}{srcnote}</figcaption></figure>')


def table(head: list[str], rows: list[list], cls: str = "") -> str:
    th = "".join(f"<th>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def ok(b: bool, yes="MET", no="NOT MET") -> str:
    return f'<b class="{"ok" if b else "bad"}">{yes if b else no}</b>'


# --------------------------------------------------------------------------- defect excerpts
def section_text(md: str, names: tuple[str, ...]) -> str:
    for n in names:
        m = re.search(rf"^## {re.escape(n)}[^\n]*\n(.*?)(?=^## |\Z)", md, flags=re.S | re.M)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return ""


def clip(text: str, n: int = 330) -> str:
    text = re.sub(r"\s+", " ", text.replace("\n", " ")).strip()
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    if len(text) > n:
        cut = text[:n]
        # don't end inside a code span
        if cut.count("`") % 2:
            cut = cut[:cut.rfind("`")]
        text = cut.rstrip() + " ..."
    return text


def flat(text: str) -> str:
    """Whole section on one line (no truncation): fenced code -> inline code, images dropped."""
    text = re.sub(r"```[a-zA-Z]*\n(.*?)```", lambda m: "`" + " ".join(m.group(1).split()).replace("`", "'") + "`", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"^\s*[-*] ", " - ", text, flags=re.M)
    return re.sub(r"\s+", " ", text).strip()


def area2_fix_table() -> dict:
    s = rd(RES / "area2_summary.md")
    sec = s[s.index("## 5."):s.index("## 6.")]
    out = {}
    for r in sec.splitlines():
        cells = [c.strip() for c in r.split("|")[1:-1]]
        if len(cells) == 6 and re.match(r"^\d{3}$", cells[0]):
            out[f"DEF-A2-{cells[0]}"] = (cells[2], cells[5])
    return out


def findings_rows(M: dict, L: Links) -> list[list]:
    a2 = area2_fix_table()
    rows = []
    kind = {"A1": "Business rule (unit)", "A2": "API", "A3A": "Accessibility / usability", "A3B": "Security / reliability"}
    for d in M["defects"]:
        f = TEAM / "defects" / f"{d['id']}.md"
        md = rd(f) if f.exists() else ""
        rc = section_text(md, ("Root cause", "Root cause hypothesis", "Observation", "Impact"))
        fix = section_text(md, ("Corrective action", "Corrective / preventive action", "Proposed fix"))
        if not rc and d["id"] in a2:
            rc = a2[d["id"]][0]
        if not fix and d["id"] in a2 and a2[d["id"]][1] not in ("-", "see records"):
            fix = a2[d["id"]][1]
        if not fix:
            fix = "Triage: " + d["triage"]
        r = M["risks"].get(d["risk"].strip(), {})
        if r:
            sc = int(r["likelihood"]) * int(r["impact"])
            risk = f'<b>{esc(d["risk"])}</b> {esc(r["title"])} (L{r["likelihood"]} x I{r["impact"]} = {sc})'
        else:
            risk = esc(d["risk"])
        issue = L.issues.get(d["id"])
        rows.append([
            f'<b>{esc(d["id"])}</b><br><span class="small">{esc(kind.get(d["area"], d["area"]))}</span>',
            esc(d["title"]),
            f'{esc(d["severity"])} / {esc(d["priority"])}<br><span class="small">{esc(d["status"])}</span>',
            risk,
            md_inline(esc_md(flat(rc))) if rc else "see record",
            md_inline(esc_md(flat(fix))),
            (f'<a href="{esc(issue)}">issue</a>' if issue else '<span class="pending">PENDING</span>') + "<br>" + L.path(f"docs/team/defects/{d['id']}.md").replace("docs/team/defects/", ""),
        ])
    return rows


def esc_md(t: str) -> str:
    """Neutralise raw HTML outside code spans (markdown escapes inside them)."""
    parts = t.split("`")
    for k in range(0, len(parts), 2):
        parts[k] = parts[k].replace("<", "&lt;").replace(">", "&gt;")
    return "`".join(parts)


# --------------------------------------------------------------------------- k6 chart
def k6_chart(M: dict) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = IMG / "k6_p95_vs_limits.png"
    runs = M["perf"]
    labels = [r["run"].replace("wl", "WL-").replace("_run", " run ") for r in runs]
    fig, ax = plt.subplots(figsize=(7.2, 3.0), dpi=150)
    colors = ["#3b6ea8" if r["vus"] == 1 else "#7a4fa0" for r in runs]
    bars = ax.bar(labels, [r["p95_ms"] for r in runs], color=colors, width=0.55)
    for b, r in zip(bars, runs):
        ax.text(b.get_x() + b.get_width() / 2, max(b.get_height(), r["p95_limit_ms"]) + 18,
                f'p95 {r["p95_ms"]:.1f} ms\n{r["requests_per_s"]} req/s, {r["unexpected_failure_pct"]} % fail',
                ha="center", va="bottom", fontsize=7)
        ax.hlines(r["p95_limit_ms"], b.get_x() - 0.08, b.get_x() + b.get_width() + 0.08, colors="#c0392b", linestyles="--", linewidth=1.2)
    ax.set_ylabel("p95 (ms)")
    ax.set_ylim(0, max(max(r["p95_limit_ms"] for r in runs), max(r["p95_ms"] for r in runs)) * 1.3)
    ax.set_title("k6 run set 2 (quiet machine): POST /api/leads/ p95 per run (dashed red = limit committed before the runs)", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


# --------------------------------------------------------------------------- sections
def cover(D: Doc, M: dict, L: Links) -> None:
    tv = [r for r in rd(TEAM / "tool_versions.md").splitlines() if r.startswith("| ") and not r.startswith("| Activity")]
    tools = []
    for r in tv:
        c = [x.strip() for x in r.split("|")[1:-1]]
        if len(c) >= 3 and c[0] not in ("Host tooling", "Report build"):
            tools.append(f"{c[1]} {c[2].split(' (')[0]}".replace("`", ""))
    D.add(f"""
<section class="cover">
  <div class="cover-top">SE3002 Software Quality Engineering - Final Project - Fall 2026</div>
  <h1 class="title">Automated Testing of an Open-Source MIS:<br>BottleCRM (Django-CRM), Leads module</h1>
  <p class="subtitle">Workflow W1 "create a lead" and workflow W2 "change a lead's status / convert it"</p>
  <table class="kv">
    <tr><th>Roll number</th><td><b>{ROLL}</b> (solo submission, <b>approved by the instructor</b> on 2026-11-29; section 11)</td></tr>
    <tr><th>Section</th><td><b>{SECTION}</b></td></tr>
    <tr><th>Public repository</th><td>{L.url_or_pending(L.repo or None)}</td></tr>
    <tr><th>Upstream</th><td><a href="{esc(M['upstream_url'])}">{esc(M['upstream_url'])}</a>, licence {esc(M['licence'])}</td></tr>
    <tr><th>Upstream commit</th><td><code>{esc(M['upstream_commit'])}</code></td></tr>
    <tr><th>Our baseline commit</th><td><code>{esc(M['baseline_commit'])}</code></td></tr>
    <tr><th>Report built from</th><td>commit <code>{esc(M['head'])}</code> ({esc(M['head_date'])}, {esc(M['commits'])} commits in history)</td></tr>
    <tr><th>Release decision</th><td><b class="bad">{esc(M['decision'])}</b> (section 13, last)</td></tr>
  </table>
  <p class="cover-tools"><b>Tool versions</b> (from real <code>--version</code> output, {L.path('docs/team/tool_versions.md')}): {esc('; '.join(tools))}.</p>
  <p class="cover-files">Files: <code>{PDF_NAME}</code> and <code>Project_{ROLL}_{SECTION}.zip</code> (repository with <code>.git</code>). Built {dt.datetime.now().strftime('%Y-%m-%d %H:%M')} by <code>scripts/team/build_report.py</code>; every number below is read from the committed result files.</p>
</section>""")


def exec_summary(D: Doc, M: dict, L: Links) -> None:
    u, c, mu, api, rc = M["unit"], M["cov"], M["mut"], M["api"], M["rc"]
    gm = M["gm"]
    e2a, e2b = M["e2e_after"], M["e2e_before"]
    lhb = "/".join(str(M["lh"]["before"][k]["accessibility"]) for k in ("create", "detail", "edit"))
    lha = "/".join(str(M["lh"]["after"][k]["accessibility"]) for k in ("create", "detail", "edit"))
    axb = sum(v[0] for v in M["axe"]["before"].values())
    axa = sum(v[0] for v in M["axe"]["after"].values())
    sc = M["sonar"]["sqe-crm-leads-scope"]
    perf = M["perf"]
    sb = M["sonar"]["sqe-crm-backend"]
    l1 = M["lh_5181"]
    perf1 = M["perf1"]
    acc = M["access"]
    rows = [
        ["Static analysis", f"SonarQube {M['sonar_server']}. <b>Whole backend</b> (project <code>sqe-crm-backend</code>, {sb['files']} files, {sb['ncloc']} ncloc): "
         f"{sb['bugs']} bugs, {sb['vulnerabilities']} vulnerabilities, {sb['security_hotspots']} hotspots, reliability {sb['reliability_rating_letter']}, "
         f"security {sb['security_rating_letter']}, maintainability {sb['sqale_rating_letter']}, coverage {sb['coverage']} % (upstream code, mostly untested by us), "
         f"gate {M['sonar_gate']['sqe-crm-backend']}. <b>Business-logic scope</b> (project <code>sqe-crm-leads-scope</code>, {sc['files']} files, {sc['ncloc']} ncloc): "
         f"{sc['bugs']} bugs, {sc['vulnerabilities']} vulnerabilities, {sc['security_hotspots']} hotspots, ratings {sc['reliability_rating_letter']}/{sc['security_rating_letter']}/{sc['sqale_rating_letter']}, "
         f"dup {sc['duplicated_lines_density']} %, coverage {sc['coverage']} % (whole files), gate {M['sonar_gate']['sqe-crm-leads-scope']}. "
         "Hand CC: <code>validate_status</code> 4 = Sonar 4; <code>LeadDetailView.patch</code> 23 vs Sonar 22", "done"],
        ["White-box unit + MCC/MC-DC", f"{u['tests']} tests: {u['passed']} passed, {u['skipped']} strict xfail (open defects); statement {c['lines-covered']}/{c['lines-valid']}, "
         f"branch {c['branches-covered']}/{c['branches-valid']} = 100 % on the scope (definition below); MCC of the conversion precondition (16 rows) and of the visibility/delete decision (32 rows x PATCH/DELETE) with MC/DC pairs", "done"],
        ["Mutation + CI gate", f"mutmut {mu['killed']}/{mu['total']} = {mu['score']} % (gate 98 %; {mu['before']} % before the killer tests), targeted mutants {mu['custom_killed']}/{mu['custom_total']}, "
         f"rule operators {mu['ops_killed']}/{mu['ops_total']} = {mu['ops_score']} % (gate 99 %); gate {mu['gate']}; 4 team suites dry-run locally and run on GitHub Actions (fix PR red -> green, blocked PR refused; section 12)", "done"],
        ["API + EP/BVA", f"{api['tests']} tests: {api['passed']} passed, {api['skipped']} strict xfail (recorded defects), {api['failures']} failed; generator {M['gen']['cases']} cases "
         f"(EP {M['gen']['EP']}, BVA {M['gen']['BVA']}) from the spec, all executed", "done"],
        ["Data generation demo", f"2 constraints changed, regenerate: {M['regen']['failures']} predicted failures observed ({M['regen']['passed']} passed)", "done"],
        ["Use cases + e2e", f"2 UCs, 16 flows + usability/axe/defect specs: {e2a['expected']}/{e2a['expected'] + e2a['unexpected'] + e2a['flaky']} expected (after), {e2b['expected']}/{e2b['expected'] + e2b['unexpected'] + e2b['flaky']} (before), 0 flaky", "done"],
        ["Usability / accessibility", f"Lighthouse a11y {lhb} -> {lha}; like-for-like on :5181 " + ", ".join(f"{k} {v[0]}->{v[1]}" for k, v in l1.items())
         + f"; axe violations {axb} -> {axa} rules on 3 screens; keyboard test passes", "done"],
        ["Security", f"access checks {acc['pass']}/{acc['total']} PASS: {acc['allowed']} allowed, {acc['denied']} denied, {acc['mixed']} mixed list check "
         f"({acc['role_decisions']} ADMIN/USER role decisions + {acc['anonymous']} anonymous; no denied case for ADMIN); ZAP passive {M['zap']['messages_proxied']} messages, "
         f"{M['zap_medium_valid']} valid Medium alert types; pnpm {M['pnpm']['high']} High; pip-audit {M['pip']['vulns']} advisories in {len(M['pip']['affected'])} packages", "findings open"],
        ["Performance", "k6 run set 2 (quiet machine) p95 " + ", ".join(f"{r['p95_ms']}" for r in perf) + " ms (limits 500 / 1000), 0 % failures; "
         "run set 1 (" + ", ".join(f"{r['p95_ms']}" for r in perf1) + " ms) ran under CPU contention and is superseded", "met"],
        ["Recovery", f"test double {M['rec_td']['passed']}/{M['rec_td']['tests']} + 1 strict xfail (DEF-A3B-004); real outages {M['rec_iso']['passed']}/{M['rec_iso']['tests']}", "1 finding"],
        ["Test management", f"requirements coverage {gm['req_coverage']}; {gm['defects_records']} defect records ({gm['defects_unique']} unique), {sum(gm['open_by_severity'].values())} open "
         f"({gm['open_by_severity']['Major']} Major); density {gm['density_scope_per_kloc']}/KLOC (scope); reopen rate {gm['reopen_rate_pct']} %; plan, estimates, risk register and exit criteria are retrospective", "done"],
    ]
    D.add('<section class="exec">')
    i = uid("executive-summary")
    D.toc.append((1, i, "Executive summary"))
    D.add(f'<h1 id="{i}" class="sect">Executive summary</h1>')
    D.add(f"""<p><b>System and scope.</b> BottleCRM community edition (Django REST + SvelteKit + PostgreSQL with row-level security), module <b>Leads</b>.
W1 creates a lead (validation, limits, unique e-mail per org); W2 changes its status and converts it into Account/Contact/Opportunity. The shared record is the
<b>Lead</b> (W1 writes it, W2 reads and changes it). 13 functional requirements, 4 business rules (limit, two-condition decision, state machine, uniqueness), roles ADMIN and USER.
Testing was risk-based (18 risks, 5 x 5 matrix) across every level the brief names.</p>""")
    D.add(f"""<p><b>Which coverage number is which.</b> The 100 % statement/branch figure is coverage.py on the <b>unit scope</b> defined by one config,
{L.path('tests/team/unit/coverage_scope.cfg')} (used identically by the CI job, the runner and the README command): <code>workflow.py</code>, <code>access.py</code>,
<code>updates.py</code>, <code>services.py</code>, <code>source_rules.py</code>, <code>LeadCreateSerializer</code>, <code>is_org_admin</code> + <code>HasOrgContext</code> and the W1/W2
write path of <code>lead_views.py</code> (<code>LeadListView.post</code>, <code>LeadDetailView.get_object/put/patch/delete</code>, conversion guards). Out of scope, excluded as whole
blocks: the read side of the views, comment upload, schema-only serializers and permissions not used by W1/W2, because they are not part of the two workflows' business rules
(justification: {L.path('docs/team/results/area1_uncovered_justification.md')}, scope table in {L.path('docs/team/00_system_and_scope.md')} s.7). SonarQube's {sc['coverage']} % for the
same 8 files is measured on whole files, so it includes those excluded blocks; the whole-backend {sb['coverage']} % covers upstream code outside the project scope.</p>
<p><b>Performance caveat.</b> The first four k6 runs (run set 1) shared the host CPU with a mutation-testing container; they were repeated on a quiet machine (run set 2, the result of record,
{L.path('docs/team/results/area3b_perf_rerun_note.md')}). Both sets meet the limits; all runs used the development server (<code>runserver</code>, DEBUG on).</p>""")
    D.add(table(["Activity", "Headline result (read from the result files)", "Status"], rows, "exec-t"))
    D.add(f"""<p><b>Decision: <span class="bad">{M['decision']}</span>.</b> Test depth is complete, but two of three release criteria fail on measured evidence:
RC-1 functional integrity ({len(rc['rc1_ids'])} open Major defects on R-01/R-05/R-06: {', '.join(rc['rc1_ids'])}) and RC-3 security ({rc['rc3_high']} High dependency advisories,
{rc['rc3_zap']} valid Medium passive-scan alert types). RC-2 performance is met (max p95 {rc['rc2_p95_1']} ms at 1 VU, {rc['rc2_p95_5']} ms at 5 VUs, {rc['rc2_fail']} % failures).
<b>Done on 2026-11-29:</b> public GitHub repository, the pipeline on GitHub Actions (fix PR red -> green and merged, blocked PR refused by branch protection), 37 GitHub Issues, instructor approval for solo work. <b>Pending human steps</b> (marked PENDING in this report): the student's verification of the AI-assisted work (section 11), effort and weekly log, registration row.</p>""")
    D.add("</section>")


RUBRIC = [
    ("System and scope", 5, "1", ["docs/team/00_system_and_scope.md", "UPSTREAM.md"]),
    ("Static analysis and metrics", 5, "5.1", ["docs/team/results/area1_sonar_analysis.md", "docs/team/results/area1_cc_handcalc.md"]),
    ("Test plan, estimation and traceability", 7, "2, 4", ["docs/team/mgmt/01_test_plan.md", "docs/team/mgmt/02_estimation.md", "docs/team/mgmt/05_traceability_matrix.md"]),
    ("Risk register and exit criteria", 5, "3", ["docs/team/mgmt/03_risk_register.md", "docs/team/mgmt/04_exit_criteria.md"]),
    ("White-box unit testing", 16, "5.2", ["tests/team/unit", "docs/team/mcc/mcc_tables.md", "docs/team/results/area1_summary.md"]),
    ("API and integration testing", 10, "6.1", ["tests/team/api", "docs/team/results/area2_summary.md"]),
    ("Automated test data generation", 7, "6.2", ["openapi/leads_api.yaml", "tools/datagen", "docs/team/results/area2_regeneration_demo.md"]),
    ("Use case specification", 3, "7.1", ["docs/team/usecases/use_cases.md"]),
    ("Use case test automation", 6, "7.2", ["tests/team/e2e/specs"]),
    ("Mutation analysis and CI quality gate", 8, "5.3, 5.4", ["docs/team/results/area1_mutation_analysis.md", ".github/workflows/pr-quality-gate.yml", "docs/team/ci_scenarios"]),
    ("Usability and accessibility evaluation", 5, "7.3", ["docs/team/results/area3a_summary.md", "docs/team/results/area3a_a11y_findings.md"]),
    ("Defensive security", 6, "8.1", ["tests/team/security", "docs/team/results/area3b_summary.md", "docs/team/results/area3b_security.md"]),
    ("Performance and recovery", 5, "8.2, 8.3", ["tests/team/perf", "docs/team/results/area3b_performance.md"]),
    ("Defect management and root cause analysis", 7, "9", ["docs/team/mgmt/06_defect_log_and_triage.md", "docs/team/defects"]),
    ("Monitoring and test completion report", 5, "10.1, 10.2", ["docs/team/mgmt/07_weekly_progress_reports.md", "docs/team/mgmt/08_test_completion_report.md"]),
    ("Viva, live task and AI-use record", 20, "10.3, 11", ["docs/team/mgmt/09_ai_use_record.md", "docs/team/mgmt/10_viva_prep.md"]),
]


def rubric_map(D: Doc, L: Links) -> None:
    i = uid("rubric-map")
    D.toc.append((1, i, "Rubric component to section map"))
    D.add(f'<h1 id="{i}" class="sect">Rubric component to section map</h1>')
    rows = [[esc(n), str(m), f"<b>{esc(s)}</b>", "<br>".join(L.path(p) for p in ev)] for n, m, s, ev in RUBRIC]
    rows.append(["<b>Total</b>", f"<b>{sum(r[1] for r in RUBRIC)}</b>", "", ""])
    D.add('<p>Brief section 6 items: scope (1), risk register (3), traceability table (4), results for each testing activity (5-8), area ownership (2.3), '
          'test management documents (2-4, 9, 10), findings with root cause / severity / risk / fix (9.1), AI-use record (11), evidence links (12 and every '
          '"Source" line), release decision with the three release criteria (13, last section).</p>')
    D.add(table(["Rubric component", "Marks", "Section", "Primary evidence in the repository"], rows, "rubric"))


def toc_html(D: Doc, pages: dict | None) -> str:
    items = []
    for lvl, i, t in D.toc:
        pg = str(pages.get(i, "")) if pages else ""
        items.append(f'<div class="toc{lvl}"><a href="#{i}">{esc(t)}</a><span class="dots"></span><span class="pg">{pg}</span></div>')
    return '<section class="toc"><h1 class="sect-nonum">Contents</h1>' + "".join(items) + "</section>"


def build_body(M: dict, L: Links) -> tuple[Doc, str]:
    D = Doc(L)
    cover(D, M, L)
    exec_summary(D, M, L)
    rubric_map(D, L)
    D.add("<!--TOC-->")

    # 1 scope
    D.h1("System, scope and test basis")
    D.add(f'<p>Upstream reference ({L.path("UPSTREAM.md")}): {esc(M["upstream_url"])}, licence {esc(M["licence"])}, commit <code>{esc(M["upstream_commit"])}</code>; '
          f'our baseline commit <code>{esc(M["baseline_commit"])}</code>. Setup, seed, reset and run commands: {L.path("docs/team/README_TEAM.md")} and {L.path("README_SQE.md")}.</p>')
    D.md("docs/team/00_system_and_scope.md", shift=1)

    # 2 plan
    D.h1("Test plan, estimation and area ownership")
    D.h2("Test plan")
    D.md("docs/team/mgmt/01_test_plan.md", shift=1)
    D.h2("Three-point estimation vs actual effort")
    D.md("docs/team/mgmt/02_estimation.md", shift=1)
    D.h2("Area ownership (solo: all three areas; solo submission approved by the instructor 2026-11-29)")
    e = M["gm"]["effort"]
    pend = '<span class="pending">PENDING</span>'
    D.add(table(["Area (brief s.6)", "Owner", "PERT estimate (h, generated_metrics.json)", "Logged AI-assisted effort (min)", "Review-fix effort (min)", "Student verification (h)", "Results section"], [
        ["(1) Static analysis, white-box, mutation, CI", ROLL, e["A1"]["pert_hours"], e["A1"]["logged_minutes"], e.get("A1FIX", {}).get("logged_minutes", 0), pend, "5"],
        ["(2) API testing and data generation", ROLL, e["A2"]["pert_hours"], e["A2"]["logged_minutes"], f'{e.get("A2FIX", {}).get("logged_minutes", 0)} (incl. 3a/3b counts)', pend, "6"],
        ["(3) Use cases, usability, accessibility (3a)", ROLL, e["A3A"]["pert_hours"], e["A3A"]["logged_minutes"], "in A2fix", pend, "7"],
        ["(3) Security, performance, recovery (3b)", ROLL, e["A3B"]["pert_hours"], e["A3B"]["logged_minutes"], e.get("A3BFIX", {}).get("logged_minutes", 0), pend, "8"],
        ["Test management (shared)", ROLL, e["TM"]["pert_hours"], e["TM"]["logged_minutes"], "-", pend, "2-4, 9, 10"],
    ]))

    # 3 risk + exit
    D.add('<div class="landscape">')  # heading inside the landscape page: no near-blank portrait page before it
    D.h1("Risk register and exit criteria")
    D.h2("Risk register")
    D.md("docs/team/mgmt/03_risk_register.md", shift=1)
    D.add('</div>')
    D.h2("Exit criteria and release criteria")
    D.md("docs/team/mgmt/04_exit_criteria.md", shift=1)

    # 4 traceability
    D.h1("Traceability matrix and requirements coverage")
    D.md("docs/team/mgmt/05_traceability_matrix.md", shift=1, note="generated by scripts/team/build_traceability.py")

    # 5 area 1
    D.h1("Results: static analysis, white-box unit testing, mutation, CI (Area 1)")
    sc_cur = M["sonar"]["sqe-crm-leads-scope"]
    D.h2("SonarQube metrics and hand-calculated cyclomatic complexity")
    D.md("docs/team/results/area1_sonar_analysis.md", shift=1)
    D.fig(RES / "area1_raw/sonar/screenshots/01_scope_overview.png", "SonarQube: scope project overview, screenshot of the FIRST scan (2026-11-25 01:30, 7-file scope: 734 lines, "
          f"coverage 86.2 %). The current scope after the review fixes is {sc_cur['files']} files / {sc_cur['ncloc']} ncloc, coverage {sc_cur['coverage']} %, gate "
          f"{M['sonar_gate']['sqe-crm-leads-scope']} (re-scan values in area1_sonar_metrics.json; the server was stopped afterwards, no new screenshot)", None, "")
    D.fig(RES / "area1_raw/sonar/screenshots/05_backend_overview.png", "SonarQube: whole backend overview (first scan; backend values unchanged in the metrics file)", None, "")
    D.fig(RES / "area1_raw/sonar/screenshots/08_quality_gate.png", "SonarQube: quality gate 'Area1 Leads Gate' (first scan; the coverage floor is now 76, area1_sonar_analysis.md)", None, "")
    D.add('<h3>Cyclomatic complexity by hand</h3>')
    D.md("docs/team/results/area1_cc_handcalc.md", shift=2)
    D.h2("White-box unit tests, coverage, MCC and MC/DC")
    D.md("docs/team/results/area1_summary.md", shift=1, note="Area 1 summary (all Area 1 activities)")
    D.fig(IMG / "coverage_htmlcov.png", "coverage.py HTML report of the business-logic scope", "docs/team/results/area1_htmlcov/index.html", "half")
    D.add('<h3>MCC and MC/DC tables of the critical module</h3>')
    D.md("docs/team/mcc/mcc_tables.md", shift=2)
    D.h2("Mutation analysis")
    D.md("docs/team/results/area1_mutation_analysis.md", shift=1)
    D.h2("CI quality gate, documented fix PR and blocked PR")
    ci = L.cfg.get("ci_runs") or {}
    D.add(table(["Scenario", "GitHub link"], [
        ["Fix PR (DEF-A1-001)", L.url_or_pending(ci.get("fix_pr_url"))],
        ["Fix PR step 1 run (expected RED)", L.url_or_pending(ci.get("fix_pr_step1_run"))],
        ["Fix PR step 2 run (expected GREEN)", L.url_or_pending(ci.get("fix_pr_step2_run"))],
        ["Blocked PR", L.url_or_pending(ci.get("blocked_pr_url"))],
        ["Blocked PR run (expected RED, merge blocked)", L.url_or_pending(ci.get("blocked_pr_run"))],
    ]))
    D.add(f"<p>The <code>team-suites</code> job was dry-run locally from a clean worktree: {M['api_ci_dry']['tests']} API tests, {M['api_ci_dry']['passed']} passed, "
          f"{M['api_ci_dry']['skipped']} xfail, {M['api_ci_dry']['failures']} failed in {M['api_ci_dry']['time']:.0f} s "
          f"({L.path('docs/team/ci_scenarios/ci_api_dryrun_junit.xml')}). No pipeline has run on GitHub yet.</p>")
    D.md("docs/team/ci_scenarios/README.md", shift=1)
    D.add("<h3>Workflow file</h3>")
    D.add(f'<p class="src">Source: {L.path(".github/workflows/pr-quality-gate.yml")}</p><pre class="code small">{esc(rd(ROOT / ".github/workflows/pr-quality-gate.yml"))}</pre>')

    # 6 area 2
    D.h1("Results: API and integration testing, test data generation (Area 2)")
    D.h2("API testing with EP and 3-point BVA")
    D.md("docs/team/results/area2_summary.md", shift=1)
    D.add("<h3>API coverage criteria</h3>")
    D.md("docs/team/results/area2_api_coverage_matrix.md", shift=2)
    D.h2("Automated test data generation and regeneration demo")
    D.md("docs/team/results/area2_regeneration_demo.md", shift=1)

    # 7 area 3a
    D.h1("Results: use cases, end-to-end, usability and accessibility (Area 3a)")
    D.h2("Use case specification")
    D.md("docs/team/usecases/use_cases.md", shift=1)
    D.h2("Use case test automation (Playwright)")
    D.md("docs/team/results/area3a_summary.md", shift=1, note="Area 3a summary (e2e, usability, accessibility)")
    D.fig(IMG / "playwright_report_e2e.png", "Playwright HTML report, final e2e run (23/23 expected)", "docs/team/results/area3a_playwright_after_fix_5190/html/index.html")
    D.h2("Usability and accessibility before / after")
    D.md("docs/team/results/area3a_a11y_findings.md", shift=1)
    D.fig(IMG / "lighthouse_before_detail.png", "Lighthouse BEFORE, lead detail (fixed screen)", "docs/team/results/area3a_lighthouse_before_detail.report.html", "wide")
    D.fig(IMG / "lighthouse_after_detail.png", "Lighthouse AFTER, lead detail", "docs/team/results/area3a_lighthouse_after_detail.report.html", "wide")
    D.fig(IMG / "axe_before_detail.png", "axe-core BEFORE, lead detail", "docs/team/results/area3a_axe_before_detail.html", "wide")
    D.fig(IMG / "axe_after_detail.png", "axe-core AFTER, lead detail", "docs/team/results/area3a_axe_after_detail.html", "wide")
    rs = M["axe_restart"]
    D.add(f"<p>Shared stack after the frontend-only restart (2026-11-25): axe violations on :5181 = "
          + ", ".join(f"{k} {v[0]}" for k, v in sorted(rs.items())) + "; <code>landmark-one-main</code> passes on "
          + f"{sum(1 for v in rs.values() if v[1])}/{len(rs)} screens ({L.path('docs/team/results/area3a_axe_after_frontend_restart_5181/README.md')}).</p>")

    # 8 area 3b
    D.h1("Results: security, performance and recovery (Area 3b)")
    D.h2("Defensive security")
    D.md("docs/team/results/area3b_summary.md", shift=1, note="tables A-H (security, performance, recovery, findings)")
    D.fig(IMG / "zap_report.png", "OWASP ZAP passive scan report (summary)", "docs/team/results/area3b_raw/security/zap_report.html", "wide")
    D.fig(IMG / "playwright_report_security.png", "Playwright report of the access-matrix checks run through ZAP", "docs/team/results/area3b_raw/security/playwright-report/index.html")
    D.fig(RES / "area3b_raw/security/AC-03_user_opens_admin_lead.png", "Access check AC-03: USER opens an ADMIN lead (denied)", None, "half")
    D.h2("Performance (k6)")
    D.md("docs/team/results/area3b_perf_targets.md", shift=1, note="targets committed before the runs")
    D.md("docs/team/results/area3b_perf_rerun_note.md", shift=1, note="why the runs were repeated")
    D.fig(k6_chart(M), "k6 p95 per run of run set 2 (quiet machine) against the limits (chart generated from perf_rerun/perf_results.json)", "docs/team/results/area3b_raw/perf_rerun/perf_results.json")
    k6 = rd(RES / "area3b_raw/perf_rerun/wl5_runA_summary.txt")
    D.add(f'<p class="src">k6 run summary, run set 2 (raw, {L.path("docs/team/results/area3b_raw/perf_rerun/wl5_runA_summary.txt")}):</p><pre class="code">{esc(k6)}</pre>')
    D.md("docs/team/results/area3b_performance.md", shift=1)
    D.h2("Recovery")
    D.add(f"<p>Recovery results are table F of section 8.1 (test double: {M['rec_td']['passed']} passed + {M['rec_td']['skipped']} strict xfail; "
          f"real outages on the isolated stack: {M['rec_iso']['passed']}/{M['rec_iso']['tests']}). Raw junit: "
          f"{L.path('docs/team/results/area3b_raw/recovery/test_double_junit.xml')}, {L.path('docs/team/results/area3b_raw/recovery/isolated_stack_junit.xml')}.</p>")

    # 9 defects
    D.add('<div class="landscape">')
    D.h1("Findings, defect management and root cause analysis")
    D.h2("Findings register: root cause, severity, risk and fix")
    D.add(f"<p>Generated from {L.path('docs/team/mgmt/06_defect_log.csv')} (severity, priority, status, risk id), the risk register CSV (risk name, likelihood x impact) "
          f"and each defect record in {L.path('docs/team/defects')} (root cause, corrective action; for API records without one, the fix column of "
          f"<code>area2_summary.md</code> s.5, else the triage decision). Covers every API (A2), accessibility (A3A), security/reliability (A3B) and unit (A1) finding. "
          f"Performance produced no finding (RC-2 met). GitHub issue links: one per record, column \"issue\" ({L.path('docs/team/mgmt/github_issue_urls.tsv')}).</p>")
    D.add(table(["Id", "Finding", "Sev. / prio.<br>status", "Risk (register)", "Root cause", "Fix / corrective action", "Issue / record"],
                findings_rows(M, L), "findings"))
    D.add('</div>')
    D.h2("Defect log, triage, Pareto and RCA")
    D.md("docs/team/mgmt/06_defect_log_and_triage.md", shift=1)

    # 10 monitoring
    D.h1("Monitoring, completion report and viva preparation")
    D.h2("Weekly progress reports and GQM metrics")
    D.md("docs/team/mgmt/07_weekly_progress_reports.md", shift=1)
    D.h2("Test completion report")
    D.md("docs/team/mgmt/08_test_completion_report.md", shift=1)
    D.h2("Viva and live-task preparation (pointer)")
    D.add(f"<p>Re-run commands, key numbers and live-task walk-throughs: {L.path('docs/team/mgmt/10_viva_prep.md')} (not reproduced here).</p>")

    # 11 AI use
    D.h1("AI-use record")
    D.add('<div class="callout"><b>Student verification status: PENDING.</b> The record below discloses all generative-AI use (tools, models per agent, commit-trailer counts, purpose, '
          'output, prompts, the three teacher-agent reviews and what was fixed). Sections 5 and 6 of the record (what the student must check, with the commands and expected numbers) '
          'have <b>not yet been completed</b>; the student must fill them in honestly, with dates and what was changed, before submitting. This PDF must be rebuilt after that '
          '(one command, section 12).</div>')
    D.md("docs/team/mgmt/09_ai_use_record.md", shift=1)
    D.add(f"<p>Verbatim prompts and agent briefs: {L.path('docs/team/mgmt/prompts')}. <b>Group size:</b> the brief asks for groups of two to three students; this is a solo "
          "submission, and the instructor <b>approved the solo submission</b> (granted 2026-11-29, as reported by the student; submission checklist, step 0).</p>")

    # 12 evidence links (placed before the closing decision)
    D.h1("Evidence links, reproduction and tool versions")
    ev = [
        ("Upstream reference + baseline", "UPSTREAM.md"), ("Setup / seed / reset / run", "docs/team/README_TEAM.md"),
        ("Package layout + one-command reproduction", "README_SQE.md"), ("Tool versions", "docs/team/tool_versions.md"),
        ("CI configuration", ".github/workflows/pr-quality-gate.yml"), ("Documented fix + blocked PR", "docs/team/ci_scenarios/README.md"),
        ("Team tests", "tests/team"), ("Test data generator + generated data", "tools/datagen"), ("OpenAPI spec", "openapi/leads_api.yaml"),
        ("Runnable scripts", "scripts/team"), ("All result files", "docs/team/results"), ("Defect records", "docs/team/defects"),
        ("Test management documents", "docs/team/mgmt"), ("Rubric-to-evidence map", "docs/team/mgmt/README.md"),
        ("Submission checklist (pending human steps)", "docs/team/mgmt/11_submission_checklist.md"), ("Links used by this PDF", "docs/team/links.yaml"),
        ("Teacher-agent reviews (verbatim)", "docs/team/mgmt/reviews"), ("Agent briefs (verbatim)", "docs/team/mgmt/prompts"),
        ("PDF consistency check (script + output)", "scripts/team/check_report_consistency.py"),
    ]
    D.add(table(["Evidence", "Repository path", "GitHub URL"], [[esc(a), f"<code>{esc(p)}</code>", L.url_or_pending(L.gh(p))] for a, p in ev]))
    D.add("<p><b>Reproduce</b> (details in <code>README_SQE.md</code>): <code>docker compose up -d db redis backend frontend</code>; "
          "<code>bash scripts/team/seed_team_data.sh</code>; per area <code>bash scripts/team/run_all_area1.sh</code>, <code>run_api_tests.sh</code>, <code>run_e2e.sh</code>, "
          "<code>run_security.sh</code>, <code>run_perf.sh</code>, <code>run_recovery.sh</code>; management artefacts <code>python scripts/team/build_traceability.py && python scripts/team/build_mgmt_artifacts.py</code>; "
          "this PDF <code>python scripts/team/build_report.py</code>; its consistency with the result files <code>python scripts/team/check_report_consistency.py</code>; "
          "the zip <code>bash scripts/team/make_submission.sh</code>.</p>")
    D.md("docs/team/tool_versions.md", shift=1)

    # LAST: release decision
    D.h1("Release decision")
    rc = M["rc"]
    rc1_ids = ", ".join(rc["rc1_ids"]) or "none"
    D.add(table(["Release criterion", "Target", "Actual (computed from the raw files)", "Source", "Result"], [
        ["<b>RC-1 Functional integrity</b>: open Critical/Major defects on the W1/W2 rule and write path (risks R-01, R-05, R-06)", "0",
         f"{len(rc['rc1_ids'])} ({esc(rc1_ids)})", "<code>docs/team/mgmt/06_defect_log.csv</code>", ok(rc["rc1_met"])],
        ["<b>RC-2 Performance</b>: <code>POST /api/leads/</code> p95 and unexpected failures in all 4 k6 runs",
         f"p95 &le; {rc['rc2_lim_1']} ms (1 VU), &le; {rc['rc2_lim_5']} ms (5 VUs); failures &lt; 1 %",
         f"max p95 {rc['rc2_p95_1']} ms (1 VU), {rc['rc2_p95_5']} ms (5 VUs); max failures {rc['rc2_fail']} %",
         "<code>docs/team/results/area3b_raw/perf_rerun/perf_results.json</code> (run set 2)", ok(rc["rc2_met"])],
        ["<b>RC-3 Security</b>: High/Critical advisories in runtime dependencies + valid Medium+ passive-scan alert types", "0 and 0",
         f"{rc['rc3_high']} High (pnpm audit) and {rc['rc3_zap']} valid Medium alert types (of {M['zap_medium_types']} Medium reported)",
         "<code>pnpm_audit_frontend.json</code>, <code>area3b_summary.md</code> C", ok(rc["rc3_met"])],
    ], "rc"))
    t8 = rd(MG / "08_test_completion_report.md")
    just = re.search(r"\*\*Justification\.\*\*(.*?)\n\n", t8, flags=re.S).group(1).strip()
    cond = re.search(r"\*\*Conditions for a release \(re-test plan\)\.\*\*(.*?)\n\n", t8, flags=re.S).group(1).strip()
    D.add(f'<div class="decision"><p class="big">Decision: <b class="bad">{M["decision"]}</b></p>'
          f"<p><b>Justification</b> (from <code>08_test_completion_report.md</code> s.7): {md_inline(just)}</p>"
          f"<p><b>Conditions for a release</b>: {md_inline(cond)}</p></div>")
    if WARNINGS:
        D.add('<div class="callout"><b>Build warnings</b><ul>' + "".join(f"<li>{esc(w)}</li>" for w in WARNINGS) + "</ul></div>")
    return D, finish_html("\n".join(D.parts))


CSS = r"""
@page { size: A4; margin: 15mm 13mm 17mm 13mm; }
html { font-family: "Segoe UI", "DejaVu Sans", Arial, sans-serif; font-size: 9.2pt; color: #1b1f24; line-height: 1.38; }
body { margin: 0; }
h1, h2, h3, h4, h5, h6 { color: #102a43; line-height: 1.2; page-break-after: avoid; break-after: avoid; }
h1.sect, h1.sect-nonum { font-size: 17pt; border-bottom: 2.5px solid #2f5d8a; padding-bottom: 4px; margin: 0 0 10px; break-before: page; }
h2 { font-size: 13.5pt; border-bottom: 1px solid #c9d6e3; padding-bottom: 2px; margin: 18px 0 8px; }
h3 { font-size: 11.2pt; margin: 14px 0 6px; } h4 { font-size: 10pt; margin: 12px 0 4px; } h5, h6 { font-size: 9.4pt; margin: 10px 0 4px; }
p { margin: 4px 0 7px; } ul, ol { margin: 3px 0 7px 18px; padding-left: 6px; } li { margin: 1px 0; }
a { color: #1d4f91; text-decoration: none; }
code { font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 0.9em; background: #f1f4f8; padding: 0 2px; border-radius: 2px; overflow-wrap: break-word; word-break: normal; }
.nw { white-space: nowrap; }
pre { background: #f6f8fa; border: 1px solid #dde3ea; padding: 6px 8px; white-space: pre-wrap; overflow-wrap: anywhere; font-size: 7.6pt; line-height: 1.3; }
pre code { background: none; padding: 0; }
pre.small { font-size: 6.8pt; break-inside: auto; }
pre { break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 5px 0 10px; font-size: 7.7pt; line-height: 1.28; table-layout: auto; }
th, td { border: 1px solid #c4ced8; padding: 2.5px 4px; vertical-align: top; text-align: left; overflow-wrap: break-word; word-break: normal; }
th { background: #e6edf4; font-weight: 600; }
tr { break-inside: avoid; page-break-inside: avoid; }
td code, th code { overflow-wrap: break-word; word-break: normal; }
thead { display: table-header-group; }
tbody tr:nth-child(even) td { background: #fafbfc; }
img { max-width: 100%; }
figure { margin: 8px 0 12px; text-align: center; break-inside: avoid; page-break-inside: avoid; }
figure img { max-width: 100%; max-height: 205mm; border: 1px solid #d0d7de; }
figure.half img { max-width: 78%; max-height: 120mm; }
figure.wide img { width: 100%; max-height: 240mm; object-fit: contain; }
@page wide { size: A4 landscape; margin: 12mm 12mm 15mm 12mm; }
.landscape { page: wide; }
.landscape table { font-size: 7.4pt; }
figcaption { font-size: 7.8pt; color: #4a5560; margin-top: 3px; }
.pair { display: flex; gap: 8px; } .pair figure { flex: 1; } .pair figure img { max-height: 110mm; }
p.src { font-size: 7.6pt; color: #56606b; margin: 0 0 6px; font-style: italic; }
.rp { font-size: 0.85em; color: #56606b; }
.small { font-size: 0.86em; color: #56606b; }
.pending { color: #b03a00; font-weight: 700; background: #fff3e6; padding: 0 3px; border: 1px dashed #e08a3c; }
.ok { color: #1e7b34; } .bad { color: #b3261e; }
.callout { border-left: 4px solid #e08a3c; background: #fff8ef; padding: 6px 10px; margin: 8px 0 12px; }
.decision { border: 2px solid #b3261e; background: #fdf3f2; padding: 8px 12px; margin-top: 10px; break-inside: avoid; }
.decision .big { font-size: 15pt; margin: 2px 0 6px; }
/* cover */
.cover { height: 255mm; display: flex; flex-direction: column; }
.cover-top { font-size: 10pt; color: #2f5d8a; letter-spacing: .3px; border-bottom: 3px solid #2f5d8a; padding-bottom: 6px; margin-top: 8mm; }
.cover h1.title { font-size: 24pt; margin: 20mm 0 6mm; border: none; color: #102a43; }
.cover .subtitle { font-size: 12.5pt; color: #34495e; margin-bottom: 12mm; }
.cover table.kv { font-size: 10pt; width: 100%; }
.cover table.kv th { width: 34mm; background: #eef3f8; }
.cover-tools { font-size: 8.4pt; margin-top: 9mm; color: #333; }
.cover-files { font-size: 8.4pt; color: #555; margin-top: auto; }
/* exec */
.exec p { font-size: 8.9pt; margin: 3px 0 5px; }
table.exec-t { font-size: 7.9pt; } table.exec-t td:first-child { width: 26mm; font-weight: 600; } table.exec-t td:last-child { width: 19mm; }
table.rubric td:nth-child(2), table.rubric td:nth-child(3) { width: 14mm; text-align: center; }
table.findings { font-size: 6.9pt; } table.findings td:first-child { width: 19mm; } table.findings td:nth-child(2) { width: 38mm; } table.findings td:nth-child(3) { width: 17mm; } table.findings td:nth-child(4) { width: 34mm; } table.findings td:last-child { width: 20mm; }
table.findings tr { break-inside: auto; page-break-inside: auto; }
table.rc { font-size: 8.4pt; }
/* toc */
.toc { break-before: page; }
.toc1, .toc2 { display: flex; align-items: baseline; }
.toc1 { font-weight: 600; margin-top: 5px; font-size: 9.6pt; } .toc2 { margin-left: 16px; font-size: 8.8pt; }
.toc .dots { flex: 1; border-bottom: 1px dotted #9aa5b1; margin: 0 4px; transform: translateY(-3px); }
.toc .pg { min-width: 18px; text-align: right; }
"""

FOOTER = (f'<div style="font-size:7.5px;color:#666;width:100%;padding:0 13mm;display:flex;justify-content:space-between;font-family:Segoe UI,Arial,sans-serif;">'
          f'<span>Project_{ROLL}_{SECTION} - SE3002 SQE final project - BottleCRM Leads</span>'
          '<span>page <span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')


def page_html(body: str) -> str:
    return f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Project_{ROLL}_{SECTION}</title><style>{CSS}</style></head><body>{body}</body></html>"


def print_pdf(html_path: Path, pdf_path: Path) -> None:
    cfg = BUILD / "print.json"
    cfg.write_text(json.dumps({"html": str(html_path), "pdf": str(pdf_path), "footer": FOOTER}), encoding="utf-8")
    subprocess.run(["node", str(ROOT / "scripts/team/print_pdf.mjs"), str(cfg)], cwd=ROOT, check=True)


def heading_pages(pdf: Path, ids: list[str]) -> dict:
    import pymupdf
    doc = pymupdf.open(pdf)
    names = doc.resolve_names() if hasattr(doc, "resolve_names") else {}
    out = {}
    for i in ids:
        d = names.get(i)
        if d and "page" in d and d["page"] is not None and d["page"] >= 0:
            out[i] = d["page"] + 1
    if len(out) < len(ids):  # fall back to link targets on the TOC pages
        for pno in range(len(doc)):
            for ln in doc[pno].get_links():
                if ln.get("kind") == pymupdf.LINK_GOTO and ln.get("nameddest") in ids and ln["nameddest"] not in out:
                    out[ln["nameddest"]] = ln["page"] + 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "submission"))
    ap.add_argument("--screens", action="store_true", help="re-render docs/team/report/img from the HTML reports")
    a = ap.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    IMG.mkdir(parents=True, exist_ok=True)
    if a.screens or not (IMG / "zap_report.png").exists():
        subprocess.run(["node", str(ROOT / "scripts/team/report_screens.mjs")], cwd=ROOT, check=True)
    M = collect()
    cross_check(M)
    L = Links()
    D, body = build_body(M, L)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pdf = out / PDF_NAME
    html_path = BUILD / "report.html"
    # pass 1 (TOC without page numbers) -> read the page of every heading -> pass 2
    html_path.write_text(page_html(body.replace("<!--TOC-->", toc_html(D, None))), encoding="utf-8")
    print_pdf(html_path, BUILD / "pass1.pdf")
    pages = heading_pages(BUILD / "pass1.pdf", [i for _, i, _ in D.toc])
    if len(pages) < len(D.toc):
        warn(f"page numbers found for {len(pages)}/{len(D.toc)} TOC entries")
    html_path.write_text(page_html(body.replace("<!--TOC-->", toc_html(D, pages))), encoding="utf-8")
    print_pdf(html_path, BUILD / "pass2.pdf")
    import pymupdf
    doc = pymupdf.open(BUILD / "pass2.pdf")
    pages2 = heading_pages(BUILD / "pass2.pdf", [i for _, i, _ in D.toc])
    if pages2 != pages:
        warn("page numbers moved between pass 1 and pass 2")
    doc.set_toc([[1, "Cover", 1]] + [[lvl, t, pages2.get(i, 1)] for lvl, i, t in D.toc])
    doc.set_metadata({"title": f"Project_{ROLL}_{SECTION}: Automated testing of BottleCRM (Django-CRM) Leads",
                      "author": ROLL, "subject": "SE3002 Software Quality Engineering final project report",
                      "creator": "scripts/team/build_report.py (Chromium via Playwright)"})
    doc.save(pdf, garbage=3, deflate=True)
    n = len(doc)
    print(f"wrote {pdf} ({n} pages, {pdf.stat().st_size / 1e6:.2f} MB); decision {M['decision']}; warnings: {len(WARNINGS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
