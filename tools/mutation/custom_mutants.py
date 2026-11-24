#!/usr/bin/env python3
"""Area 1 custom (business-rule) mutation operators.

Each operator encodes a *plausible wrong implementation of one of our rules*
(BR-01..BR-04, FR-06/FR-07/FR-10), i.e. the faults a generic tool such as
mutmut does not generate (mutmut 3 only mutates inside functions, so the
module-level rule sets in leads/workflow.py and the serializer field limits are
never touched by it).

For every operator the script
  1. copies the backend to a fresh temp dir (the real tree is never modified),
  2. applies exactly one textual replacement (it must match exactly once),
  3. byte-compiles the mutated file (a mutant that does not compile is an error,
     not a kill),
  4. runs the Area-1 unit suite against the copy (TEAM_BACKEND_DIR) with -x,
  5. records killed (tests fail) / survived (tests pass) / error, the failing
     test, and the duration.

Usage (inside the mutation container, repo mounted read-only at /src):
    python /src/tools/mutation/custom_mutants.py --src /src/backend \
        --tests /src/tests/team --out /out/custom_mutants.json
Exit code 0 always means "the experiment ran"; the score is gated separately
by tools/mutation/check_score.py.
"""

import argparse
import json
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass


@dataclass
class Operator:
    id: str
    rule: str
    name: str
    file: str
    find: str
    replace: str
    rationale: str


OPERATORS = [
    Operator(
        "CM-01", "BR-01", "probability upper bound 100 -> 101",
        "leads/serializer.py",
        "min_value=0, max_value=100, required=False, allow_null=True",
        "min_value=0, max_value=101, required=False, allow_null=True",
        "Off-by-one on the inclusive upper limit (p <= 100 becomes p <= 101).",
    ),
    Operator(
        "CM-02", "BR-01", "probability lower bound 0 -> -1",
        "leads/serializer.py",
        "min_value=0, max_value=100, required=False, allow_null=True",
        "min_value=-1, max_value=100, required=False, allow_null=True",
        "Off-by-one on the inclusive lower limit (p >= 0 becomes p >= -1).",
    ),
    Operator(
        "CM-03", "BR-01", "amount floor removed",
        "leads/serializer.py",
        "        decimal_places=2,\n        min_value=0,\n",
        "        decimal_places=2,\n        min_value=None,\n",
        "The historic bug the comment describes: negative amounts pass validation.",
    ),
    Operator(
        "CM-04", "BR-03", "converted is no longer terminal",
        "leads/workflow.py",
        'IRREVERSIBLE_STATUSES = {"converted"}',
        "IRREVERSIBLE_STATUSES = set()",
        "Drops the terminal-state check: re-convert / un-convert allowed.",
    ),
    Operator(
        "CM-05", "BR-03", "closed becomes terminal",
        "leads/workflow.py",
        'IRREVERSIBLE_STATUSES = {"converted"}',
        'IRREVERSIBLE_STATUSES = {"converted", "closed"}',
        "Conflates CLOSING with IRREVERSIBLE (the confusion the module docstring warns about).",
    ),
    Operator(
        "CM-06", "BR-03", "guard checks target instead of source state",
        "leads/serializer.py",
        "if current not in IRREVERSIBLE_STATUSES:",
        "if value not in IRREVERSIBLE_STATUSES:",
        "Validates the requested status instead of the stored one.",
    ),
    Operator(
        "CM-07", "BR-02", "creator compared by Profile id instead of User id (access)",
        "leads/access.py",
        "    if profile.user_id == lead.created_by_id:\n        return True",
        "    if profile.id == lead.created_by_id:\n        return True",
        "Profile/User id confusion described in the has_lead_access docstring.",
    ),
    Operator(
        "CM-08", "BR-02", "swap admin/creator: delete needs admin AND creator",
        "leads/access.py",
        "return is_org_admin(profile) or profile.user_id == lead.created_by_id",
        "return is_org_admin(profile) and profile.user_id == lead.created_by_id",
        "Wrong connective in the 2-condition delete decision.",
    ),
    Operator(
        "CM-09", "BR-02", "assignee may delete",
        "leads/access.py",
        "return is_org_admin(profile) or profile.user_id == lead.created_by_id",
        "return has_lead_access(profile, lead)",
        "Delete rule widened to the read rule (assignees could delete, FR-13).",
    ),
    Operator(
        "CM-10", "BR-02", "superuser flag: truthy instead of literally True",
        "common/permissions.py",
        'return getattr(user, "is_superuser", False) is True',
        'return bool(getattr(user, "is_superuser", False))',
        "A test double / partially loaded object with a truthy flag becomes admin.",
    ),
    Operator(
        "CM-11", "FR-06", "e-mail no longer required when creating as converted",
        "leads/serializer.py",
        'self.initial_data.get("status") == "converted"',
        'self.initial_data.get("status") == "CONVERTED"',
        "Email-required rule silently disabled (case mismatch).",
    ),
    Operator(
        "CM-12", "BR-04", "e-mail uniqueness case-sensitive",
        "leads/serializer.py",
        "Lead.objects.filter(org=self.org, email__iexact=value)",
        "Lead.objects.filter(org=self.org, email__exact=value)",
        "Disagrees with the Lower(email) DB constraint -> IntegrityError/500.",
    ),
    Operator(
        "CM-13", "BR-04", "update does not exclude the lead itself",
        "leads/serializer.py",
        "            duplicates = duplicates.exclude(pk=self.instance.pk)\n",
        "            pass\n",
        "Saving a lead with its own e-mail would be refused as a duplicate.",
    ),
    Operator(
        "CM-14", "BR-04", "uniqueness checked across all orgs",
        "leads/serializer.py",
        "Lead.objects.filter(org=self.org, email__iexact=value)",
        "Lead.objects.filter(email__iexact=value)",
        "Tenant isolation lost in the duplicate check.",
    ),
    Operator(
        "CM-15", "FR-10", "is_converted flag ignored by converts()",
        "leads/updates.py",
        'return data.get("status") == "converted" or bool(data.get("is_converted"))',
        'return data.get("status") == "converted"',
        "PATCH {is_converted: true} would bypass the conversion refusal.",
    ),
    Operator(
        "CM-16", "BR-02", "conversion refusal ignores case of account name",
        "leads/services.py",
        "name__iexact=conversion_account_name(lead), org=request.profile.org",
        "name__exact=conversion_account_name(lead), org=request.profile.org",
        "Member could merge into 'ACME' they cannot open by typing 'acme'.",
    ),
    Operator(
        "CM-17", "FR-07", "legacy aliases not applied",
        "leads/source_rules.py",
        "            value = LEGACY_PHONE_ALIASES[value]\n",
        "            pass\n",
        "Old phone builds' uppercase keys rejected.",
    ),
]


def run(src, tests, out_path, pytest_args):
    if os.path.exists("/app/manage.py"):
        sys.exit("refusing to run: /app holds a backend that could shadow the mutated copy "
                 "(run in a throw-away container after `rm -rf /app`)")
    results = []
    for op in OPERATORS:
        tmp = tempfile.mkdtemp(prefix=f"cm-{op.id}-")
        backend = os.path.join(tmp, "backend")
        shutil.copytree(
            src, backend, ignore=shutil.ignore_patterns("__pycache__", "mutants", "media", "staticfiles")
        )
        # The tests run from a writable copy: Django's file log handlers write
        # server.log / security_audit.log into the working directory.
        # Layout tmp/backend + tmp/tests/team, so pytest.ini's
        # `pythonpath = ../../backend /app` puts the MUTATED copy first.
        # pytest-django imports the apps (django.setup) from that path before
        # conftest.py runs, so TEAM_BACKEND_DIR alone is not enough.
        team = os.path.join(tmp, "tests", "team")
        shutil.copytree(tests, team, ignore=shutil.ignore_patterns(
            "__pycache__", "e2e", "node_modules", ".auth", "reports", "*.log", ".coverage"))
        target = os.path.join(backend, op.file)
        with open(target, encoding="utf-8") as fh:
            text = fh.read()
        count = text.count(op.find)
        rec = asdict(op)
        if count != 1:
            rec.update(status="error", detail=f"pattern matched {count} times")
            results.append(rec)
            shutil.rmtree(tmp, ignore_errors=True)
            print(f"{op.id} ERROR pattern matched {count} times", flush=True)
            continue
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(text.replace(op.find, op.replace))
        try:
            py_compile.compile(target, doraise=True)
        except py_compile.PyCompileError as exc:
            rec.update(status="error", detail=f"does not compile: {exc}")
            results.append(rec)
            shutil.rmtree(tmp, ignore_errors=True)
            continue
        env = dict(os.environ, TEAM_BACKEND_DIR=backend, PYTHONDONTWRITEBYTECODE="1")
        cmd = [sys.executable, "-m", "pytest", "unit", "-x", "-q", "-p", "no:randomly", *pytest_args]
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=team, env=env, capture_output=True, text=True)
        dur = round(time.time() - t0, 1)
        lines = proc.stdout.strip().splitlines()
        failed = [ln for ln in lines if ln.startswith("FAILED ")]
        summary = lines[-1] if lines else ""
        if proc.returncode == 1:
            status = "killed"
        elif proc.returncode == 0:
            status = "survived"
        else:
            status = "error"
        rec.update(status=status, returncode=proc.returncode, seconds=dur,
                   killed_by=failed[:3], summary=summary)
        results.append(rec)
        print(f"{op.id} {status:8s} {dur:6.1f}s {op.name} :: {failed[:1] or summary}", flush=True)
        shutil.rmtree(tmp, ignore_errors=True)
    killed = sum(r["status"] == "killed" for r in results)
    valid = sum(r["status"] in ("killed", "survived") for r in results)
    report = {
        "operators": len(OPERATORS),
        "killed": killed,
        "survived": sum(r["status"] == "survived" for r in results),
        "errors": sum(r["status"] == "error" for r in results),
        "score": round(100.0 * killed / valid, 2) if valid else None,
        "results": results,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"custom operators: {killed}/{valid} killed, score {report['score']}%")
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="backend directory (copied, never modified)")
    ap.add_argument("--tests", required=True, help="tests/team directory")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", help="operator ids to run")
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()
    if a.only:
        OPERATORS[:] = [o for o in OPERATORS if o.id in a.only]
    run(a.src, a.tests, a.out, a.pytest_args)


if __name__ == "__main__":
    main()
