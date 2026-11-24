#!/usr/bin/env python3
"""Area 1 CUSTOM MUTATION OPERATORS (parametric, AST-based) for the W1/W2
business rules (review fix F4).

Unlike the 17 hand-written *targeted mutants* in ``custom_mutants.py`` (one
find/replace each), every operator here is a RULE that is applied to the
abstract syntax tree of every in-scope function and generates one mutant per
matching site automatically. Adding code to the scope adds mutants without
touching this file.

Operators (id, name, what it matches -> mutants per site):

OP-BND  BoundaryFlip         numeric limits and comparisons of the rules:
                             * ``<``/``<=``/``>``/``>=`` -> flipped strictness   (1)
                             * int literal of a limit keyword (min_value,
                               max_value, max_digits, decimal_places,
                               max_length) -> k+1 and k-1                     (2)
OP-CASE CaseSensitivity      ``*__iexact`` -> ``*__exact``, ``*__icontains`` ->
                             ``*__contains`` (keyword lookups) and
                             ``.lower()``/``.strip()`` dropped on a compared value (1)
OP-AUTH RoleCondition        every authorization predicate (calls of
                             is_org_admin / has_*_access / may_delete_lead,
                             role / superuser / creator / assignee comparisons,
                             request profile/org/is_active checks) -> True and
                             -> False                                          (2)
                             every boolean ``or``/``and`` (or Q ``|``/``&``)
                             that combines such predicates -> other connective (1)
OP-STAT StatusTerminalRule   comparisons with a lead status literal: literal
                             replaced by another status (converted<->closed,
                             others -> converted) and ``==``<->``!=``           (2)
                             ``in``/``not in`` a workflow status set -> negated,
                             and the set swapped for CLOSING_STATUSES          (2)
                             workflow.py status-set literals: drop each member,
                             add each missing status                         (5)
OP-GUARD RefusalGuardDrop    every ``if`` whose body refuses the request (returns
                             a 4xx ``Response``, returns an error dict /
                             ``serializer.errors``, raises ValidationError, or
                             returns False from a permission check) ->
                             condition replaced by False (rule silently
                             disabled; includes EmailRuleDrop for the
                             e-mail-required-for-conversion refusal)           (1)

Scope = the business-logic module of docs/team/00_system_and_scope.md s.7
(SCOPE below; decorators are schema metadata and are not mutated).

For every mutant the script copies nothing but the one file it changes: each
worker owns one copy of backend/ + tests/team/unit, writes the mutant, byte-
compiles it (a non-compiling mutant is an *error*, never a kill), runs the unit
suite with ``-x`` and restores the file. killed = suite fails, survived =
suite passes, timeout counts as detected.

usage:
  python rule_operators.py --src backend --tests tests/team --out ops.json [--list] [--workers N]
"""

import argparse
import ast
import concurrent.futures as cf
import copy
import json
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile
import time

SCOPE = {
    "leads/workflow.py": None,
    "leads/access.py": None,
    "leads/source_rules.py": None,
    "leads/updates.py": None,
    "leads/services.py": None,
    "leads/serializer.py": ["LeadCreateSerializer"],
    "common/permissions.py": ["is_org_admin", "HasOrgContext"],
    "leads/views/lead_views.py": [
        "_atomic_when_converting", "_conversion_refused", "LeadListView.post",
        "LeadDetailView.get_object", "LeadDetailView.put", "LeadDetailView.patch",
        "LeadDetailView.delete",
    ],
}

STATUSES = ["assigned", "in process", "recycled", "closed", "converted"]
STATUS_SETS = {"IRREVERSIBLE_STATUSES", "CLOSING_STATUSES", "EMAIL_REQUIRED_STATUSES"}
LIMIT_KW = {"min_value", "max_value", "max_digits", "decimal_places", "max_length"}
AUTH_CALLS = {"is_org_admin", "has_account_access", "has_contact_access", "has_lead_access",
              "may_delete_lead", "may_configure"}
AUTH_ATTRS = {"created_by_id", "user_id", "created_by", "role", "is_superuser", "is_active",
              "profile", "org"}


# ----------------------------------------------------------------- scope
def scope_ranges(tree, names):
    """(first, last) line ranges of the in-scope defs; decorators excluded."""
    if names is None:
        return [(1, 10 ** 9)]
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            out.append((node.lineno, node.end_lineno))
        if isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef) and f"{node.name}.{sub.name}" in names:
                    out.append((sub.lineno, sub.end_lineno))
    return out


def enclosing(tree, line):
    best = "<module>"
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.lineno <= line <= node.end_lineno:
            best = node.name if best == "<module>" or node.lineno > best_line else best
            best_line = node.lineno
    return best


# ----------------------------------------------------------------- helpers
def src_of(src, node):
    return ast.get_source_segment(src, node)


def call_name(node):
    if isinstance(node, ast.Call):
        f = node.func
        if isinstance(f, ast.Name):
            return f.id
        if isinstance(f, ast.Attribute):
            return f.attr
    return None


def attrs_in(node):
    names = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute):
            names.add(n.attr)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("hasattr", "getattr"):
            for a in n.args[1:2]:
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    names.add(a.value)
    return names


def is_auth_predicate(node, src):
    if call_name(node) in AUTH_CALLS:
        return True
    if isinstance(node, ast.Compare):
        text = src_of(src, node) or ""
        if attrs_in(node) & AUTH_ATTRS or '"ADMIN"' in text or ("assigned_to" in text and "profile" in text):
            return True
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return is_auth_predicate(node.operand, src)
    if isinstance(node, ast.Call) and call_name(node) == "hasattr" and attrs_in(node) & AUTH_ATTRS:
        return True
    if isinstance(node, ast.Attribute) and node.attr in ("is_active", "is_superuser"):
        return True
    return False


def status_const(node):
    return isinstance(node, ast.Constant) and node.value in STATUSES


def refuses(body):
    """Does this if-body refuse the request? Only the body's own statements
    count (a refusal nested in a further ``if`` is that ``if``'s guard)."""
    for n in body:
        if True:
            if isinstance(n, ast.Raise) and n.exc is not None and "ValidationError" in ast.dump(n.exc):
                return True
            if isinstance(n, ast.Return) and n.value is not None:
                v = n.value
                if isinstance(v, ast.Call) and call_name(v) == "Response":
                    for kw in v.keywords:
                        if kw.arg == "status" and isinstance(kw.value, ast.Attribute) and kw.value.attr.startswith("HTTP_4"):
                            return True
                if isinstance(v, ast.Dict):
                    return True
                if isinstance(v, ast.Attribute) and v.attr == "errors":
                    return True
                if isinstance(v, ast.Constant) and v.value is False:
                    return True
                if isinstance(v, ast.Name) and v.id in ("refused", "refusal"):
                    return True
    return False


# ----------------------------------------------------------------- operators
# Each returns a list of (node, replacement_source, description).
def op_boundary(tree, src):
    out = []
    flip = {ast.Lt: "<=", ast.LtE: "<", ast.Gt: ">=", ast.GtE: ">"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and type(n.ops[0]) in flip:
            new = f"{src_of(src, n.left)} {flip[type(n.ops[0])]} {src_of(src, n.comparators[0])}"
            out.append((n, new, f"flip strictness of `{src_of(src, n)}`"))
        if isinstance(n, ast.keyword) and n.arg in LIMIT_KW:
            v = n.value
            val = None
            if isinstance(v, ast.Constant) and isinstance(v.value, int) and not isinstance(v.value, bool):
                val = v.value
            elif isinstance(v, ast.UnaryOp) and isinstance(v.op, ast.USub) and isinstance(v.operand, ast.Constant):
                val = -v.operand.value
            if val is not None:
                for d in (+1, -1):
                    out.append((v, str(val + d), f"{n.arg}={val} -> {val + d}"))
    return out


def op_case(tree, src):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            for kw in n.keywords:
                if kw.arg and (kw.arg.endswith("__iexact") or kw.arg.endswith("__icontains")):
                    new_arg = kw.arg.replace("__iexact", "__exact").replace("__icontains", "__contains")
                    new = f"{new_arg}={src_of(src, kw.value)}"
                    out.append((kw, new, f"`{kw.arg}` -> `{new_arg}`"))
        if isinstance(n, ast.Compare):
            for side in [n.left, *n.comparators]:
                if isinstance(side, ast.Call) and isinstance(side.func, ast.Attribute) and side.func.attr in ("lower", "strip") and not side.args:
                    out.append((side, src_of(src, side.func.value), f"drop `.{side.func.attr}()` in `{src_of(src, n)}`"))
    return out


def op_auth(tree, src):
    out = []
    seen = set()
    for n in ast.walk(tree):
        tests = []
        if isinstance(n, (ast.If, ast.IfExp, ast.While)):
            tests.append(n.test)
        if isinstance(n, ast.Return) and n.value is not None:
            tests.append(n.value)
        if isinstance(n, ast.Assign):
            tests.append(n.value)
        for t in tests:
            parts = t.values if isinstance(t, ast.BoolOp) else [t]
            for p in parts:
                if is_auth_predicate(p, src) and id(p) not in seen:
                    seen.add(id(p))
                    for const in ("True", "False"):
                        out.append((p, const, f"authz predicate `{src_of(src, p)}` -> {const}"))
            if isinstance(t, ast.BoolOp) and any(is_auth_predicate(p, src) for p in t.values):
                other = "and" if isinstance(t.op, ast.Or) else "or"
                new = f" {other} ".join(f"({src_of(src, v)})" for v in t.values)
                out.append((t, new, f"connective of `{src_of(src, t)[:60]}` -> {other}"))
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.BitOr, ast.BitAnd)) \
                and call_name(n.left) == "Q" and call_name(n.right) == "Q":
            other = "&" if isinstance(n.op, ast.BitOr) else "|"
            out.append((n, f"({src_of(src, n.left)}) {other} ({src_of(src, n.right)})",
                        f"Q connective -> {other} (creator / assignee halves)"))
    return out


def op_status(tree, src, rel):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare) and len(n.ops) == 1:
            op, right = n.ops[0], n.comparators[0]
            if isinstance(op, (ast.Eq, ast.NotEq)) and (status_const(right) or status_const(n.left)):
                lit = right if status_const(right) else n.left
                repl = "closed" if lit.value == "converted" else "converted"
                out.append((lit, repr(repl).replace("'", '"'), f"status literal {lit.value!r} -> {repl!r} in `{src_of(src, n)}`"))
                flipped = "!=" if isinstance(op, ast.Eq) else "=="
                out.append((n, f"{src_of(src, n.left)} {flipped} {src_of(src, right)}",
                            f"`{src_of(src, n)}` -> `{flipped}`"))
            if isinstance(op, (ast.In, ast.NotIn)) and isinstance(right, ast.Name) and right.id in STATUS_SETS:
                neg = "not in" if isinstance(op, ast.In) else "in"
                out.append((n, f"{src_of(src, n.left)} {neg} {right.id}", f"`{src_of(src, n)}` negated"))
                swap = "CLOSING_STATUSES" if right.id != "CLOSING_STATUSES" else "IRREVERSIBLE_STATUSES"
                out.append((right, swap, f"`{right.id}` -> `{swap}` in `{src_of(src, n)}`"))
    if rel.endswith("workflow.py"):
        for st in tree.body:
            if isinstance(st, ast.Assign) and isinstance(st.value, ast.Set) and \
                    any(isinstance(t, ast.Name) and t.id in STATUS_SETS for t in st.targets):
                members = [e.value for e in st.value.elts]
                name = st.targets[0].id
                for m in members:
                    rest = [x for x in members if x != m]
                    new = "{" + ", ".join(f'"{x}"' for x in rest) + "}" if rest else "set()"
                    out.append((st.value, new, f"{name}: drop {m!r}"))
                for s in STATUSES:
                    if s not in members:
                        new = "{" + ", ".join(f'"{x}"' for x in members + [s]) + "}"
                        out.append((st.value, new, f"{name}: add {s!r}"))
    return out


def op_guard(tree, src):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.If) and refuses(n.body):
            out.append((n.test, "False", f"refusal guard `if {src_of(src, n.test)[:70]}` disabled"))
    return out


OPERATORS = {
    "OP-BND": ("BoundaryFlip", lambda t, s, r: op_boundary(t, s)),
    "OP-CASE": ("CaseSensitivity", lambda t, s, r: op_case(t, s)),
    "OP-AUTH": ("RoleCondition", lambda t, s, r: op_auth(t, s)),
    "OP-STAT": ("StatusTerminalRule", op_status),
    "OP-GUARD": ("RefusalGuardDrop", lambda t, s, r: op_guard(t, s)),
}


# ----------------------------------------------------------------- generation
def splice(src, node, new):
    lines = src.splitlines(keepends=True)
    offs = [0]
    for ln in lines:
        offs.append(offs[-1] + len(ln.encode("utf-8")))
    data = src.encode("utf-8")
    a = offs[node.lineno - 1] + node.col_offset
    b = offs[node.end_lineno - 1] + node.end_col_offset
    return (data[:a] + new.encode("utf-8") + data[b:]).decode("utf-8")


def generate(src_root):
    mutants = []
    for rel, names in SCOPE.items():
        path = os.path.join(src_root, rel)
        src = open(path, encoding="utf-8").read()
        tree = ast.parse(src)
        ranges = scope_ranges(tree, names)
        for op_id, (op_name, fn) in OPERATORS.items():
            seen = set()
            for node, new, desc in fn(tree, src, rel):
                line = node.lineno
                if not any(a <= line <= b for a, b in ranges):
                    continue
                # decorator expressions (schema metadata) are never mutated
                key = (node.lineno, node.col_offset, node.end_lineno, node.end_col_offset, new)
                if key in seen:
                    continue
                seen.add(key)
                mutated = splice(src, node, new)
                if mutated == src:
                    continue
                try:
                    ast.parse(mutated)
                except SyntaxError:
                    continue
                mutants.append({
                    "id": None, "operator": op_id, "operator_name": op_name, "file": rel,
                    "line": line, "function": enclosing(tree, line),
                    "original": (src_of(src, node) or "").replace("\n", " ")[:120],
                    "replacement": new.replace("\n", " ")[:120], "description": desc,
                    "_source": mutated,
                })
    for i, m in enumerate(mutants, 1):
        m["id"] = f"{m['operator']}-{i:03d}"
    return mutants


# ----------------------------------------------------------------- execution
def _worker_setup(src, tests, root):
    backend = os.path.join(root, "backend")
    shutil.copytree(src, backend, ignore=shutil.ignore_patterns(
        "__pycache__", "mutants", "media", "staticfiles"))
    team = os.path.join(root, "tests", "team")
    os.makedirs(team)
    for name in ("conftest.py", "pytest.ini"):
        shutil.copy2(os.path.join(tests, name), team)
    shutil.copytree(os.path.join(tests, "unit"), os.path.join(team, "unit"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    return backend, team


def run_one(m, backend, team, timeout, pytest_args):
    target = os.path.join(backend, m["file"])
    original = open(target, encoding="utf-8").read()
    rec = {k: v for k, v in m.items() if k != "_source"}
    try:
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(m["_source"])
        try:
            py_compile.compile(target, doraise=True)
        except py_compile.PyCompileError as exc:
            rec.update(status="error", detail=f"does not compile: {exc}")
            return rec
        env = dict(os.environ, TEAM_BACKEND_DIR=backend, PYTHONDONTWRITEBYTECODE="1")
        cmd = [sys.executable, "-m", "pytest", "unit", "-x", "-q", "-p", "no:randomly", *pytest_args]
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=team, env=env, capture_output=True, text=True, timeout=timeout)
            code, stdout = proc.returncode, proc.stdout
        except subprocess.TimeoutExpired:
            code, stdout = "timeout", ""
        dur = round(time.time() - t0, 1)
        lines = stdout.strip().splitlines()
        failed = [ln for ln in lines if ln.startswith(("FAILED ", "ERROR "))]
        status = {1: "killed", 0: "survived", "timeout": "timeout"}.get(code, "error")
        rec.update(status=status, returncode=code, seconds=dur, killed_by=failed[:2],
                   summary=lines[-1] if lines else "")
        return rec
    finally:
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(original)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--tests", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--list", action="store_true", help="only list the generated mutants")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--only", nargs="*", help="mutant ids to run")
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()

    mutants = generate(a.src)
    if a.only:
        mutants = [m for m in mutants if m["id"] in a.only]
    by_op = {}
    for m in mutants:
        by_op.setdefault(m["operator"], 0)
        by_op[m["operator"]] += 1
    print(f"generated {len(mutants)} mutants: {by_op}", flush=True)
    if a.list:
        for m in mutants:
            print(f"{m['id']:12s} {m['file']}:{m['line']} [{m['function']}] {m['description']}")
        json.dump([{k: v for k, v in m.items() if k != "_source"} for m in mutants],
                  open(a.out, "w", encoding="utf-8"), indent=1)
        return
    if os.path.exists("/app/manage.py"):
        sys.exit("refusing to run: /app holds a backend that could shadow the mutated copy")

    roots = [tempfile.mkdtemp(prefix=f"ops-w{i}-") for i in range(a.workers)]
    envs = [_worker_setup(a.src, a.tests, r) for r in roots]
    queue = list(mutants)
    results = []
    t0 = time.time()

    def worker(idx):
        backend, team = envs[idx]
        done = []
        while True:
            try:
                m = queue.pop(0)
            except IndexError:
                return done
            r = run_one(m, backend, team, a.timeout, a.pytest_args)
            print(f"{r['id']:12s} {r['status']:8s} {r.get('seconds', 0):6.1f}s "
                  f"{r['file']}:{r['line']} {r['description'][:90]}", flush=True)
            done.append(r)

    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        for fut in [ex.submit(worker, i) for i in range(a.workers)]:
            results.extend(fut.result())
    results.sort(key=lambda r: r["id"])
    summary = {}
    for r in results:
        s = summary.setdefault(r["operator"], {"name": r["operator_name"], "generated": 0,
                                               "killed": 0, "survived": 0, "timeout": 0, "error": 0})
        s["generated"] += 1
        s[r["status"]] += 1
    for s in summary.values():
        valid = s["killed"] + s["survived"] + s["timeout"]
        s["score"] = round(100.0 * (s["killed"] + s["timeout"]) / valid, 2) if valid else None
    killed = sum(r["status"] in ("killed", "timeout") for r in results)
    valid = sum(r["status"] in ("killed", "survived", "timeout") for r in results)
    report = {
        "mutants": len(results), "killed": killed,
        "survived": sum(r["status"] == "survived" for r in results),
        "errors": sum(r["status"] == "error" for r in results),
        "score": round(100.0 * killed / valid, 2) if valid else None,
        "seconds": round(time.time() - t0, 1),
        "per_operator": summary, "results": results,
    }
    json.dump(report, open(a.out, "w", encoding="utf-8"), indent=1)
    print(f"rule operators: {killed}/{valid} detected, score {report['score']}%  per operator:")
    for k, s in summary.items():
        print(f"  {k:9s} {s['name']:20s} generated {s['generated']:3d} killed {s['killed']:3d} "
              f"survived {s['survived']:3d} timeout {s['timeout']} error {s['error']} score {s['score']}%")
    for r in roots:
        shutil.rmtree(r, ignore_errors=True)


if __name__ == "__main__":
    main()
