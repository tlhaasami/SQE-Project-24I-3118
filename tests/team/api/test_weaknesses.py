"""Endpoint weaknesses (docs/team/defects/DEF-A2-*.md).

Each test asserts the DESIRABLE behaviour and is a strict xfail while the
defect is open: the run stays green, the defect stays visible, and a fix makes
the test XPASS -> the run fails until the defect record is updated. Where the
behaviour is a documentation mismatch the test asserts the observed fact.
"""

import pytest
import yaml

import a2lib
from a2lib import lead_detail

pytestmark = [pytest.mark.api, pytest.mark.weakness]


def xfail(defect, why):
    # strict: a fixed defect XPASSes and fails the run. raises=AssertionError:
    # only the asserted defect counts as the expected failure; a crash,
    # ConnectionError or timeout is reported as a real failure.
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"{defect}: {why}")


@pytest.mark.w1
@pytest.mark.w2
@xfail("DEF-A2-001", "first+last name > 255 chars -> 500 DataError (Activity.entity_name)")
def test_def001_long_full_name_is_400_not_500(user, tracker):
    tok = a2lib.new_token()
    body = a2lib.base_body(tok, "d1", first_name="a" * 200, last_name="b" * 100)
    r = user.post("/api/leads/", body)
    if r.status == 200:
        tracker.lead(r.json["id"])
    assert r.status in (200, 400), r


@pytest.mark.w2
def test_def001_patch_500_but_change_committed_and_lead_undeletable(user, admin, make_lead):
    """Characterisation (passes while the defect exists): the 500 hides a committed write."""
    lead_id, body, _ = make_lead(user, tag="d1p")
    r = user.patch(f"/api/leads/{lead_id}/", {"first_name": "y" * 255})
    _, lead = lead_detail(user, lead_id)
    if r.status == 500:
        assert len(lead["first_name"]) == 255  # persisted despite the error response
        d = admin.delete(f"/api/leads/{lead_id}/")
        assert d.status == 500  # cannot be deleted while the name is that long
        assert admin.get(f"/api/leads/{lead_id}/").status == 200
    # tracker cleanup shortens the name and deletes it
    else:
        pytest.fail(f"DEF-A2-001 no longer reproduces: {r}")


@pytest.mark.FR_02
@xfail("DEF-A2-002", "missing token answered 403 without WWW-Authenticate instead of 401")
def test_def002_missing_token_is_401(anon):
    r = anon.get("/api/leads/", op="leads_list")
    assert r.status == 401 and "WWW-Authenticate" in r.raw.headers


@pytest.mark.w1
@xfail("DEF-A2-003", "unknown assignee id silently dropped (200) instead of 400")
def test_def003_unknown_assignee_rejected(user, tracker):
    tok = a2lib.new_token()
    r = user.post("/api/leads/", a2lib.base_body(tok, "d3", assigned_to=["00000000-0000-4000-8000-000000000000"]))
    if r.status == 200:
        tracker.lead(r.json["id"])
    assert r.status == 400, r


@pytest.mark.w1
@xfail("DEF-A2-004", "empty body creates an anonymous lead")
def test_def004_empty_body_rejected(user, tracker):
    r = user.post("/api/leads/", {})
    if r.status == 200:
        tracker.lead(r.json["id"])
        _, lead = lead_detail(user, r.json["id"])
        assert not any(lead.get(k) for k in ("first_name", "last_name", "email", "company_name", "title"))
    assert r.status == 400, r


@xfail("DEF-A2-005", "id-list 400 errors lack the {error, errors} envelope")
def test_def005_uniform_error_envelope(user):
    r = user.post("/api/leads/", a2lib.base_body(a2lib.new_token(), "d5", assigned_to=["bad"]))
    assert r.status == 400
    assert r.json.get("error") is True and "assigned_to" in r.json.get("errors", {}), r


@xfail("DEF-A2-006", "non-UUID id answers Django's HTML 404 page, not JSON")
def test_def006_json_404_for_malformed_id(user):
    r = user.get("/api/leads/not-a-uuid/")
    assert r.status == 404 and r.json is not None, r


@pytest.mark.FR_12
def test_def007_docs_say_403_code_says_404(user, admin, make_lead):
    """Documentation defect: docs/api/leads.md promises 403 for a same-org lead the
    caller may not open; the API answers 404 (the team test basis follows the code)."""
    doc = (a2lib.REPO / "docs" / "api" / "leads.md").read_text(encoding="utf-8")
    assert "refused with a `403`" in doc
    lead_id, _, _ = make_lead(admin, tag="d7")
    assert user.get(f"/api/leads/{lead_id}/").status == 404


@pytest.mark.w1
@xfail("DEF-A2-008", "website accepts any text, not validated as URL")
def test_def008_website_validated(user, tracker):
    r = user.post("/api/leads/", a2lib.base_body(a2lib.new_token(), "d8", website="not a url at all"))
    if r.status == 200:
        tracker.lead(r.json["id"])
    assert r.status == 400, r


@pytest.mark.w2
@xfail("DEF-A2-009", "PUT conversion demands email in the body although the lead has one")
def test_def009_put_convert_uses_stored_email(user, make_lead, tracker):
    lead_id, body, _ = make_lead(user, tag="d9", status="assigned")
    put_body = {k: v for k, v in body.items() if k != "email"}
    put_body["status"] = "converted"
    r = user.put(f"/api/leads/{lead_id}/", put_body)
    if r.status == 200:
        tracker.conversion(r.json)
    assert r.status == 200, r


@xfail("DEF-A2-010", "invalid paging params silently replaced by defaults")
def test_def010_invalid_limit_rejected(user):
    r = user.get("/api/leads/", params={"limit": -5})
    assert r.status == 400, r


@xfail("DEF-A2-011", "'' accepted for opportunity_amount but refused for probability")
def test_def011_blank_numbers_treated_alike(user, tracker):
    statuses = []
    for field in ("opportunity_amount", "probability"):
        r = user.post("/api/leads/", a2lib.base_body(a2lib.new_token(), "d11", **{field: ""}))
        if r.status == 200:
            tracker.lead(r.json["id"])
        statuses.append(r.status)
    assert statuses[0] == statuses[1], statuses


@xfail("DEF-A2-012", "custom_fields of the wrong type accepted silently")
def test_def012_custom_fields_type_checked(user, tracker):
    r = user.post("/api/leads/", a2lib.base_body(a2lib.new_token(), "d12", custom_fields="not-an-object"))
    if r.status == 200:
        tracker.lead(r.json["id"])
    assert r.status == 400, r


@pytest.mark.parametrize("which", ["repo_schema_yml", "live_schema"])
@xfail("DEF-A2-013", "upstream OpenAPI documents probability as int32 and no 400/403/404")
def test_def013_upstream_schema_matches_behaviour(which, admin):
    if which == "repo_schema_yml":
        doc = yaml.safe_load((a2lib.REPO / "schema.yml").read_text(encoding="utf-8"))
    else:
        r = admin.get("/schema/")
        assert r.status == 200
        doc = yaml.safe_load(r.text)
    ops = doc["paths"]["/api/leads/{id}/"]
    assert "patch" in ops, "PATCH (W2) not documented"
    assert ops["delete"]["responses"].keys() >= {"200", "404"}, ops["delete"]["responses"].keys()
    prob = doc["components"]["schemas"]["LeadCreateSwaggerRequest"]["properties"].get("probability", {})
    assert (prob.get("minimum"), prob.get("maximum")) == (0, 100), prob
    assert "400" in doc["paths"]["/api/leads/"]["post"]["responses"]


@pytest.mark.w1
@pytest.mark.w2
@pytest.mark.parametrize("method", ["POST", "PATCH"])
@xfail("DEF-A2-014", "JSON array body -> 500 instead of 400")
def test_def014_array_body_is_400(method, user, make_lead):
    path = "/api/leads/"
    if method == "PATCH":
        lead_id, _, _ = make_lead(user, tag="d14")
        path = f"/api/leads/{lead_id}/"
    r = user.call(method, path, raw_body="[]")
    assert r.status == 400, r


@pytest.mark.w2
@pytest.mark.BR_03
@xfail("DEF-A2-015", "status can be blanked/nulled: a state outside the BR-03 machine")
def test_def015_blank_status_rejected(user, make_lead):
    lead_id, _, _ = make_lead(user, tag="d15", status="in process")
    r = user.patch(f"/api/leads/{lead_id}/", {"status": None})
    _, lead = lead_detail(user, lead_id)
    assert r.status == 400 and lead["status"] == "in process", (r, lead["status"])


@pytest.mark.w1
@xfail("DEF-A2-016", "a 26-char phone gets two messages for one cause")
def test_def016_phone_one_message_per_cause(user, tracker):
    r = user.post("/api/leads/", a2lib.base_body(a2lib.new_token(), "d16p", phone="1" * 26))
    assert r.status == 400, r
    assert len(r.json["errors"]["phone"]) == 1, r.json["errors"]["phone"]


@pytest.mark.w1
@pytest.mark.BR_04
@xfail("DEF-A2-016", "duplicate e-mail: DB-constraint path answers a different message than the pre-check")
def test_def016_one_message_per_rule(user, tracker):
    """Deterministic (replaces the timing-dependent 6-thread race check).

    The pre-check (serializer, email__iexact = UPPER() compare) and the DB
    constraint (Lower(email)) disagree on the Kelvin sign U+212A: upper("K")
    is itself, lower("K") is "k". So "K.<tok>@example.com" passes the
    pre-check and reaches the IntegrityError handler, the same handler a
    concurrent duplicate reaches, every time (no race needed). The duplicate
    is refused either way (no second lead); only the wording differs.
    """
    tok = a2lib.new_token()
    body = a2lib.base_body(tok, "d16", email=f"k.{tok}@example.com")
    first = user.post("/api/leads/", body)
    assert first.status == 200, first
    tracker.lead(first.json["id"])
    seq = user.post("/api/leads/", dict(body, first_name="dup"))          # pre-check path
    db = user.post("/api/leads/", dict(body, email=f"K.{tok}@example.com"))  # constraint path
    if db.status == 200:
        tracker.lead(db.json["id"])
    assert seq.status == 400 and db.status == 400, (seq, db)
    assert seq.json["errors"]["email"] == db.json["errors"]["email"], (seq.json, db.json)


@pytest.mark.w2
@pytest.mark.FR_09
@pytest.mark.parametrize("encoding", ["form", "multipart"])
@xfail("DEF-A2-018", "a form / multipart PUT that omits is_active sets it to False")
def test_def018_form_put_keeps_unsent_is_active(encoding, user, make_lead):
    lead_id, body, _ = make_lead(user, tag="d18", status="assigned")
    _, before = lead_detail(user, lead_id)
    assert before["is_active"] is True
    r = user.call("PUT", f"/api/leads/{lead_id}/", dict(body, title="edited"), op="leads_update",
                  encoding=encoding)
    assert r.status == 200, r
    _, after = lead_detail(user, lead_id)
    assert after["is_active"] is True, after["is_active"]


@xfail("DEF-A2-017", "500 responses are Django debug HTML pages with stack traces")
def test_def017_no_debug_page_on_error(user):
    r = user.call("POST", "/api/leads/", raw_body="[]")
    assert "Traceback" not in r.text and "text/html" not in r.ctype, r.ctype
