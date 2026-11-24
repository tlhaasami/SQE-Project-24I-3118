"""Documented status codes of the supporting read-back endpoints (accounts /
contacts / opportunities created by a conversion)."""

import uuid

import pytest

from a2lib import Client, check_contract

pytestmark = [pytest.mark.api, pytest.mark.w2, pytest.mark.FR_10]

OPS = [("accounts_retrieve", "/api/accounts/{}/"), ("contacts_retrieve", "/api/contacts/{}/"),
       ("opportunities_retrieve", "/api/opportunities/{}/")]


@pytest.mark.parametrize("op,path", OPS, ids=[o[0] for o in OPS])
def test_supporting_read_codes(op, path, user, admin, make_lead, tracker):
    lead_id, _, _ = make_lead(user, tag="sr", status="assigned")
    conv = user.patch(f"/api/leads/{lead_id}/", {"status": "converted"})
    assert conv.status == 200, conv
    tracker.conversion(conv.json)
    rid = conv.json[{"accounts_retrieve": "account_id", "contacts_retrieve": "contact_id",
                     "opportunities_retrieve": "opportunity_id"}[op]]
    ok = user.get(path.format(rid), op=op)
    check_contract(op, ok)
    assert ok.status == 200, ok
    missing = user.get(path.format(uuid.uuid4()), op=op)
    check_contract(op, missing)
    assert missing.status == 404, missing
    anon = Client("anon").get(path.format(rid), op=op)
    check_contract(op, anon)
    assert anon.status == 403, anon
