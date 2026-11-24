"""Unauthenticated / malformed credentials on every endpoint + method (FR-02).

Observed contract: 403 {"detail": "Organization context is required. Please
login again."} (NOT 401; DEF-A2-002). Read-back: nothing created, changed or
deleted.
"""

import pytest

import a2lib
from a2lib import Client, check_contract, lead_detail

pytestmark = [pytest.mark.api, pytest.mark.FR_02]

DETAIL = {"detail": "Organization context is required. Please login again."}


def _creds(seed):
    return {
        "missing": {},
        "malformed_jwt": {"Authorization": "Bearer not.a.valid.jwt"},
        "empty_bearer": {"Authorization": "Bearer"},
        "refresh_token_as_access": {"Authorization": f"Bearer {seed['users']['user']['refresh']}"},
        "wrong_scheme_token": {"Authorization": "Token abc123"},
        "basic_auth": {"Authorization": "Basic YTJ1c2VyOnBhc3M="},
    }


CRED_NAMES = ["missing", "malformed_jwt", "empty_bearer", "refresh_token_as_access",
              "wrong_scheme_token", "basic_auth"]
OPS = [("leads_list", "GET", False), ("leads_create", "POST", False), ("leads_retrieve", "GET", True),
       ("leads_partial_update", "PATCH", True), ("leads_update", "PUT", True),
       ("leads_destroy", "DELETE", True)]


@pytest.mark.parametrize("cred", CRED_NAMES)
@pytest.mark.parametrize("op,method,needs_id", OPS, ids=[o[0] for o in OPS])
def test_bad_credentials(op, method, needs_id, cred, seed, user, admin, make_lead):
    lead_id, body, _ = make_lead(user, tag="au", status="assigned", probability=10)
    _, before = lead_detail(admin, lead_id)
    tok = a2lib.new_token()
    client = Client(f"bad:{cred}", headers=_creds(seed)[cred])
    path = f"/api/leads/{lead_id}/" if needs_id else "/api/leads/"
    payload = {"probability": 99, "status": "closed"} if method in ("PATCH", "PUT") else \
        a2lib.base_body(tok, "anon") if method == "POST" else None
    r = client.call(method, path, payload, op=op)
    check_contract(op, r)
    assert r.status == 403, r
    assert r.json == DETAIL
    assert "WWW-Authenticate" not in r.raw.headers
    # read back
    _, after = lead_detail(admin, lead_id)
    assert after == before
    assert a2lib.search_leads(admin, tok) == []
