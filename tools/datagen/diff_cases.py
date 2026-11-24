#!/usr/bin/env python3
"""Compare two generator outputs case by case (regeneration demo).

    python tools/datagen/diff_cases.py tools/datagen/out tools/datagen/out_demo [--md out.md]

A case is identified by its id; a case "changed" when its value, expected
outcome, expected status or limit differ. Prints a Markdown table.
"""

import argparse
import json
from pathlib import Path

KEYS = ("value", "expected", "expected_status", "limit")


def load(d):
    out = {}
    for f in sorted(Path(d).glob("*.json")):
        if f.name == "summary.json":
            continue
        for c in json.loads(f.read_text(encoding="utf-8"))["cases"]:
            out[c["id"]] = c
    return out


def short(v):
    s = json.dumps(v)
    return s if len(s) <= 40 else f"{s[:12]}...({len(v) if isinstance(v, str) else '?'} chars)"


def diff(before_dir, after_dir):
    a, b = load(before_dir), load(after_dir)
    rows = []
    for cid in sorted(set(a) | set(b)):
        if cid not in b:
            rows.append(("removed", cid, a[cid], None))
        elif cid not in a:
            rows.append(("added", cid, None, b[cid]))
        elif any(a[cid].get(k) != b[cid].get(k) for k in KEYS):
            rows.append(("changed", cid, a[cid], b[cid]))
    return rows, len(a), len(b)


def to_md(rows, na, nb):
    lines = [f"Cases before: {na}, after: {nb}; differing: {len(rows)}", "",
             "| change | case id | before (value -> expected) | after (value -> expected) |", "|---|---|---|---|"]
    for kind, cid, x, y in rows:
        fx = f"{short(x['value'])} -> {x['expected']} {x['expected_status']}" if x else "-"
        fy = f"{short(y['value'])} -> {y['expected']} {y['expected_status']}" if y else "-"
        lines.append(f"| {kind} | `{cid}` | {fx} | {fy} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--md")
    a = ap.parse_args()
    rows, na, nb = diff(a.before, a.after)
    md = to_md(rows, na, nb)
    print(md)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
