"""Decision-table tests at API level.

DT-1 (BR-02a) access to a lead: conditions C1 actor is ADMIN, C2 actor created
the lead, C3 actor is an assignee; actions GET / PATCH / DELETE.
    allowed(GET, PATCH) = C1 or C2 or C3 ; allowed(DELETE) = C1 or C2
    visible but not deletable -> 403 ; invisible -> 404.
The 4th atomic condition of is_org_admin (user.is_superuser) cannot be set
through the API for the team org (no superuser token): covered at unit level.

DT-2 (BR-02b) conversion precondition: C1 lead already converted, C2 lead has
an e-mail after the save, C3 a same-named Account exists that the converter
cannot open (C3 is false for an ADMIN, who can open every account).
    convert iff not C1 and C2 and not C3.
"""

import pytest

import a2lib
from a2lib import check_contract, lead_detail

pytestmark = [pytest.mark.api, pytest.mark.decision_table, pytest.mark.BR_02, pytest.mark.w2]

# rule id, actor, creator, assigned actor?  -> expected GET, PATCH, DELETE
DT1 = [
    ("R1", "admin", "admin", False, 200, 200, 200),
    ("R2", "admin", "admin", True, 200, 200, 200),
    ("R3", "admin", "user", True, 200, 200, 200),
    ("R4", "admin", "user", False, 200, 200, 200),
    ("R5", "user", "user", True, 200, 200, 200),
    ("R6", "user", "user", False, 200, 200, 200),
    ("R7", "user", "admin", True, 200, 200, 403),
    ("R8", "user", "admin", False, 404, 404, 404),
]
ACTIONS = ["GET", "PATCH", "DELETE"]


@pytest.mark.FR_03
@pytest.mark.FR_12
@pytest.mark.FR_13
@pytest.mark.parametrize("rule", DT1, ids=[r[0] for r in DT1])
@pytest.mark.parametrize("action", ACTIONS)
def test_dt1_access(rule, action, users, seed, make_lead):
    rid, actor, creator, assigned, exp_get, exp_patch, exp_del = rule
    over = {"status": "assigned", "probability": 10}
    if assigned:
        over["assigned_to"] = [seed["users"][actor]["profile_id"]]
    lead_id, _, _ = make_lead(users[creator], tag=f"dt1{rid.lower()}", **over)
    admin = users["admin"]
    _, before = lead_detail(admin, lead_id)
    client = users[actor]
    expected = {"GET": exp_get, "PATCH": exp_patch, "DELETE": exp_del}[action]
    if action == "GET":
        r = client.get(f"/api/leads/{lead_id}/", op="leads_retrieve")
        check_contract("leads_retrieve", r)
    elif action == "PATCH":
        r = client.patch(f"/api/leads/{lead_id}/", {"probability": 77})
        check_contract("leads_partial_update", r)
    else:
        r = client.delete(f"/api/leads/{lead_id}/")
        check_contract("leads_destroy", r)
    assert r.status == expected, r
    # read back as ADMIN (sees everything)
    rb, after = lead_detail(admin, lead_id)
    if action == "DELETE" and expected == 200:
        assert rb.status == 404
    elif action == "PATCH" and expected == 200:
        assert after["probability"] == 77
    else:
        assert after == before
    if expected == 403:
        assert r.json == {"error": True, "errors": "you don't have permission to delete this lead"}
    if expected == 404:
        assert r.json == {"detail": "No Lead matches the given query."}
    if action == "GET" and expected == 200:
        assert r.json["lead_obj"]["id"] == lead_id


# rule, converter, already converted, e-mail after save, foreign same-named account
DT2 = [
    ("R1", "user", False, True, False, 200, None),
    ("R2", "user", False, False, False, 400, "email"),
    ("R3", "user", False, True, True, 400, "status"),
    ("R4", "user", False, False, True, 400, None),
    ("R5", "user", True, True, False, 400, "status"),
    ("R6", "admin", False, True, True, 200, None),
    ("R7", "admin", False, False, False, 400, "email"),
    ("R8", "admin", True, True, False, 400, "status"),
]


def _opps_named(admin, tok):
    r = admin.get("/api/opportunities/", params={"limit": 1000})
    assert r.status == 200, r
    return sorted(o["id"] for o in r.json["opportunities"] if tok in (o.get("name") or ""))


@pytest.mark.FR_10
@pytest.mark.FR_11
@pytest.mark.parametrize("rule", DT2, ids=[r[0] for r in DT2])
def test_dt2_conversion(rule, users, make_lead, tracker):
    rid, converter, already, has_email, foreign_acc, expected, err_field = rule
    admin, client = users["admin"], users[converter]
    tok = a2lib.new_token()
    company = f"A2Acc {tok}"
    existing_account = None
    if foreign_acc:  # an Account the USER cannot open (created by ADMIN, not assigned)
        a = admin.post("/api/accounts/", {"name": company}, op="accounts_create")
        assert a.status in (200, 201), a
        existing_account = a.json.get("id") or (a.json.get("account_obj") or {}).get("id")
        assert existing_account, a
        tracker.accounts.append(existing_account)
    lead_id, body, _ = make_lead(client, tok=tok, tag=f"dt2{rid.lower()}", company_name=company,
                                 status="in process", **({} if has_email else {"email": None}))
    if already:
        r0 = client.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
        assert r0.status == 200, r0
        tracker.conversion(r0.json)
    _, before = lead_detail(admin, lead_id)
    opps_before = _opps_named(admin, tok)
    r = client.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    check_contract("leads_partial_update", r)
    assert r.status == expected, r
    _, after = lead_detail(admin, lead_id)
    if expected == 200:
        tracker.conversion(r.json)
        assert after["status"] == "converted"
        if existing_account:  # ADMIN converts into the existing same-named account
            assert r.json["account_id"] == existing_account
    else:
        if err_field:
            assert err_field in r.json["errors"], r
        assert after == before
        assert _opps_named(admin, tok) == opps_before  # no deal created by the refusal
