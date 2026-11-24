#!/usr/bin/env python3
"""Mutation-score gate.

mutmut score = (killed + timeout) / (all mutants that were run), where
"no tests" and "survived" count as not detected and "skipped"/"not checked"
are excluded (they were never executed). Custom operators must all be killed
(each one encodes a business-rule fault we explicitly decided to detect).

usage: check_score.py --mutmut RESULTS.txt [--custom CUSTOM.json] --min PCT [--custom-min PCT]
Exit 1 if a threshold is not met.
"""
import argparse
import collections
import json
import sys

ap = argparse.ArgumentParser()
ap.add_argument("--mutmut", required=True)
ap.add_argument("--custom")
ap.add_argument("--min", type=float, required=True)
ap.add_argument("--custom-min", type=float, default=100.0)
a = ap.parse_args()

counts = collections.Counter()
for line in open(a.mutmut, encoding="utf-8"):
    line = line.strip()
    if not line or ": " not in line:
        continue
    counts[line.rpartition(": ")[2]] += 1
detected = counts["killed"] + counts["timeout"]
excluded = counts["skipped"] + counts["not checked"]
total = sum(counts.values()) - excluded
score = 100.0 * detected / total if total else 0.0
print(f"mutmut: {dict(counts)}")
print(f"mutmut score = {detected}/{total} = {score:.2f}% (threshold {a.min}%)")
ok = total > 0 and score >= a.min

if a.custom:
    c = json.load(open(a.custom, encoding="utf-8"))
    print(f"custom operators: killed {c['killed']}, survived {c['survived']}, errors {c['errors']}, "
          f"score {c['score']}% (threshold {a.custom_min}%)")
    for r in c["results"]:
        if r["status"] != "killed":
            print(f"  NOT KILLED {r['id']} ({r['rule']}) {r['name']}: {r['status']}")
    ok = ok and c["errors"] == 0 and c["score"] is not None and c["score"] >= a.custom_min

print("MUTATION GATE:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
