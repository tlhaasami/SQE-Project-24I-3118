#!/usr/bin/env python3
"""Mutation-score gate.

mutmut score = (killed + timeout) / (all mutants that were run), where
"no tests" and "survived" count as not detected and "skipped"/"not checked"
are excluded (they were never executed). The 17 targeted mutants
(custom_mutants.py) must all be killed (each one encodes a business-rule fault
we explicitly decided to detect). The parametric rule operators
(rule_operators.py) must reach --operators-min overall, with 0 errors.

usage: check_score.py --mutmut RESULTS.txt [--custom CUSTOM.json] [--operators OPS.json]
                      --min PCT [--custom-min PCT] [--operators-min PCT]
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
ap.add_argument("--operators")
ap.add_argument("--operators-min", type=float, default=100.0)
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
    print(f"targeted mutants (custom_mutants.py): killed {c['killed']}, survived {c['survived']}, errors {c['errors']}, "
          f"score {c['score']}% (threshold {a.custom_min}%)")
    for r in c["results"]:
        if r["status"] != "killed":
            print(f"  NOT KILLED {r['id']} ({r['rule']}) {r['name']}: {r['status']}")
    ok = ok and c["errors"] == 0 and c["score"] is not None and c["score"] >= a.custom_min

if a.operators:
    o = json.load(open(a.operators, encoding="utf-8"))
    print(f"rule operators: {o['killed']}/{o['mutants'] - o['errors']} detected, survived {o['survived']}, "
          f"errors {o['errors']}, score {o['score']}% (threshold {a.operators_min}%)")
    for op, s in sorted(o["per_operator"].items()):
        print(f"  {op:9s} {s['name']:20s} generated {s['generated']:3d} killed {s['killed']:3d} "
              f"survived {s['survived']:3d} score {s['score']}%")
    ok = ok and o["errors"] == 0 and o["score"] is not None and o["score"] >= a.operators_min

print("MUTATION GATE:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
