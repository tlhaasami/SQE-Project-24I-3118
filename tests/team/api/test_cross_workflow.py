"""Cross-workflow checks on the shared Lead record (W1 creates, W2 changes)."""

from decimal import Decimal

import pytest

import a2lib
from a2lib import check_contract, lead_detail

pytestmark = [pytest.mark.api, pytest.mark.cross, pytest.mark.w1, pytest.mark.w2]


def _in_list(client, lead_id, email):
    rows = a2lib.search_leads(client, email)
    return [x for x in rows if x["id"] == lead_id]


@pytest.mark.FR_01
@pytest.mark.FR_08
@pytest.mark.BR_01
def test_x1_w2_update_by_admin_reflects_in_w1_readback(user, admin, make_lead):
    """USER creates (W1); ADMIN changes status/probability/amount (W2); USER reads back."""
    lead_id, body, _ = make_lead(user, tag="x1", status="assigned", probability=20,
                                 opportunity_amount="1000.00")
    r = admin.patch(f"/api/leads/{lead_id}/", {"status": "in process", "probability": 60,
                                               "opportunity_amount": "2500.50"})
    assert r.status == 200, r
    _, lead = lead_detail(user, lead_id)
    assert (lead["status"], lead["probability"], Decimal(lead["opportunity_amount"])) == \
        ("in process", 60, Decimal("2500.50"))
    assert lead["created_by"]["email"] == "sqe.user@example.com"
    row = _in_list(user, lead_id, body["email"])
    assert len(row) == 1 and row[0]["status"] == "in process" and row[0]["probability"] == 60


@pytest.mark.FR_10
@pytest.mark.BR_03
def test_x2_w1_lead_converted_by_w2_creates_records_from_its_fields(user, admin, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="x2", status="assigned", probability=35,
                                 opportunity_amount="4200.00", currency="USD")
    r = admin.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    assert r.status == 200, r
    tracker.conversion(r.json)
    _, lead = lead_detail(user, lead_id)
    assert lead["status"] == "converted"
    assert _in_list(user, lead_id, body["email"]) == []  # gone from W1's list
    acc = admin.get(f"/api/accounts/{r.json['account_id']}/").json["account_obj"]
    con = admin.get(f"/api/contacts/{r.json['contact_id']}/").json["contact_obj"]
    opp = admin.get(f"/api/opportunities/{r.json['opportunity_id']}/").json["opportunity_obj"]
    assert acc["name"] == body["company_name"]
    assert con["email"] == body["email"] and con["first_name"] == body["first_name"]
    assert opp["account"]["id"] == acc["id"]
    if opp.get("amount") is not None:
        assert Decimal(str(opp["amount"])) == Decimal("4200.00")
    if opp.get("probability") is not None:
        assert opp["probability"] == 35


@pytest.mark.BR_04
@pytest.mark.FR_05
def test_x3_converted_lead_still_blocks_its_email_in_w1(user, admin, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="x3")
    r = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    assert r.status == 200, r
    tracker.conversion(r.json)
    r2 = admin.post("/api/leads/", dict(body, first_name="Again"))
    check_contract("leads_create", r2)
    assert r2.status == 400 and "email" in r2.json["errors"], r2


@pytest.mark.FR_08
def test_x4_w2_close_moves_lead_between_w1_lists(user, make_lead):
    lead_id, body, _ = make_lead(user, tag="x4", status="assigned")
    r = user.get("/api/leads/", params={"search": body["email"]})
    assert [x["id"] for x in r.json["open_leads"]["open_leads"]] == [lead_id]
    assert user.patch(f"/api/leads/{lead_id}/", {"status": "closed"}).status == 200
    r = user.get("/api/leads/", params={"search": body["email"]})
    assert r.json["open_leads"]["open_leads"] == []
    assert [x["id"] for x in r.json["close_leads"]["close_leads"]] == [lead_id]
    assert user.patch(f"/api/leads/{lead_id}/", {"status": "recycled"}).status == 200
    r = user.get("/api/leads/", params={"search": body["email"]})
    assert [x["id"] for x in r.json["open_leads"]["open_leads"]] == [lead_id]


@pytest.mark.BR_04
@pytest.mark.FR_05
def test_x5_w2_email_change_frees_old_email_for_w1(user, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="x5")
    old = body["email"]
    new = old.replace("a2.x5.", "a2.x5new.")
    assert user.patch(f"/api/leads/{lead_id}/", {"email": new}).status == 200
    r_new = user.post("/api/leads/", dict(body, email=new.upper()))
    assert r_new.status == 400, r_new
    r_old = user.post("/api/leads/", dict(body, email=old))
    assert r_old.status == 200, r_old
    tracker.lead(r_old.json["id"])


@pytest.mark.FR_11
@pytest.mark.BR_02
def test_x6_w1_lead_without_email_needs_email_before_w2_conversion(user, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="x6", email=None)
    r1 = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    assert r1.status == 400 and "email" in r1.json["errors"], r1
    _, lead = lead_detail(user, lead_id)
    assert lead["status"] != "converted" and lead["email"] in (None, "")
    email = f"a2.x6.{a2lib.new_token()}@example.com"
    r2 = user.patch(f"/api/leads/{lead_id}/", {"status": "converted", "email": email})
    assert r2.status == 200, r2
    tracker.conversion(r2.json)
    _, lead = lead_detail(user, lead_id)
    assert lead["status"] == "converted" and lead["email"] == email


@pytest.mark.FR_03
@pytest.mark.FR_12
def test_x7_w1_lead_assigned_to_user2_is_w2_editable_by_user2(user, user2, seed, make_lead):
    lead_id, body, _ = make_lead(user, tag="x7", status="assigned",
                                 assigned_to=[seed["users"]["user2"]["profile_id"]])
    assert user2.patch(f"/api/leads/{lead_id}/", {"status": "in process"}).status == 200
    _, lead = lead_detail(user, lead_id)
    assert lead["status"] == "in process"
    assert user2.delete(f"/api/leads/{lead_id}/").status == 403  # assignee may not delete
    assert user.get(f"/api/leads/{lead_id}/").status == 200
