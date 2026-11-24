"""Repeated requests must not create duplicates (BR-04, FR-05, FR-10)."""

import threading

import pytest
import requests

import a2lib
from a2lib import API, check_contract, lead_detail

pytestmark = [pytest.mark.api]


def _exact(rows, email):
    return [x for x in rows if (x.get("email") or "").lower() == email.lower()]


@pytest.mark.w1
@pytest.mark.BR_04
@pytest.mark.FR_05
@pytest.mark.parametrize("variant", ["same_request", "upper_case", "other_member_admin", "mixed_case_user2"])
def test_repeated_create_same_email(variant, users, tracker):
    user, admin = users["user"], users["admin"]
    tok = a2lib.new_token()
    body = a2lib.base_body(tok, "dup")
    r1 = user.post("/api/leads/", body)
    assert r1.status == 200, r1
    tracker.lead(r1.json["id"])
    second = dict(body)
    sender = user
    if variant == "upper_case":
        second["email"] = body["email"].upper()
    elif variant == "other_member_admin":
        sender = admin
    elif variant == "mixed_case_user2":
        sender, second["email"] = users["user2"], body["email"].title()
    r2 = sender.post("/api/leads/", second)
    check_contract("leads_create", r2)
    assert r2.status == 400, r2
    assert r2.json["errors"]["email"] == ["Another lead in this organisation already uses that email address."]
    assert len(_exact(a2lib.search_leads(admin, tok), body["email"])) == 1


@pytest.mark.w1
@pytest.mark.BR_04
@pytest.mark.FR_05
def test_concurrent_creates_same_email(seed, admin, tracker):
    """6 simultaneous POSTs with one e-mail: exactly one lead (DB constraint wins the race)."""
    tok = a2lib.new_token()
    body = a2lib.base_body(tok, "race")
    hdr = {"Authorization": f"Bearer {seed['users']['user']['access']}"}
    results = []

    def go():
        r = requests.post(f"{API}/api/leads/", json=body, headers=hdr, timeout=60)
        results.append((r.status_code, r.json() if r.headers.get("Content-Type", "").startswith("application/json") else r.text[:200]))

    threads = [threading.Thread(target=go) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    for status, data in results:
        if status == 200:
            tracker.lead(data["id"])
    statuses = sorted(s for s, _ in results)
    assert statuses.count(200) == 1, results
    assert statuses.count(400) == 5, results
    for status, data in results:
        if status == 400:
            assert "email" in data["errors"]
    assert len(_exact(a2lib.search_leads(admin, tok), body["email"])) == 1


@pytest.mark.w2
@pytest.mark.BR_03
@pytest.mark.FR_10
def test_reconvert_twice_creates_one_deal(user, admin, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="rc", status="assigned", opportunity_amount="900.00")
    r1 = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    assert r1.status == 200, r1
    tracker.conversion(r1.json)
    for _ in range(3):
        r = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
        check_contract("leads_partial_update", r)
        assert r.status == 400, r
    opps = admin.get("/api/opportunities/", params={"limit": 1000}).json["opportunities"]
    mine = [o for o in opps if (o.get("account") or {}).get("id") == r1.json["account_id"]]
    assert [o["id"] for o in mine] == [r1.json["opportunity_id"]]
    accs = admin.get("/api/accounts/", params={"limit": 1000})
    assert accs.status == 200
    names = [a for a in (accs.json.get("active_accounts", {}).get("open_accounts")
                         or accs.json.get("accounts") or []) if a.get("name") == body["company_name"]]
    assert len(names) <= 1


@pytest.mark.w2
@pytest.mark.FR_08
def test_repeated_identical_patch_is_idempotent(user, make_lead):
    lead_id, _, _ = make_lead(user, tag="ip", status="assigned", probability=10)
    states = []
    for _ in range(3):
        r = user.patch(f"/api/leads/{lead_id}/", {"status": "closed", "probability": 5})
        assert r.status == 200, r
        _, lead = lead_detail(user, lead_id)
        states.append(a2lib.strip(lead))
    assert states[0] == states[1] == states[2]
    assert states[0]["status"] == "closed" and states[0]["probability"] == 5


@pytest.mark.w2
@pytest.mark.FR_13
def test_repeated_delete(user, make_lead):
    lead_id, _, _ = make_lead(user, tag="rd")
    r1 = user.delete(f"/api/leads/{lead_id}/")
    assert r1.status == 200 and r1.json == {"error": False, "message": "Lead deleted Successfully"}, r1
    r2 = user.delete(f"/api/leads/{lead_id}/")
    check_contract("leads_destroy", r2)
    assert r2.status == 404, r2
    assert user.get(f"/api/leads/{lead_id}/").status == 404


@pytest.mark.w1
@pytest.mark.BR_04
def test_patch_own_email_case_change_is_not_a_duplicate(user, make_lead):
    lead_id, body, _ = make_lead(user, tag="own")
    r = user.patch(f"/api/leads/{lead_id}/", {"email": body["email"].upper()})
    assert r.status == 200, r
    _, lead = lead_detail(user, lead_id)
    assert lead["email"].lower() == body["email"].lower()
