"""BR-03 state-transition tests at API level (W2, PATCH / PUT).

States: assigned, in process, recycled, closed, converted (terminal).
  * every allowed change: 4 x 3 among the open states + 4 x (-> converted)
  * disallowed transitions: only OUT OF converted (as at unit level, where
    converted is the only state with disallowed transitions): re-convert
    (status / is_converted / PUT), converted -> each open state, -> "" (PATCH)
    and -> assigned (PUT) = 9 tests.
  * NOT a transition: open state -> "won" is an enum-validation EP case (the
    target value is outside the status enum, so there is no target state);
    it is kept here because it reads the lead back like the transition tests.
  * blank / null status from an open state is ACCEPTED (DEF-A2-015 /
    DEF-A1-002, test_weaknesses.py::test_def015_blank_status_rejected).
After every request the lead (and for conversions the Account / Contact /
Opportunity) is read back.
"""

import itertools

import pytest

import a2lib
from a2lib import check_contract, lead_detail

OPEN = ["assigned", "in process", "recycled", "closed"]
pytestmark = [pytest.mark.api, pytest.mark.state_transition, pytest.mark.w2, pytest.mark.BR_03]


def _opp_ids_for_account(admin, account_id):
    r = admin.get("/api/opportunities/", params={"limit": 1000})
    assert r.status == 200, r
    return [o["id"] for o in r.json["opportunities"] if (o.get("account") or {}).get("id") == account_id]


@pytest.mark.FR_08
@pytest.mark.parametrize("src,dst", [p for p in itertools.permutations(OPEN, 2)],
                         ids=lambda s: s.replace(" ", "_"))
def test_allowed_open_to_open(src, dst, user, make_lead):
    lead_id, _, _ = make_lead(user, tag="st", status=src)
    r = user.patch(f"/api/leads/{lead_id}/", {"status": dst})
    check_contract("leads_partial_update", r)
    assert r.status == 200 and r.json["message"] == "Lead updated Successfully", r
    _, lead = lead_detail(user, lead_id)
    assert lead["status"] == dst
    # list read-back: closed leads are in close_leads, others in open_leads
    rows = a2lib.search_leads(user, lead["email"])
    assert [x["status"] for x in rows] == [dst]


@pytest.mark.FR_10
@pytest.mark.parametrize("src", OPEN, ids=lambda s: s.replace(" ", "_"))
def test_allowed_open_to_converted(src, user, admin, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="sc", status=src, opportunity_amount="2500.00", probability=40)
    r = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    check_contract("leads_partial_update", r)
    assert r.status == 200 and r.json["message"] == "Lead Converted Successfully", r
    tracker.conversion(r.json)
    _, lead = lead_detail(user, lead_id)
    assert lead["status"] == "converted"
    assert a2lib.search_leads(user, body["email"]) == []  # converted leaves both lists
    acc = admin.get(f"/api/accounts/{r.json['account_id']}/", op="accounts_retrieve")
    con = admin.get(f"/api/contacts/{r.json['contact_id']}/", op="contacts_retrieve")
    opp = admin.get(f"/api/opportunities/{r.json['opportunity_id']}/", op="opportunities_retrieve")
    for resp, op in ((acc, "accounts_retrieve"), (con, "contacts_retrieve"), (opp, "opportunities_retrieve")):
        assert resp.status == 200, resp
        check_contract(op, resp)
    assert acc.json["account_obj"]["name"] == body["company_name"]
    assert con.json["contact_obj"]["email"] == body["email"]
    assert opp.json["opportunity_obj"]["account"]["id"] == r.json["account_id"]
    assert _opp_ids_for_account(admin, r.json["account_id"]) == [r.json["opportunity_id"]]


@pytest.mark.FR_09
@pytest.mark.ep
@pytest.mark.parametrize("src", OPEN, ids=lambda s: s.replace(" ", "_"))
def test_enum_validation_open_status_to_unknown_value(src, user, make_lead):
    """EP (invalid enum value), not a disallowed transition: "won" is no state."""
    lead_id, _, _ = make_lead(user, tag="su", status=src)
    _, before = lead_detail(user, lead_id)
    r = user.patch(f"/api/leads/{lead_id}/", {"status": "won"})
    check_contract("leads_partial_update", r)
    assert r.status == 400 and "status" in r.json["errors"], r
    _, after = lead_detail(user, lead_id)
    assert after == before


@pytest.fixture
def converted_lead(user, admin, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="cv", status="in process")
    r = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    assert r.status == 200, r
    tracker.conversion(r.json)
    return lead_id, body, r.json


@pytest.mark.FR_10
@pytest.mark.parametrize("variant", ["patch_status", "patch_is_converted", "put_status"])
def test_disallowed_reconvert(variant, converted_lead, user, admin):
    lead_id, body, conv = converted_lead
    _, before = lead_detail(user, lead_id)
    if variant == "patch_status":
        r = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    elif variant == "patch_is_converted":
        r = user.patch(f"/api/leads/{lead_id}/", {"is_converted": True})
    else:
        r = user.put(f"/api/leads/{lead_id}/", dict(body, status="converted"))
    check_contract("leads_update" if variant == "put_status" else "leads_partial_update", r)
    assert r.status == 400, r
    assert any("already converted" in m for m in r.json["errors"]["status"]), r
    _, after = lead_detail(user, lead_id)
    assert after == before
    # no 2nd deal / account
    assert _opp_ids_for_account(admin, conv["account_id"]) == [conv["opportunity_id"]]


@pytest.mark.FR_10
@pytest.mark.parametrize("dst", OPEN + [""], ids=lambda s: (s or "blank").replace(" ", "_"))
def test_disallowed_converted_to_other(dst, converted_lead, user, admin):
    lead_id, _, conv = converted_lead
    _, before = lead_detail(user, lead_id)
    r = user.patch(f"/api/leads/{lead_id}/", {"status": dst})
    check_contract("leads_partial_update", r)
    assert r.status == 400 and "cannot be changed back" in r.json["errors"]["status"][0], r
    _, after = lead_detail(user, lead_id)
    assert after == before and after["status"] == "converted"
    assert _opp_ids_for_account(admin, conv["account_id"]) == [conv["opportunity_id"]]


@pytest.mark.FR_10
def test_disallowed_converted_to_assigned_via_put(converted_lead, user):
    lead_id, body, _ = converted_lead
    _, before = lead_detail(user, lead_id)
    r = user.put(f"/api/leads/{lead_id}/", dict(body, status="assigned"))
    check_contract("leads_update", r)
    assert r.status == 400 and "status" in r.json["errors"], r
    _, after = lead_detail(user, lead_id)
    assert after == before


@pytest.mark.FR_06
def test_initial_state_converted_on_create(user, admin, tracker):
    """Create directly in the terminal state (allowed: no prior state)."""
    tok = a2lib.new_token()
    body = a2lib.base_body(tok, "ci", status="converted")
    r = user.post("/api/leads/", body)
    check_contract("leads_create", r)
    assert r.status == 200 and r.json["message"] == "Lead Converted Successfully", r
    tracker.lead(r.json["id"])
    tracker.conversion(r.json)
    _, lead = lead_detail(user, r.json["id"])
    assert lead["status"] == "converted"
    assert _opp_ids_for_account(admin, r.json["account_id"]) == [r.json["opportunity_id"]]
