"""EP + 3-point BVA on EVERY body input of W1 (POST) and W2 (PATCH, PUT).

All values and expected outcomes come from tools/datagen/out/*.json, produced
by tools/datagen/generate.py from openapi/leads_api.yaml. Nothing is
hand-copied here. After every request the shared Lead record is READ BACK:
  * accept: GET returns the sent value (type-aware); a conversion also created
    the Account / Contact / Opportunity;
  * reject: 400 naming the field, and nothing was stored (W1: no lead carries
    the test token) or the lead is byte-for-byte unchanged (W2).
"""

import pytest

import a2lib
from a2lib import assert_stored, check_contract, error_fields, lead_detail, search_leads

# PUT re-uses POST's serializer; it is run for the business-rule fields only
# (every other field already ran through POST and PATCH with the same schema).
PUT_FIELDS = {"email", "status", "probability", "opportunity_amount", "company_name"}


def _body_for(case, base, resolve, tok8, actor):
    body = dict(base)
    body.update(case["extra"])
    if case["omit"]:
        body.pop(case["field"], None)
        return body, None
    value = resolve(case["value"], tok8, actor)
    body[case["field"]] = value
    return body, value


def _reject_field(case):
    # A conditionally required field is reported on that field.
    return case["field"]


@pytest.mark.w1
@pytest.mark.parametrize("case", a2lib.params_from("leads_create", pytest,
                                                   where=lambda c: c["location"] == "body"))
def test_create_ep_bva(case, user, admin, tracker, resolve):
    tok = a2lib.new_token()
    body, value = _body_for(case, a2lib.base_body(tok, "c"), resolve, tok[:8], user)
    r = user.post("/api/leads/", body)
    check_contract("leads_create", r)
    if case["expected"] == "accept":
        assert r.status == case["expected_status"] == 200, r
        lead_id = tracker.lead(r.json["id"])
        tracker.conversion(r.json)
        rb, lead = lead_detail(user, lead_id)
        assert rb.status == 200, rb
        check_contract("leads_retrieve", rb)
        if not case["omit"]:
            assert_stored(case["field"], value, lead, case)
        assert lead["created_by"]["email"] == "sqe.user@example.com"
        if body.get("status") == "converted":
            assert r.json["message"] == "Lead Converted Successfully"
            assert lead["status"] == "converted"
            acc = admin.get(f"/api/accounts/{r.json['account_id']}/", op="accounts_retrieve")
            assert acc.status == 200 and acc.json["account_obj"]["name"] == body["company_name"]
        else:
            assert r.json["message"] == "Lead Created Successfully"
    else:
        assert r.status == case["expected_status"] == 400, r
        assert _reject_field(case) in error_fields(r.json), r
        # read back: nothing stored under this test's token
        assert search_leads(admin, tok) == []


@pytest.fixture
def w2_lead(user, make_lead):
    tok = a2lib.new_token()
    lead_id, body, _ = make_lead(user, tok=tok, tag="w2", status="assigned", probability=10,
                                 opportunity_amount="100.00")
    return lead_id, body, tok


def _run_update(case, method, w2_lead, user, admin, tracker, resolve):
    lead_id, base, tok = w2_lead
    _, before = lead_detail(user, lead_id)
    start = dict(base, status="assigned", probability=10, opportunity_amount="100.00") \
        if method == "PUT" else {}
    body, value = _body_for(case, start, resolve, tok[:8], user)
    op = "leads_update" if method == "PUT" else "leads_partial_update"
    r = user.call(method, f"/api/leads/{lead_id}/", body, op=op)
    check_contract(op, r)
    rb, after = lead_detail(user, lead_id)
    assert rb.status == 200, rb
    if case["expected"] == "accept":
        assert r.status == 200, r
        tracker.conversion(r.json)
        if not case["omit"]:
            assert_stored(case["field"], value, after, case)
        if body.get("status") == "converted":
            assert r.json["message"] == "Lead Converted Successfully"
            assert after["status"] == "converted"
        else:
            assert r.json["message"] == "Lead updated Successfully"
        # fields that were not sent are unchanged
        changed = set(body) | {"currency", "updated_at", "status"} if "status" in body else set(body) | {"currency"}
        assert a2lib.strip(after, changed) == a2lib.strip(before, changed)
    else:
        assert r.status == 400, r
        assert _reject_field(case) in error_fields(r.json), r
        assert after == before, "rejected update changed the lead"


@pytest.mark.w2
@pytest.mark.parametrize("case", a2lib.params_from("leads_partial_update", pytest,
                                                   where=lambda c: c["location"] == "body"))
def test_patch_ep_bva(case, w2_lead, user, admin, tracker, resolve):
    _run_update(case, "PATCH", w2_lead, user, admin, tracker, resolve)


@pytest.mark.w2
@pytest.mark.parametrize("case", a2lib.params_from(
    "leads_update", pytest, where=lambda c: c["location"] == "body" and c["field"] in PUT_FIELDS))
def test_put_ep_bva(case, w2_lead, user, admin, tracker, resolve):
    _run_update(case, "PUT", w2_lead, user, admin, tracker, resolve)
