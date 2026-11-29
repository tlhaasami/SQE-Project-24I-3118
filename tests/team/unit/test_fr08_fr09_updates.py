"""FR-08 / FR-09 / BR-03: ``leads.updates`` (converts, update_lead).

update_lead(request, lead, data) -> None (saved) | error dict (nothing written).
Branches covered one per test: conversion refused, serializer invalid,
custom_fields (dict / JSON text / malformed text / wrong type -> error),
tags / contacts / teams / assigned_to present-or-absent and empty-or-not,
newly-assigned e-mail queued only for new recipients.
"""

import pytest

import leads.updates as updates
from rest_framework.exceptions import ValidationError
from leads.models import Lead
from leads.updates import CONVERSION_REFUSED, converts, update_lead

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


# ---------------------------------------------------------------- converts()
# Decision: status == "converted"  OR  bool(is_converted)
CONVERTS_DT = [
    ("C1", {}, False),
    ("C2", {"status": "converted"}, True),
    ("C3", {"is_converted": True}, True),
    ("C4", {"status": "converted", "is_converted": True}, True),
    ("C5", {"status": "closed", "is_converted": False}, False),
    ("C6", {"status": "Converted"}, False),
    ("C7", {"is_converted": 0}, False),
    ("C8", {"is_converted": ""}, False),
]


@pytest.mark.req("BR-03", "FR-10")
@pytest.mark.technique("DT")
@pytest.mark.parametrize("row,data,expected", CONVERTS_DT, ids=[r[0] for r in CONVERTS_DT])
def test_converts_decision_table(row, data, expected):
    assert converts(data) is expected


@pytest.mark.req("BR-03", "FR-08", "FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("text", ["false", "False", "0", " false ", "no", "off", ""])
def test_converts_string_false_is_not_a_conversion(text):
    """DEF-A1-001: a form/multipart body carries the flag as text."""
    assert converts({"is_converted": text}) is False


@pytest.mark.req("BR-03", "FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("text", ["true", "TRUE", " True ", "1", "yes", "on"])
def test_converts_string_true_is_a_conversion(text):
    assert converts({"is_converted": text}) is True


@pytest.mark.req("BR-03", "FR-08", "FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("value", ["abc", "2", [1], -1, 2], ids=["word", "text-2", "array", "int-minus-1", "int-2"])
def test_converts_invalid_flag_is_refused(value):
    """DEF-A1-001 (API cases wrong_type_* / BVA -1, 2): a value that is not a
    boolean is a 400 on ``is_converted``, never an irreversible conversion."""
    with pytest.raises(ValidationError) as exc:
        converts({"is_converted": value})
    assert exc.value.detail == {"is_converted": ["Must be a valid boolean."]}


# ---------------------------------------------------------------- update_lead()
@pytest.mark.req("FR-08", "BR-03")
@pytest.mark.technique("ST")
@pytest.mark.parametrize("dst", ["assigned", "in process", "recycled", "closed"])
def test_update_changes_working_status(dst, org, admin, make_lead, req_for):
    lead = make_lead(org, admin, status="closed" if dst != "closed" else "assigned")
    assert update_lead(req_for(admin), lead, {"status": dst}) is None
    lead.refresh_from_db()
    assert lead.status == dst


@pytest.mark.req("FR-10", "BR-03")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("data", [{"status": "converted"}, {"is_converted": True}], ids=["status", "flag"])
def test_update_refuses_conversion(data, org, admin, make_lead, req_for):
    lead = make_lead(org, admin, status="assigned", email="c@x.example.com", title="before")
    data = {**data, "title": "after"}
    assert update_lead(req_for(admin), lead, data) == {"status": [CONVERSION_REFUSED]}
    lead.refresh_from_db()
    assert (lead.status, lead.title) == ("assigned", "before")


@pytest.mark.req("FR-09", "BR-01")
@pytest.mark.technique("BVA")
@pytest.mark.parametrize("p", [-1, 101], ids=["below-0", "above-100"])
def test_update_invalid_leaves_lead_unchanged(p, org, admin, make_lead, req_for):
    lead = make_lead(org, admin, probability=50, title="keep")
    errors = update_lead(req_for(admin), lead, {"probability": p, "title": "changed"})
    assert list(errors) == ["probability"]
    lead.refresh_from_db()
    assert (lead.probability, lead.title) == (50, "keep")


@pytest.mark.req("FR-09", "BR-03")
@pytest.mark.technique("ST")
def test_update_of_converted_lead_status_refused(org, admin, make_lead, req_for):
    lead = make_lead(org, admin, status="converted", email="cv@x.example.com")
    errors = update_lead(req_for(admin), lead, {"status": "assigned"})
    assert list(errors) == ["status"]
    lead.refresh_from_db()
    assert lead.status == "converted"


# ---- custom_fields
@pytest.fixture
def cf_def(org):
    from common.models import CustomFieldDefinition

    return CustomFieldDefinition.objects.create(
        org=org, target_model="Lead", key="budget", label="Budget", field_type="number"
    )


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "payload,expected",
    [({"budget": 5}, {"budget": 5}), ('{"budget": 7}', {"budget": 7}), ("{not json", {})],
    ids=["dict", "json-text", "malformed-text"],
)
def test_update_custom_fields_saved(payload, expected, org, admin, make_lead, req_for, cf_def):
    lead = make_lead(org, admin)
    assert update_lead(req_for(admin), lead, {"custom_fields": payload}) is None
    lead.refresh_from_db()
    assert lead.custom_fields == expected


@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("payload", ["[1, 2]", {"budget": "lots"}], ids=["not-an-object", "bad-number"])
def test_update_custom_fields_error_writes_nothing(payload, org, admin, make_lead, req_for, cf_def):
    lead = make_lead(org, admin, title="keep")
    errors = update_lead(req_for(admin), lead, {"custom_fields": payload, "title": "x"})
    assert "custom_fields" in errors
    lead.refresh_from_db()
    assert lead.title == "keep"


# ---- tags / contacts / teams
@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_update_replaces_tags_teams_contacts(
    org, admin, make_lead, req_for, make_tag, make_team, make_contact
):
    lead = make_lead(org, admin)
    old_tag, new_tag = make_tag(org), make_tag(org)
    old_team, new_team = make_team(org), make_team(org)
    lead.tags.add(old_tag)
    lead.teams.add(old_team)
    contact = make_contact(org, admin)
    data = {
        "tags": [str(new_tag.id)],
        "teams": [str(new_team.id)],
        "contacts": [str(contact.id)],
    }
    assert update_lead(req_for(admin), lead, data) is None
    assert list(lead.tags.all()) == [new_tag]
    assert list(lead.teams.all()) == [new_team]
    assert list(lead.contacts.all()) == [contact]


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_update_with_empty_lists_clears_tags_and_teams(org, admin, make_lead, req_for, make_tag, make_team):
    lead = make_lead(org, admin)
    lead.tags.add(make_tag(org))
    lead.teams.add(make_team(org))
    assert update_lead(req_for(admin), lead, {"tags": [], "teams": []}) is None
    assert lead.tags.count() == 0 and lead.teams.count() == 0


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_update_without_relation_keys_leaves_them(org, admin, make_lead, req_for, make_tag):
    lead = make_lead(org, admin)
    tag = make_tag(org)
    lead.tags.add(tag)
    assert update_lead(req_for(admin), lead, {"title": "only title"}) is None
    assert list(lead.tags.all()) == [tag]


@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
def test_update_malformed_id_raises_before_write(org, admin, make_lead, req_for):
    from rest_framework.exceptions import ValidationError

    lead = make_lead(org, admin, title="keep")
    with pytest.raises(ValidationError):
        update_lead(req_for(admin), lead, {"title": "x", "tags": "[not-json"})
    lead.refresh_from_db()
    assert lead.title == "keep"


# ---- assigned_to + e-mail to newly assigned only
class _TaskSpy:
    def __init__(self):
        self.calls = []

    def delay(self, *args):
        self.calls.append(args)


@pytest.mark.req("FR-08")
@pytest.mark.technique("DT")
@pytest.mark.parametrize(
    "before,after,new",
    [((), ("m1",), ("m1",)), (("m1",), ("m1", "m2"), ("m2",)), (("m1",), ("m1",), ()), (("m1",), (), ())],
    ids=["first-assignee", "one-added", "unchanged", "removed"],
)
def test_update_assigned_to_mails_only_new_assignees(
    before, after, new, org, admin, member, member2, make_lead, req_for,
    monkeypatch, django_capture_on_commit_callbacks,
):
    people = {"m1": member, "m2": member2}
    lead = make_lead(org, admin, assignees=[people[k] for k in before])
    spy = _TaskSpy()
    monkeypatch.setattr(updates, "send_email_to_assigned_user", spy)
    with django_capture_on_commit_callbacks(execute=True):
        result = update_lead(
            req_for(admin), lead, {"assigned_to": [str(people[k].id) for k in after]}
        )
    assert result is None
    assert set(lead.assigned_to.all()) == {people[k] for k in after}
    if new:
        assert len(spy.calls) == 1
        recipients, lead_id, org_id = spy.calls[0]
        assert set(recipients) == {people[k].id for k in new}
        assert (lead_id, org_id) == (lead.id, str(org.id))
    else:
        assert spy.calls == []


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_update_assigned_to_ignores_other_org_and_inactive(
    org, other_org, admin, member, make_profile, make_lead, req_for
):
    foreign = make_profile(other_org)
    inactive = make_profile(org)
    inactive.is_active = False
    inactive.save()
    lead = make_lead(org, admin)
    ids = [str(member.id), str(foreign.id), str(inactive.id)]
    assert update_lead(req_for(admin), lead, {"assigned_to": ids}) is None
    assert list(lead.assigned_to.all()) == [member]
    assert Lead.objects.count() == 1
