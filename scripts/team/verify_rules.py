"""Verify every FR / BR of docs/team/00_system_and_scope.md against the
RUNNING application over HTTP and record what was observed.

    bash scripts/team/reset_db.sh                       # fresh seed + tokens
    python scripts/team/verify_rules.py                 # needs `requests`

Writes docs/team/evidence/api_rule_verification.json and .md with, for each
check: id, rule(s), request, expected status, observed status, observed
response body (truncated) and PASS / FAIL. Nothing is edited by hand.
"""

import datetime as dt
import json
import sys
import uuid
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
SEED = json.loads((ROOT / "tests/team/.auth/team_seed.json").read_text(encoding="utf-8"))
API = "http://localhost:8000"
OUT_DIR = ROOT / "docs/team/evidence"
RUN = uuid.uuid4().hex[:6]  # keeps e-mails unique if run twice without a reset

results = []


def hdr(who):
    return {"Authorization": f"Bearer {SEED['users'][who]['access']}"} if who else {}


def call(who, method, path, body=None):
    r = requests.request(method, API + path, headers=hdr(who), json=body, timeout=30)
    try:
        data = r.json()
    except ValueError:
        data = r.text[:300]
    return r.status_code, data


def check(cid, rules, who, method, path, body, expected, note="", extra=None):
    status, data = call(who, method, path, body)
    ok = status == expected and (extra is None or extra(data))
    results.append(
        {
            "id": cid,
            "rules": rules,
            "actor": who or "anonymous",
            "request": f"{method} {path}",
            "body": body,
            "expected_status": expected,
            "observed_status": status,
            "observed_body": json.dumps(data)[:600],
            "note": note,
            "result": "PASS" if ok else "FAIL",
        }
    )
    return status, data


def lead(who, lid):
    s, d = call(who, "GET", f"/api/leads/{lid}/")
    return d.get("lead_obj") if s == 200 else None


def email(tag):
    return f"{tag}.{RUN}@example.com"


# ---------------------------------------------------------------- W1: create
s, d = check("V-01", ["FR-01"], "user", "POST", "/api/leads/",
             {"first_name": "Valid", "last_name": "Lead", "email": email("w1.valid"),
              "company_name": "W1 Co", "status": "assigned", "probability": 20},
             200, "USER creates a lead with valid data")
new_id = d.get("id") if isinstance(d, dict) else None
rb = lead("user", new_id) if new_id else None
results.append({"id": "V-01b", "rules": ["FR-01"], "actor": "user",
                "request": f"GET /api/leads/{new_id}/", "body": None,
                "expected_status": 200, "observed_status": 200 if rb else None,
                "observed_body": json.dumps({k: rb.get(k) for k in ("status", "email", "probability", "created_by")} if rb else None)[:600],
                "note": "read-back of the created lead", "result": "PASS" if rb and rb["status"] == "assigned" and rb["probability"] == 20 else "FAIL"})

check("V-01c", ["FR-03", "BR-02"], "user2", "GET", f"/api/leads/{new_id}/", None, 404,
      "another USER cannot see the new lead")
check("V-01d", ["FR-03", "BR-02"], "admin", "GET", f"/api/leads/{new_id}/", None, 200,
      "ADMIN sees the new lead")
check("V-02", ["FR-02"], None, "POST", "/api/leads/", {"first_name": "Anon"}, 403,
      "no JWT -> refused (observed 403 'Organization context is required', not 401)")
check("V-03", ["FR-02"], None, "GET", "/api/leads/", None, 403, "no JWT -> refused")
_s, _d = (lambda r: (r.status_code, r.text[:300]))(requests.post(
    API + "/api/leads/", json={"first_name": "Forged"}, timeout=30,
    headers={"Authorization": "Bearer not.a.valid.jwt"}))
results.append({"id": "V-03b", "rules": ["FR-02"], "actor": "forged token", "request": "POST /api/leads/",
                "body": {"first_name": "Forged"}, "expected_status": 403, "observed_status": _s,
                "observed_body": _d, "note": "malformed bearer token -> refused",
                "result": "PASS" if _s == 403 else "FAIL"})

for cid, p, exp in (("V-04", -1, 400), ("V-05", 0, 200), ("V-06", 1, 200),
                    ("V-07", 99, 200), ("V-08", 100, 200), ("V-09", 101, 400)):
    check(cid, ["BR-01", "FR-04"], "user", "POST", "/api/leads/",
          {"first_name": f"Prob{p}", "email": email(f"prob{p}".replace('-', 'm')), "probability": p},
          exp, f"probability = {p}")
for cid, a, exp in (("V-10", "-0.01", 400), ("V-11", "0.00", 200), ("V-12", "0.01", 200),
                    ("V-13", "9999999999.99", 200), ("V-14", "10000000000.00", 400)):
    check(cid, ["BR-01", "FR-04"], "user", "POST", "/api/leads/",
          {"first_name": f"Amt{a}", "email": email(f"amt{a}".replace('-', 'm')), "opportunity_amount": a},
          exp, f"opportunity_amount = {a}")

dup = email("dup")
check("V-15", ["BR-04", "FR-05"], "user", "POST", "/api/leads/",
      {"first_name": "Dup1", "email": dup}, 200, "first lead with this e-mail")
check("V-16", ["BR-04", "FR-05"], "user", "POST", "/api/leads/",
      {"first_name": "Dup2", "email": dup.upper()}, 400,
      "same e-mail, different case -> refused",
      extra=lambda d: "email" in d.get("errors", {}))
check("V-17", ["BR-04", "FR-05"], "admin", "POST", "/api/leads/",
      {"first_name": "Dup3", "email": dup}, 400,
      "same e-mail by another member of the org -> refused (org-wide rule)")
check("V-18", ["BR-03", "FR-06"], "user", "POST", "/api/leads/",
      {"first_name": "ConvNoEmail", "status": "converted"}, 400,
      "create directly as converted without e-mail -> email required",
      extra=lambda d: "email" in d.get("errors", {}))
check("V-19", ["FR-06"], "user", "POST", "/api/leads/",
      {"first_name": "BadStatus", "status": "won"}, 400, "status outside LEAD_STATUS")
check("V-20", ["FR-07"], "user", "POST", "/api/leads/",
      {"first_name": "BadSource", "source": "no-such-source"}, 400,
      "unknown lead source key",
      extra=lambda d: "source" in d.get("errors", {}))
check("V-21", ["FR-07"], "user", "POST", "/api/leads/",
      {"first_name": "GoodSource", "email": email("src"), "source": "call"}, 200,
      "default source key 'call'")
check("V-22", ["FR-04"], "user", "POST", "/api/leads/",
      {"first_name": "BadEmail", "email": "not-an-email"}, 400, "malformed e-mail")

# --------------------------------------------------------- W2: status/convert
L = SEED["leads"]
uid = L["lead_user"]  # owned by USER, status "in process", has e-mail
check("V-30", ["BR-03", "FR-08"], "user", "PATCH", f"/api/leads/{uid}/", {"status": "assigned"}, 200,
      "in process -> assigned")
check("V-31", ["BR-03", "FR-08"], "user", "PATCH", f"/api/leads/{uid}/", {"status": "closed"}, 200,
      "assigned -> closed")
check("V-32", ["BR-03", "FR-08"], "user", "PATCH", f"/api/leads/{uid}/", {"status": "recycled"}, 200,
      "closed -> recycled (closed is reversible)")
check("V-33", ["BR-03", "FR-08"], "user", "PATCH", f"/api/leads/{uid}/", {"status": "in process"}, 200,
      "recycled -> in process")
check("V-34", ["BR-01", "FR-09"], "user", "PATCH", f"/api/leads/{uid}/", {"probability": 101}, 400,
      "probability 101 on update")
rb = lead("user", uid)
results.append({"id": "V-34b", "rules": ["FR-09"], "actor": "user", "request": f"GET /api/leads/{uid}/",
                "body": None, "expected_status": 200, "observed_status": 200 if rb else None,
                "observed_body": json.dumps({"status": rb and rb["status"], "probability": rb and rb["probability"]}),
                "note": "read-back after rejected update: unchanged",
                "result": "PASS" if rb and rb["status"] == "in process" and rb["probability"] == 50 else "FAIL"})

ne = L["lead_user_noemail"]
check("V-35", ["BR-02", "FR-11"], "user", "PATCH", f"/api/leads/{ne}/", {"status": "converted"}, 400,
      "convert a lead with no e-mail -> refused",
      extra=lambda d: "email" in d.get("errors", {}))
rb = lead("user", ne)
results.append({"id": "V-35b", "rules": ["BR-02", "FR-11"], "actor": "user", "request": f"GET /api/leads/{ne}/",
                "body": None, "expected_status": 200, "observed_status": 200 if rb else None,
                "observed_body": json.dumps({"status": rb and rb["status"]}),
                "note": "read-back: still 'assigned'", "result": "PASS" if rb and rb["status"] == "assigned" else "FAIL"})

check("V-36", ["BR-02", "FR-12"], "user2", "PATCH", f"/api/leads/{uid}/", {"status": "closed"}, 404,
      "another USER (not creator, not assignee) cannot update -> 404 (hidden)")
check("V-37", ["BR-02", "FR-12"], "user", "GET", f"/api/leads/{L['lead_admin']}/", None, 404,
      "USER cannot open the ADMIN's lead -> 404")
check("V-38", ["BR-02", "FR-12"], "admin", "PATCH", f"/api/leads/{uid}/", {"probability": 60}, 200,
      "ADMIN can update any lead in the org")

s, d = check("V-39", ["BR-03", "FR-10"], "user", "PATCH", f"/api/leads/{uid}/", {"status": "converted"}, 200,
             "convert (in process -> converted), lead has e-mail",
             extra=lambda d: d.get("message") == "Lead Converted Successfully" and d.get("account_id"))
acc = d.get("account_id") if isinstance(d, dict) else None
rb = lead("user", uid)
results.append({"id": "V-39b", "rules": ["FR-10"], "actor": "user", "request": f"GET /api/leads/{uid}/",
                "body": None, "expected_status": 200, "observed_status": 200 if rb else None,
                "observed_body": json.dumps({"status": rb and rb["status"]}),
                "note": "read-back: status converted", "result": "PASS" if rb and rb["status"] == "converted" else "FAIL"})
s2, d2 = call("user", "GET", f"/api/accounts/{acc}/") if acc else (None, None)
results.append({"id": "V-39c", "rules": ["FR-10"], "actor": "user", "request": f"GET /api/accounts/{acc}/",
                "body": None, "expected_status": 200, "observed_status": s2,
                "observed_body": json.dumps(d2)[:300], "note": "account created by the conversion exists",
                "result": "PASS" if s2 == 200 else "FAIL"})
s3, d3 = call("user", "GET", "/api/leads/?limit=100")
listed = [x["id"] for x in (d3.get("open_leads", {}).get("open_leads", []) if isinstance(d3, dict) else [])]
results.append({"id": "V-39d", "rules": ["FR-10"], "actor": "user", "request": "GET /api/leads/",
                "body": None, "expected_status": 200, "observed_status": s3,
                "observed_body": json.dumps({"converted_lead_in_open_list": uid in listed, "open_count": len(listed)}),
                "note": "converted lead leaves the working (open) list", "result": "PASS" if s3 == 200 and uid not in listed else "FAIL"})

check("V-40", ["BR-03", "FR-10"], "user", "PATCH", f"/api/leads/{uid}/", {"status": "converted"}, 400,
      "re-convert (converted -> converted) -> refused")
check("V-41", ["BR-03", "FR-10"], "user", "PATCH", f"/api/leads/{uid}/", {"status": "assigned"}, 400,
      "converted -> assigned -> refused (irreversible)")
check("V-42", ["BR-03", "FR-10"], "user", "PUT", f"/api/leads/{uid}/",
      {"first_name": "Uma", "email": "seed.user.lead@example.com", "status": "in process"}, 400,
      "converted -> in process via PUT -> refused")
check("V-43", ["BR-03", "FR-10"], "user", "PATCH", f"/api/leads/{uid}/", {"is_converted": True}, 400,
      "re-convert via is_converted flag -> refused")
s4, d4 = call("user", "GET", f"/api/opportunities/?limit=100")
results.append({"id": "V-43b", "rules": ["BR-03"], "actor": "user", "request": "GET /api/opportunities/",
                "body": None, "expected_status": 200, "observed_status": s4,
                "observed_body": json.dumps({"opportunities_count": d4.get("opportunities_count"), "names": [o.get("name") for o in d4.get("opportunities", [])]})[:400],
                "note": "after the refused re-conversions the USER still sees exactly one deal (no duplicate)",
                "result": "PASS" if s4 == 200 and d4.get("opportunities_count") == 1 else "FAIL"})

# BR-02 third condition: same-named account the converter cannot open.
s5, d5 = call("admin", "POST", "/api/accounts/", {"name": "Locked Account Co"})
results.append({"id": "V-44a", "rules": ["BR-02"], "actor": "admin", "request": "POST /api/accounts/",
                "body": {"name": "Locked Account Co"}, "expected_status": 200, "observed_status": s5,
                "observed_body": json.dumps(d5)[:300], "note": "setup: ADMIN-only account",
                "result": "PASS" if s5 in (200, 201) else "FAIL"})
s6, d6 = call("user", "POST", "/api/leads/", {"first_name": "Locked", "email": email("locked"),
                                              "company_name": "Locked Account Co"})
lid = d6.get("id") if isinstance(d6, dict) else None
check("V-44", ["BR-02", "FR-11"], "user", "PATCH", f"/api/leads/{lid}/", {"status": "converted"}, 400,
      "USER converts into an existing account they cannot open -> refused")
check("V-45", ["BR-02", "FR-11"], "admin", "PATCH", f"/api/leads/{lid}/", {"status": "converted"}, 200,
      "ADMIN converts the same lead -> allowed (admin can open the account)")

# Delete: creator/admin only; an assignee may edit but not delete.
s7, d7 = call("user", "POST", "/api/leads/", {"first_name": "Shared", "email": email("shared"),
                                              "assigned_to": [SEED["users"]["user2"]["profile_id"]]})
sid = d7.get("id") if isinstance(d7, dict) else None
check("V-46", ["BR-02", "FR-12"], "user2", "PATCH", f"/api/leads/{sid}/", {"status": "closed"}, 200,
      "assignee (USER2) can update the lead")
check("V-47", ["BR-02", "FR-13"], "user2", "DELETE", f"/api/leads/{sid}/", None, 403,
      "assignee cannot delete -> 403")
check("V-48", ["BR-02", "FR-13"], "admin", "DELETE", f"/api/leads/{sid}/", None, 200,
      "ADMIN deletes -> 200")

# -------------------------------------------------------------------- output
OUT_DIR.mkdir(parents=True, exist_ok=True)
stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
(OUT_DIR / "api_rule_verification.json").write_text(
    json.dumps({"run_at_utc": stamp, "api": API, "results": results}, indent=2), encoding="utf-8")
lines = [f"# API rule verification (generated by scripts/team/verify_rules.py)", "",
         f"Run at (UTC): {stamp}  |  API: {API}  |  run tag: {RUN}", "",
         "| ID | Rules | Actor | Request | Expected | Observed | Result | Note |",
         "|---|---|---|---|---|---|---|---|"]
for r in results:
    lines.append(f"| {r['id']} | {', '.join(r['rules'])} | {r['actor']} | `{r['request']}` | "
                 f"{r['expected_status']} | {r['observed_status']} | {r['result']} | {r['note']} |")
lines += ["", "Full request bodies and response bodies: api_rule_verification.json"]
(OUT_DIR / "api_rule_verification.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
fails = [r["id"] for r in results if r["result"] == "FAIL"]
print(f"{len(results)} checks, {len(fails)} FAIL: {fails}")
sys.exit(0)
