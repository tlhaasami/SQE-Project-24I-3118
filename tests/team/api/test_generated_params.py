"""EP + 3-point BVA on every query parameter of GET /api/leads/ and on the
{id} path parameter of GET / PATCH / PUT / DELETE /api/leads/{id}/.

Values and expected outcomes come from tools/datagen/out/*.json only.
"""

import datetime as dt
import uuid

import pytest

import a2lib
from a2lib import check_contract, error_fields, lead_detail


@pytest.fixture
def list_set(user, seed, make_lead):
    """Three leads of USER sharing one token: assigned (source call, assigned to
    USER), in process, closed."""
    tok = a2lib.new_token()
    me = seed["users"]["user"]["profile_id"]
    a, _, _ = make_lead(user, tok=tok, tag="la", status="assigned", source="call", assigned_to=[me])
    b, _, _ = make_lead(user, tok=tok, tag="lb", status="in process")
    c, _, _ = make_lead(user, tok=tok, tag="lc", status="closed")
    return tok, {"assigned": a, "in process": b, "closed": c}


def _rows(body):
    return body["open_leads"]["open_leads"] + body["close_leads"]["close_leads"]


@pytest.mark.w1
@pytest.mark.w2
@pytest.mark.parametrize("case", a2lib.params_from("leads_list", pytest))
def test_list_query_param(case, user, seed, list_set, resolve):
    tok, ids = list_set
    field = case["field"]
    value = tok if case["value"] == "$token" else resolve(case["value"], tok[:8], user)
    params = {field: value}
    if field not in ("search", "email"):
        params["search"] = tok  # confine the result to this test's three leads
    if field not in ("limit", "offset"):
        params["limit"] = 1000  # a blank filter must still show all three on one page
    r = user.get("/api/leads/", params=params, op="leads_list")
    check_contract("leads_list", r)
    if case["expected"] == "reject":
        assert r.status == 400, r
        assert field in error_fields(r.json), r
        return
    assert r.status == 200, r
    rows = _rows(r.json)
    mine = {x["id"] for x in rows} & set(ids.values())
    open_count = r.json["open_leads"]["leads_count"]
    if field == "limit":
        eff = 10 if case["effect"] == "default" else min(int(value), 1000)
        assert len(r.json["open_leads"]["open_leads"]) == min(eff, open_count)
        assert open_count == 2 and r.json["close_leads"]["leads_count"] == 1
    elif field == "offset":
        off = 0 if case["effect"] == "default" else int(value)
        assert len(r.json["open_leads"]["open_leads"]) == max(0, min(10, open_count - off))
    elif field == "status":
        if case["effect"] == "ignore":
            assert mine == set(ids.values()), "unknown status must not filter"
        else:
            assert all(x["status"] == value for x in rows)
            assert mine == {ids[value]} if value in ids else mine == set()
    elif field == "source":
        if case["effect"] == "empty":
            assert rows == []
        else:
            assert all(x["source"] == value for x in rows)
            assert mine == ({ids["assigned"]} if value == "call" else set())
    elif field in ("search", "email"):
        if case["effect"] == "empty":
            assert rows == []
        else:  # matching token, or blank = no filter: all three (and maybe others when blank)
            assert mine == set(ids.values())
    elif field == "assigned_to":
        if case["effect"] == "empty":
            assert rows == []
        else:
            assert mine == {ids["assigned"]}
    elif field == "tags":
        # A profile id is a well-formed UUID that is no tag: matches nothing.
        assert rows == []
    elif field in ("created_at__gte", "created_at__lte"):
        if value:
            day = dt.date.fromisoformat(value)
            for x in rows:
                created = dt.date.fromisoformat(x["created_at"][:10])
                assert created >= day if field.endswith("gte") else created <= day
        today = dt.datetime.now(dt.timezone.utc).date()
        if not value or (field.endswith("lte") and dt.date.fromisoformat(value) >= today):
            assert mine == set(ids.values())


PATH_OPS = ["leads_retrieve", "leads_partial_update", "leads_update", "leads_destroy"]


def _path_cases():
    out = []
    for op in PATH_OPS:
        out += a2lib.params_from(op, pytest, where=lambda c: c["location"] == "path")
    return out


@pytest.mark.w2
@pytest.mark.BR_02
@pytest.mark.FR_12
@pytest.mark.parametrize("case", _path_cases())
def test_path_id(case, user, admin, make_lead):
    own, own_body, _ = make_lead(user, tag="po", status="assigned", probability=10)
    foreign, _, _ = make_lead(admin, tag="pf", status="assigned", probability=10)
    lead_id = {"$own_lead": own, "$foreign_lead": foreign, "$random_uuid": str(uuid.uuid4())}.get(
        case["value"], case["value"])
    method = case["method"]
    body = {"probability": 42} if method in ("PATCH", "PUT") else None
    _, before_own = lead_detail(admin, own)
    _, before_foreign = lead_detail(admin, foreign)
    r = user.call(method, f"/api/leads/{lead_id}/", body, op=case["operation"])
    check_contract(case["operation"], r)
    assert r.status == case["expected_status"], r
    if case["class"] == "malformed":
        assert "text/html" in r.ctype  # Django's own 404 page (DEF-A2-006)
    elif case["expected"] == "reject":
        assert r.json == {"detail": "No Lead matches the given query."}
    # read back
    _, after_foreign = lead_detail(admin, foreign)
    assert after_foreign == before_foreign, "foreign lead changed"
    _, after_own = lead_detail(admin, own)
    if case["expected"] == "reject":
        assert after_own == before_own
    elif method == "DELETE":
        assert after_own is None and admin.get(f"/api/leads/{own}/").status == 404
    elif method in ("PATCH", "PUT"):
        assert after_own["probability"] == 42
    else:
        assert r.json["lead_obj"]["id"] == own and r.json["lead_obj"]["email"] == own_body["email"]
