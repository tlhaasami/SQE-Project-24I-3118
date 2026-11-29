#!/usr/bin/env python3
"""Test-management artefacts generated from the committed evidence.

Reads   docs/team/defects/DEF-*.md, docs/team/effort_log.csv,
        docs/team/mgmt/02_estimates.csv, docs/team/mgmt/03_risk_register.csv,
        docs/team/results/area1_sonar_metrics.json, area1_raw/sonar/measures_tree_sqe-crm-backend.json,
        docs/team/mgmt/05_traceability_matrix.csv (run build_traceability.py first)
Writes  docs/team/mgmt/06_defect_log.csv            consolidated defect log
        docs/team/mgmt/github_issues.json / .csv     import data for scripts/team/create_github_issues.sh
        docs/team/mgmt/generated_metrics.json        every number quoted in the mgmt documents
        docs/team/mgmt/img/pareto_defects.png        Pareto chart (counts + cumulative %)
        docs/team/mgmt/img/risk_matrix.png           5x5 matrix, inherent and residual
        docs/team/mgmt/img/fishbone_<DEF>.png        Ishikawa diagrams of 4 major defects

Usage (repo root):  python scripts/team/build_mgmt_artifacts.py
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TEAM = ROOT / "docs" / "team"
MGMT = TEAM / "mgmt"
IMG = MGMT / "img"
REQ_RE = re.compile(r"\b(FR|BR)-(\d{2})(?=[ab]?\b)")  # BR-02a / BR-02b count as BR-02

# chart chrome (dataviz reference palette, light mode)
SURFACE, INK, INK2, MUTED, GRID, BASE = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
BLUE = "#2a78d6"
LEVEL_COLOR = {"Low": "#0ca30c", "Medium": "#fab219", "High": "#ec835a", "Critical": "#d03b3b"}

# Normalised Pareto taxonomy (the areas used slightly different words; the
# original category stays in each record). Key = defect id.
CATEGORY = {
    "Input validation & error handling": ["DEF-A1-001", "DEF-A2-001", "DEF-A2-003", "DEF-A2-004", "DEF-A2-008",
                                          "DEF-A2-010", "DEF-A2-012", "DEF-A2-014"],
    "API consistency / HTTP semantics / messages": ["DEF-A2-002", "DEF-A2-005", "DEF-A2-006", "DEF-A2-009",
                                                    "DEF-A2-011", "DEF-A2-016", "DEF-A3B-005"],
    "Accessibility & usability (UI)": ["DEF-A3A-001", "DEF-A3A-002", "DEF-A3A-003", "DEF-A3A-004", "DEF-A3A-006"],
    "Security configuration & privacy": ["DEF-A2-017", "DEF-A3A-005", "DEF-A3B-001", "DEF-A3B-002", "DEF-A3B-003"],
    "Business rule / state / data mapping": ["DEF-A1-002", "DEF-A1-003", "DEF-A1-004", "DEF-A2-015", "DEF-A2-018"],
    "Transaction / data integrity": ["DEF-A3B-004", "DEF-A3B-006"],
    "Vulnerable dependency": ["DEF-A3B-007", "DEF-A3B-008"],
    "Documentation / spec mismatch": ["DEF-A2-007", "DEF-A2-013"],
    "Session management": ["DEF-A3B-009"],
}
CAT_OF = {d: c for c, ds in CATEGORY.items() for d in ds}
# Short GitHub label per Pareto category (labels: category:<slug>).
CATEGORY_LABEL = {
    "Input validation & error handling": "input-validation",
    "API consistency / HTTP semantics / messages": "api-consistency",
    "Accessibility & usability (UI)": "accessibility",
    "Security configuration & privacy": "security-config",
    "Business rule / state / data mapping": "business-rule",
    "Transaction / data integrity": "data-integrity",
    "Vulnerable dependency": "vulnerable-dependency",
    "Documentation / spec mismatch": "spec-mismatch",
    "Session management": "session-management",
}
assert set(CATEGORY_LABEL) == set(CATEGORY)

# Where the defect sits in code, for defect density (first-named file of each record's Component field).
# Unit / Sonar scope after the review fixes (tests/team/unit/coverage_scope.cfg, Sonar project
# sqe-crm-leads-scope, 8 files): workflow, access, updates, services, source_rules, serializer,
# common/permissions (is_org_admin + HasOrgContext) and the W1/W2 write path of lead_views.py.
# Before the review fixes the scope was 7 files / 734 ncloc with 9 defects (12.26 / KLOC).
IN_SCOPE = {"DEF-A1-001", "DEF-A1-002", "DEF-A1-003", "DEF-A1-004",       # updates, serializer, services, put
            "DEF-A2-002",                                                 # HasOrgContext (common/permissions.py)
            "DEF-A2-003", "DEF-A2-005", "DEF-A2-012", "DEF-A2-018",       # LeadListView.post / put / errors by hand
            "DEF-A2-004", "DEF-A2-009", "DEF-A2-011", "DEF-A2-014", "DEF-A2-015", "DEF-A2-016",
            "DEF-A3B-004", "DEF-A3B-006"}                                 # LeadListView.post (non-atomic create)
IN_LEADS_BACKEND = (IN_SCOPE - {"DEF-A2-002"}) | {"DEF-A2-008"}  # files under backend/leads/**


def level(score: int) -> str:
    return "Low" if score <= 4 else "Medium" if score <= 9 else "High" if score <= 15 else "Critical"


def first_word(value: str, words):
    hits = [(m.start(), w) for w in words for m in [re.search(rf"\b{w}\b", value, re.I)] if m]
    return min(hits)[1] if hits else (value.split()[0] if value else "")  # earliest word wins


def _plain(text: str) -> str:
    """Drop markdown emphasis markers and backticks, keep a literal '*' (e.g. 'Access-Control-Allow-Origin: *')."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    return text.replace("`", "").strip()


def parse_defects():
    out = []
    for f in sorted((TEAM / "defects").glob("DEF-*.md")):
        text = f.read_text(encoding="utf-8")
        title = text.splitlines()[0].split(":", 1)[1].strip()
        fields = {m.group(1).strip(): m.group(2).strip() for m in re.finditer(r"^\| ([^|]+?) \| (.+) \|$", text, re.M)}
        did = f.stem
        status_raw = fields.get("Status", "")
        status = ("Closed (duplicate)" if "Duplicate" in status_raw else
                  "Closed (won't fix)" if status_raw.startswith("Closed") else
                  "Fixed" if status_raw.startswith("Fixed") else "Open")
        reqs = sorted({f"{a}-{b}" for a, b in REQ_RE.findall(fields.get("Requirement / rule", "") + " " + fields.get("FR / BR", ""))})
        risk = re.search(r"R-\d{2}", fields.get("Linked risk", ""))
        out.append({
            "id": did, "title": _plain(title), "area": did.split("-")[1],
            "severity": first_word(fields.get("Severity", ""), ["Critical", "Major", "Minor", "Trivial"]),
            "priority": first_word(fields.get("Priority", ""), ["High", "Medium", "Low"]),
            "status": status, "status_detail": _plain(status_raw),
            "triage": _plain(fields.get("Triage decision", "")),
            "category": CAT_OF[did], "category_original": fields.get("Pareto category", ""),
            "risk": risk.group(0) if risk else "", "fr_br": " ".join(reqs),
            "evidence": f"docs/team/defects/{did}.md",
        })
    return out


def pareto(defects):
    unique = [d for d in defects if d["status"] != "Closed (duplicate)"]
    cnt = Counter(d["category"] for d in unique)
    rows, cum = [], 0
    for cat, n in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])):
        cum += n
        rows.append({"category": cat, "count": n, "pct": round(100 * n / len(unique), 1),
                     "cum_pct": round(100 * cum / len(unique), 1)})
    fig, ax = plt.subplots(figsize=(11, 5.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    x = range(len(rows))
    bars = ax.bar(x, [r["count"] for r in rows], color=BLUE, width=0.62, edgecolor=SURFACE, linewidth=2)
    for b, r in zip(bars, rows):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.15, f"{r['count']}\n{r['cum_pct']:.0f} % cum.",
                ha="center", va="bottom", fontsize=8.5, color=INK2)
    vital = next(i for i, r in enumerate(rows) if r["cum_pct"] >= 80)
    ax.axvline(vital + 0.5, color=MUTED, linestyle=(0, (3, 3)), linewidth=1)
    ax.text(vital + 0.55, max(r["count"] for r in rows) * 0.95, "80 % of defects reached\n(vital few on the left)",
            fontsize=8.5, color=INK2, va="top")
    ax.set_xticks(list(x))
    ax.set_xticklabels(["\n".join(_wrap(r["category"], 13)) for r in rows], fontsize=7.5, color=INK2)
    ax.set_ylabel("Defects (unique records)", color=INK2)
    ax.set_ylim(0, max(r["count"] for r in rows) * 1.25)
    ax.set_title(f"Pareto of defects by category ({len(unique)} unique records, duplicate DEF-A3A-005 excluded)",
                 color=INK, fontsize=11, loc="left")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(BASE)
    ax.spines["bottom"].set_color(BASE)
    ax.tick_params(colors=MUTED)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(IMG / "pareto_defects.png", dpi=150)
    plt.close(fig)
    return rows, len(unique)


def risk_matrix(risks):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.6), facecolor=SURFACE)
    for ax, (lk, ik, title) in zip(axes, [("likelihood", "impact", "Inherent risk (before testing)"),
                                         ("residual_likelihood", "residual_impact", "Residual risk (after testing)")]):
        ax.set_facecolor(SURFACE)
        for L in range(1, 6):
            for I in range(1, 6):
                ax.add_patch(plt.Rectangle((I - 0.5, L - 0.5), 1, 1, facecolor=LEVEL_COLOR[level(L * I)],
                                           alpha=0.35, edgecolor=SURFACE, linewidth=2))
                ax.text(I + 0.42, L - 0.42, str(L * I), fontsize=7, color=MUTED, ha="right", va="bottom")
        cells = defaultdict(list)
        for r in risks:
            cells[(int(r[lk]), int(r[ik]))].append(r["id"].replace("R-", ""))
        for (L, I), ids in cells.items():
            ax.text(I, L, "\n".join(", ".join(ids[i:i + 3]) for i in range(0, len(ids), 3)),
                    ha="center", va="center", fontsize=8.5, color=INK, fontweight="bold")
        ax.set_xlim(0.5, 5.5)
        ax.set_ylim(0.5, 5.5)
        ax.set_xticks(range(1, 6))
        ax.set_yticks(range(1, 6))
        ax.set_xlabel("Impact (1-5)", color=INK2)
        ax.set_ylabel("Likelihood (1-5)", color=INK2)
        ax.set_title(title, color=INK, fontsize=11, loc="left")
        ax.tick_params(colors=MUTED)
        for s in ax.spines.values():
            s.set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, alpha=0.35) for c in LEVEL_COLOR.values()]
    fig.legend(handles, ["Low 1-4", "Medium 5-9", "High 10-15", "Critical 16-25"], loc="lower center", ncol=4,
               frameon=False, fontsize=9, labelcolor=INK2)
    fig.text(0.01, 0.01, "Numbers in cells = risk ids R-xx (docs/team/mgmt/03_risk_register.csv)", fontsize=7.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(IMG / "risk_matrix.png", dpi=150)
    plt.close(fig)


FISHBONES = {
    "DEF-A1-001": ("PATCH is_converted='false' (form text) converts the lead", {
        "Method": ["flag parsed with bool(), not DRF BooleanField", "edit vs convert decided before validation"],
        "Machine / framework": ["DRF accepts form + multipart on the endpoint", "form values are always strings"],
        "Material / data": ["'false', 'False', '0' are truthy strings", "JSON clients send a real false"],
        "Measurement": ["upstream tests use JSON only", "no EP class for text booleans"],
        "People": ["assumption: only JSON / UI clients", "irreversible path not double-guarded"],
        "Environment / process": ["no review rule for irreversible actions", "no mutation testing upstream"]}),
    "DEF-A3B-004": ("Create lead not atomic: partial lead after mid-write failure", {
        "Method": ["autocommit on the non-converting path", "related writes after the INSERT, outside a transaction"],
        "Machine / framework": ["ATOMIC_REQUESTS off", "atomic() block ends before tags/assignees"],
        "Material / data": ["assignees / tags / contacts written separately", "e-mail .delay() not on_commit"],
        "Measurement": ["no failure-injection tests upstream", "only the conversion path was made atomic"],
        "People": ["fix applied to conversion only (docstring)", "retry refused as duplicate not foreseen"],
        "Environment / process": ["no 'one transaction per request' review rule", "DB/broker outages not rehearsed"]}),
    "DEF-A2-001": ("First+last name > 255 chars: 500, PATCH committed, lead undeletable", {
        "Method": ["per-field validation only", "no rule for derived values"],
        "Machine / framework": ["Postgres enforces varchar(255), SQLite does not", "post_save signal runs after validation"],
        "Material / data": ["derived activity name up to 511 chars", "Activity.entity_name max_length 255"],
        "Measurement": ["no combined-boundary BVA", "signals never tested at limits"],
        "People": ["truncation missing in get_entity_name only", "other callers truncate ([:255])"],
        "Environment / process": ["update path not atomic", "unit tests on SQLite hide the DB limit"]}),
    "DEF-A2-014": ("JSON array body gives HTTP 500 on POST/PATCH/PUT", {
        "Method": ["converts() reads request.data before validation", "no type guard on the body"],
        "Machine / framework": ["DRF parsers accept any JSON value", "'Expected a dictionary' only inside is_valid()"],
        "Material / data": ["array / non-object bodies", "decorator assumes a mapping"],
        "Measurement": ["no malformed-shape negative tests upstream", "no contract check at the edge"],
        "People": ["written for the two known clients (web, mobile)", "malformed input not considered"],
        "Environment / process": ["DEBUG returns a stack trace (DEF-A2-017)", "no coding rule on pre-validation logic"]}),
}


def fishbone(def_id, effect, causes):
    fig, ax = plt.subplots(figsize=(13, 5.8), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.plot([0.6, 9.6], [3, 3], color=INK2, linewidth=2.2)
    ax.annotate("", xy=(9.75, 3), xytext=(9.4, 3), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=2.2))
    ax.add_patch(plt.Rectangle((9.8, 2.2), 3.1, 1.6, facecolor="#fdecec", edgecolor="#d03b3b", linewidth=1.5))
    ax.text(11.35, 3, f"{def_id}\n" + "\n".join(_wrap(effect, 26)), ha="center", va="center", fontsize=9, color=INK)
    cats = list(causes.items())
    xs = [2.2, 5.0, 7.8]
    for i, (cat, items) in enumerate(cats):
        top = i % 2 == 0
        x = xs[i // 2]
        y_end = 5.3 if top else 0.7
        ax.plot([x - 1.0, x + 0.6], [y_end, 3], color=MUTED, linewidth=1.4)
        ax.text(x - 1.05, y_end + (0.18 if top else -0.18), cat, ha="center", va="bottom" if top else "top",
                fontsize=9.5, fontweight="bold", color=INK)
        for j, item in enumerate(items):
            t = (j + 1) / (len(items) + 1)
            px = (x - 1.0) + t * 1.6
            py = y_end + t * (3 - y_end)
            ax.plot([px - 1.25, px], [py, py], color=GRID, linewidth=1)
            ax.text(px - 1.3, py + 0.05, "\n".join(_wrap(item, 30)), ha="right", va="bottom", fontsize=7.2, color=INK2)
    ax.set_title(f"Ishikawa (fishbone): {def_id}", color=INK, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(IMG / f"fishbone_{def_id}.png", dpi=150)
    plt.close(fig)


def _wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur] if cur else lines


def effort():
    rows = list(csv.DictReader((TEAM / "effort_log.csv").open(encoding="utf-8")))
    fmt = "%Y-%m-%d %H:%M"
    by = defaultdict(lambda: {"minutes": 0, "rows": 0, "start": None, "end": None})
    for r in rows:
        a = r["area"].upper()
        b = by[a]
        b["minutes"] += int(r["minutes"] or 0)
        b["rows"] += 1
        s, e = datetime.strptime(r["start"], fmt), datetime.strptime(r["end"], fmt)
        b["start"] = min(b["start"] or s, s)
        b["end"] = max(b["end"] or e, e)
    est = list(csv.DictReader((MGMT / "02_estimates.csv").open(encoding="utf-8")))
    pert = {}
    for r in est:
        o, m, p = float(r["optimistic_h"]), float(r["most_likely_h"]), float(r["pessimistic_h"])
        a = r["area"].upper()
        pert.setdefault(a, {"O": 0.0, "M": 0.0, "P": 0.0, "E": 0.0, "var": 0.0})
        pert[a]["O"] += o
        pert[a]["M"] += m
        pert[a]["P"] += p
        pert[a]["E"] += (o + 4 * m + p) / 6
        pert[a]["var"] += ((p - o) / 6) ** 2
    out = {}
    for a in sorted(set(by) | set(pert)):
        b = by.get(a, {})
        estimated = a in pert
        out[a] = {"pert_hours": round(pert[a]["E"], 1) if estimated else None,
                  "sd_hours": round(pert[a]["var"] ** 0.5, 1) if estimated else None,
                  "O": pert[a]["O"] if estimated else None, "M": pert[a]["M"] if estimated else None,
                  "P": pert[a]["P"] if estimated else None,
                  "logged_minutes": b.get("minutes", 0), "logged_rows": b.get("rows", 0),
                  "first_start": b["start"].strftime(fmt) if b.get("start") else None,
                  "last_end": b["end"].strftime(fmt) if b.get("end") else None}
    return out


SHORT_SEV = {"Critical": "Crit", "Major": "Maj", "Minor": "Min", "Trivial": "Triv"}
SHORT_ST = {"Open": "open", "Fixed": "fixed", "Closed (duplicate)": "dup", "Closed (won't fix)": "won't fix"}
BEGIN, END = "<!-- BEGIN GENERATED REGISTER (build_mgmt_artifacts.py) -->", "<!-- END GENERATED REGISTER -->"


def risk_markdown(risks, defects):
    """Readable register for 03_risk_register.md: evidence paths and defects as short ids + legends."""
    by_risk = defaultdict(list)
    for d in defects:
        by_risk[d["risk"]].append(d)
    ev_ids, legend = {}, []
    for r in risks:
        for path in [x.strip() for x in r["evidence"].split(";") if x.strip()]:
            if path not in ev_ids:
                ev_ids[path] = f"E{len(ev_ids) + 1:02d}"
                legend.append((ev_ids[path], path))
    lv = lambda L, I: f"{L * I} {level(L * I)}"
    def dlist(rid):
        ds = by_risk.get(rid, [])
        return ", ".join(f"{d['id'].replace('DEF-', '')} ({SHORT_SEV.get(d['severity'], d['severity'])}, {SHORT_ST[d['status']]})" for d in ds) or "none"
    out = [BEGIN, "", "### 2.1 Product risks: assessment", "",
           "| ID | Risk and description | Linked FR/BR | L | I | Inherent | Residual L x I | Residual |", "|---|---|---|---|---|---|---|---|"]
    prod = [r for r in risks if r["type"] == "Product"]
    proj = [r for r in risks if r["type"] != "Product"]
    for r in prod:
        L, I, rl, ri = int(r["likelihood"]), int(r["impact"]), int(r["residual_likelihood"]), int(r["residual_impact"])
        out.append(f"| **{r['id']}** | **{r['title']}**: {r['description']} | {r['fr_br']} | {L} | {I} | {lv(L, I)} | {rl} x {ri} | {lv(rl, ri)} |")
    out += ["", "### 2.2 Product risks: treatment (technique and depth from the level), evidence, defects, residual note", "",
            "| ID | Technique and depth | Evidence | Linked defects | Residual note |", "|---|---|---|---|---|"]
    for r in prod:
        ev = ", ".join(ev_ids[x.strip()] for x in r["evidence"].split(";") if x.strip())
        out.append(f"| **{r['id']}** | {r['technique_depth']} | {ev} | {dlist(r['id'])} | {r['residual_note']} |")
    out += ["", "### 2.3 Project risks: mitigation and contingency (not test techniques)", "",
            "| ID | Risk and description | L | I | Inherent | Mitigation and contingency | Evidence | Residual | Residual note |",
            "|---|---|---|---|---|---|---|---|---|"]
    for r in proj:
        L, I, rl, ri = int(r["likelihood"]), int(r["impact"]), int(r["residual_likelihood"]), int(r["residual_impact"])
        ev = ", ".join(ev_ids[x.strip()] for x in r["evidence"].split(";") if x.strip())
        mit = r["technique_depth"].replace("Mitigation: ", "**Mitigation:** ").replace("Contingency: ", "**Contingency:** ")
        out.append(f"| **{r['id']}** | **{r['title']}**: {r['description']} | {L} | {I} | {lv(L, I)} | {mit} | {ev} | {rl} x {ri} = {lv(rl, ri)} | {r['residual_note']} |")
    out += ["", "Legend, defects: id without the `DEF-` prefix (severity Maj/Min/Triv, status). Records: `docs/team/defects/DEF-*.md`.", "",
            "**Legend, evidence ids** (paths relative to `docs/team/`):", "",
            "| Id | Evidence file or folder | Id | Evidence file or folder | Id | Evidence file or folder |", "|---|---|---|---|---|---|"]
    per = (len(legend) + 2) // 3  # three id/path pairs per row, filled column by column
    for k in range(per):
        cells = []
        for col in range(3):
            j = col * per + k
            cells += [legend[j][0], f"`{legend[j][1]}`"] if j < len(legend) else ["", ""]
        out.append("| " + " | ".join(cells) + " |")
    for title, lk, ik in (("Inherent", "likelihood", "impact"), ("Residual", "residual_likelihood", "residual_impact")):
        cells = defaultdict(list)
        for r in risks:
            cells[(int(r[lk]), int(r[ik]))].append(r["id"])
        out += ["", f"**{title} 5 x 5 matrix** (rows = likelihood, columns = impact; cell = score / level / risks)", "",
                "| L \\ I | 1 | 2 | 3 | 4 | 5 |", "|---|---|---|---|---|---|"]
        for L in range(5, 0, -1):
            row = [f"**{L}**"]
            for I in range(1, 6):
                ids = cells.get((L, I))
                row.append(f"{L * I} {level(L * I)[0]}" + (f": **{', '.join(ids)}**" if ids else ""))
            out.append("| " + " | ".join(row) + " |")
    out += ["", END]
    f = MGMT / "03_risk_register.md"
    text = f.read_text(encoding="utf-8")
    if BEGIN in text and END in text:
        text = text[:text.index(BEGIN)] + "\n".join(out) + text[text.index(END) + len(END):]
        with f.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    else:
        print("WARNING: 03_risk_register.md has no generated-register markers; register not written")


DBEGIN, DEND = "<!-- BEGIN GENERATED LOG (build_mgmt_artifacts.py) -->", "<!-- END GENERATED LOG -->"
PBEGIN, PEND = "<!-- BEGIN GENERATED PARETO (build_mgmt_artifacts.py) -->", "<!-- END GENERATED PARETO -->"


def _replace_block(path, begin, end, lines):
    text = path.read_text(encoding="utf-8")
    if begin not in text or end not in text:
        print(f"WARNING: {path.name} has no markers {begin}")
        return
    text = text[:text.index(begin)] + "\n".join([begin, ""] + lines + ["", end]) + text[text.index(end) + len(end):]
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def defect_markdown(defects, p_rows, n_unique):
    md_cell = lambda t: t.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
    lines = ["| ID | Title | Sev. | Prio. | Status | Triage decision | Category (normalised) | Risk | FR/BR | Area |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for d in defects:
        lines.append(f"| {d['id']} | {md_cell(d['title'])} | {d['severity']} | {d['priority']} | {d['status']} | "
                     f"{md_cell(d['triage'])} | {d['category']} | {d['risk']} | {d['fr_br'] or '-'} | {d['area']} |")
    unique = [d for d in defects if d["status"] != "Closed (duplicate)"]
    sev = Counter(d["severity"] for d in unique)
    st = Counter(d["status"] for d in defects)
    om = [d["id"] for d in unique if d["status"] == "Open" and d["severity"] in ("Critical", "Major")]
    by_area = Counter(d["area"] for d in defects)
    lines += ["", f"Counts (`generated_metrics.json`): **{len(defects)} records, {n_unique} unique** (1 duplicate). By area: "
              + ", ".join(f"{a} {n}" for a, n in sorted(by_area.items())) + ". Unique by severity: "
              + ", ".join(f"{k} {sev.get(k, 0)}" for k in ("Critical", "Major", "Minor", "Trivial")) + ". Status: "
              + ", ".join(f"{k} {v}" for k, v in st.items()) + f". **Open Critical/Major ({len(om)})**: {', '.join(om)}."]
    _replace_block(MGMT / "06_defect_log_and_triage.md", DBEGIN, DEND, lines)
    ids = defaultdict(list)
    for d in unique:
        ids[d["category"]].append(d["id"].replace("DEF-", ""))
    pl = ["| # | Category | Defects | % | Cumulative % | Defect ids |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(p_rows, 1):
        pl.append(f"| {i} | {r['category']} | {r['count']} | {r['pct']} | {r['cum_pct']} | {', '.join(ids[r['category']])} |")
    _replace_block(MGMT / "06_defect_log_and_triage.md", PBEGIN, PEND, pl)


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    defects = parse_defects()
    risks = list(csv.DictReader((MGMT / "03_risk_register.csv").open(encoding="utf-8")))
    risk_ids = {r["id"] for r in risks}
    bad = [d["id"] for d in defects if d["risk"] not in risk_ids]
    assert not bad, f"defects without a valid risk id: {bad}"

    with (MGMT / "06_defect_log.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(defects[0].keys()))
        w.writeheader()
        w.writerows(defects)

    issues = []
    for d in defects:
        labels = [f"severity:{d['severity'].lower()}", f"priority:{d['priority'].lower()}",
                  "status:" + d["status"].split(" ")[0].lower(), f"category:{CATEGORY_LABEL[d['category']]}",
                  f"area:{d['area']}", f"risk:{d['risk']}", "defect"]
        if d["status"] == "Closed (duplicate)":
            labels.append("duplicate")
        if d["status"] == "Closed (won't fix)":
            labels.append("wontfix")
        issues.append({"defect_id": d["id"], "title": f"[{d['id']}] {d['title']}"[:240], "labels": labels,
                       "body_file": d["evidence"], "close_after_create": d["status"] != "Open",
                       "close_reason": "not planned" if d["status"].startswith("Closed") else "completed"})
    (MGMT / "github_issues.json").write_text(json.dumps(issues, indent=1), encoding="utf-8")
    with (MGMT / "github_issues.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["defect_id", "title", "labels", "body_file", "close_after_create", "close_reason"])
        for i in issues:
            w.writerow([i["defect_id"], i["title"], ",".join(i["labels"]), i["body_file"], i["close_after_create"], i["close_reason"]])

    p_rows, n_unique = pareto(defects)
    defect_markdown(defects, p_rows, n_unique)
    risk_matrix(risks)
    risk_markdown(risks, defects)
    for did, (effect, causes) in FISHBONES.items():
        fishbone(did, effect, causes)

    sonar = json.loads((TEAM / "results" / "area1_sonar_metrics.json").read_text(encoding="utf-8"))
    scope_ncloc = int(sonar["projects"]["sqe-crm-leads-scope"]["measures"]["ncloc"])
    tree = json.loads((TEAM / "results" / "area1_raw" / "sonar" / "measures_tree_sqe-crm-backend.json").read_text(encoding="utf-8"))
    leads_ncloc = 0
    for c in tree["components"]:
        if c.get("qualifier") == "FIL" and c.get("path", "").startswith("backend/leads/"):
            m = {x["metric"]: x.get("value") for x in c.get("measures", [])}
            leads_ncloc += int(m.get("ncloc", 0) or 0)

    unique = [d for d in defects if d["status"] != "Closed (duplicate)"]
    resolved = [d for d in defects if d["status"] in ("Fixed", "Closed (won't fix)")]
    fr_ids = [f"FR-{i:02d}" for i in range(1, 14)]
    per_req = Counter(r for d in unique for r in d["fr_br"].split() if r)
    trace = list(csv.DictReader((MGMT / "05_traceability_matrix.csv").open(encoding="utf-8")))
    frbr = [t for t in trace if t["requirement"][:2] in ("FR", "BR")]
    metrics = {
        "defects_records": len(defects), "defects_unique": n_unique,
        "by_area": Counter(d["area"] for d in defects),
        "by_severity_unique": Counter(d["severity"] for d in unique),
        "by_status": Counter(d["status"] for d in defects),
        "open_by_severity": Counter(d["severity"] for d in unique if d["status"] == "Open"),
        "open_major_ids": [d["id"] for d in unique if d["status"] == "Open" and d["severity"] in ("Critical", "Major")],
        "by_risk": Counter(d["risk"] for d in defects),
        "pareto": p_rows,
        "reopened": 0, "resolved": len(resolved),
        "reopen_rate_pct": 0.0 if resolved else None,
        "scope_ncloc": scope_ncloc, "leads_backend_ncloc": leads_ncloc,
        "scope_files": int(sonar["projects"]["sqe-crm-leads-scope"]["measures"]["files"]),
        "defects_in_scope_files": sorted(IN_SCOPE),
        "density_scope_per_kloc": round(len(IN_SCOPE) / (scope_ncloc / 1000), 2),
        "density_scope_before_review_fixes": {"defects": 9, "ncloc": 734, "per_kloc": 12.26},
        "defects_in_leads_backend": sorted(IN_LEADS_BACKEND),
        "density_leads_backend_per_kloc": round(len(IN_LEADS_BACKEND) / (leads_ncloc / 1000), 2),
        "defects_linked_to_an_fr": sum(1 for d in unique if any(r.startswith("FR") for r in d["fr_br"].split())),
        "fr_links_per_fr": {f: per_req.get(f, 0) for f in fr_ids},
        "defects_per_fr_avg": round(sum(per_req.get(f, 0) for f in fr_ids) / len(fr_ids), 2),
        "req_coverage": f"{sum(1 for t in frbr if int(t['tests_total']) > 0)}/{len(frbr)}",
        "effort": effort(),
    }
    (MGMT / "generated_metrics.json").write_text(json.dumps(metrics, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in metrics.items() if k not in ("pareto", "effort", "fr_links_per_fr")}, indent=1, default=str))
    print("pareto:", p_rows)
    print("effort:", json.dumps(metrics["effort"], indent=1))
    print("fr links:", metrics["fr_links_per_fr"])


if __name__ == "__main__":
    main()
