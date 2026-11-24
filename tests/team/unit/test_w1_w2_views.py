"""W1 / W2 server-side business logic in ``leads/views/lead_views.py`` and the
FR-02 permission class ``common.permissions.HasOrgContext`` (review fix F1).

In the unit scope since the review fixes (docs/team/00_system_and_scope.md
s.7): ``_atomic_when_converting``, ``_conversion_refused``,
``LeadListView.post`` (W1), ``LeadDetailView.get_object / put / patch /
delete`` (W2) and ``HasOrgContext``. These methods mix HTTP glue with rules
(re-convert guard, e-mail-required-for-conversion refusal, account-access
refusal, delete 403, org-context gate), so they are measured whole and
covered to 100 % statements and branches.

How: DRF ``APIClient`` with a real JWT (``common.testing._make_authenticated_client``,
the same helper upstream uses), through the real middleware, permission
classes, view, serializer and service, against the in-memory SQLite test DB.
No running stack. Test doubles are used only where a branch cannot be reached
with valid data:

* the Celery task ``send_email_to_assigned_user`` is replaced by a recording
  spy (assertions on who is e-mailed; no broker needed);
* ``IntegrityError`` from ``serializer.save`` (lines 455-474) is only reachable
  in a race (the serializer's own duplicate check runs first), so it is raised
  by a stub of ``LeadCreateSerializer.save``.

Each test names the decision / branch it takes in its id or docstring.
"""

import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from rest_framework.test import APIRequestFactory

import leads.views.lead_views as lead_views
from accounts.models import Account
from common.models import Attachments, CustomFieldDefinition
from common.permissions import HasOrgContext
from common.testing import _make_authenticated_client
from leads.models import Lead
from leads.serializer import LeadCreateSerializer
from opportunity.models import Opportunity

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


# ----------------------------------------------------------------- helpers
def client_for(profile):
    return _make_authenticated_client(profile.user, profile.org, profile)


class _TaskSpy:
    def __init__(self):
        self.calls = []

    def delay(self, *args):
        self.calls.append(args)


@pytest.fixture
def mail_spy(monkeypatch):
    spy = _TaskSpy()
    monkeypatch.setattr(lead_views, "send_email_to_assigned_user", spy)
    return spy


@pytest.fixture
def budget_field(org):
    return CustomFieldDefinition.objects.create(
        org=org, target_model="Lead", key="budget", label="Budget", field_type="number"
    )


URL = "/api/leads/"


def detail(lead):
    return f"/api/leads/{lead.id}/"


# ===================================================== HasOrgContext (FR-02)
class _Req:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class _Prof:
    def __init__(self, active):
        self.is_active = active


@pytest.mark.req("FR-02")
@pytest.mark.technique("DT")
@pytest.mark.parametrize(
    "request_obj,expected",
    [
        (_Req(), False),  # H1 no profile attribute (middleware did not run)
        (_Req(profile=None, org=object()), False),  # H2 profile None
        (_Req(profile=_Prof(True)), False),  # H3 no org attribute
        (_Req(profile=_Prof(True), org=None), False),  # H4 org None
        (_Req(profile=_Prof(False), org=object()), False),  # H5 inactive profile
        (_Req(profile=_Prof(True), org=object()), True),  # H6 all present
    ],
    ids=["H1-no-profile-attr", "H2-profile-None", "H3-no-org-attr", "H4-org-None",
         "H5-inactive", "H6-ok"],
)
def test_has_org_context_decision_table(request_obj, expected):
    assert HasOrgContext().has_permission(request_obj, view=None) is expected
    assert HasOrgContext.message == "Organization context is required. Please login again."


@pytest.mark.req("FR-02")
@pytest.mark.technique("EP")
def test_has_org_context_with_a_real_drf_request_without_token():
    """APIRequestFactory request through DRF's Request wrapper: no middleware,
    so no ``profile`` -> refused."""
    from rest_framework.request import Request

    req = Request(APIRequestFactory().post(URL, {}, format="json"))
    assert HasOrgContext().has_permission(req, view=None) is False


@pytest.mark.req("FR-02", "FR-01")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("auth", [None, "Bearer not-a-jwt"], ids=["no-token", "malformed"])
def test_create_without_valid_token_is_403_and_stores_nothing(auth, org):
    from rest_framework.test import APIClient

    c = APIClient()
    if auth:
        c.credentials(HTTP_AUTHORIZATION=auth)
    before = Lead.objects.count()
    resp = c.post(URL, {"first_name": "X"}, format="json")
    assert resp.status_code == 403, resp.status_code
    assert Lead.objects.count() == before


@pytest.mark.req("FR-02")
@pytest.mark.technique("EP")
def test_inactive_profile_is_refused_by_the_view(org, member):
    c = client_for(member)
    member.is_active = False
    member.save(update_fields=["is_active"])
    resp = c.post(URL, {"first_name": "X"}, format="json")
    assert resp.status_code == 403, resp.status_code
    assert not Lead.objects.filter(first_name="X").exists()


# ===================================================== W1: LeadListView.post
@pytest.mark.req("FR-01")
@pytest.mark.technique("EP")
def test_post_creates_lead_without_assignees_sends_no_mail(org, member, mail_spy):
    resp = client_for(member).post(URL, {"first_name": "Ann", "status": "assigned"}, format="json")
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["error"] is False and body["message"] == "Lead Created Successfully"
    lead = Lead.objects.get(id=body["id"])
    assert lead.created_by == member.user and lead.org == org
    assert mail_spy.calls == []


@pytest.mark.req("FR-01", "FR-04")
@pytest.mark.technique("EP")
def test_post_invalid_body_is_400_and_nothing_stored(org, member):
    resp = client_for(member).post(URL, {"first_name": "Bad", "probability": 101}, format="json")
    assert resp.status_code == 400
    assert resp.json()["error"] is True and "probability" in resp.json()["errors"]
    assert not Lead.objects.filter(first_name="Bad").exists()


@pytest.mark.req("FR-01")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "cf,fmt,expected",
    [
        ({"budget": 7}, "json", {"budget": 7}),
        (json.dumps({"budget": 8}), "multipart", {"budget": 8}),
        ("{not json", "multipart", {}),
    ],
    ids=["dict", "json-text", "malformed-text"],
)
def test_post_custom_fields_shapes(cf, fmt, expected, org, member, budget_field):
    resp = client_for(member).post(URL, {"first_name": "Cf", "custom_fields": cf}, format=fmt)
    assert resp.status_code == 200, resp.content
    assert Lead.objects.get(id=resp.json()["id"]).custom_fields == expected


@pytest.mark.req("FR-01", "FR-09")
@pytest.mark.technique("EP")
def test_post_custom_fields_error_is_400_and_nothing_stored(org, member, budget_field):
    resp = client_for(member).post(
        URL, {"first_name": "CfBad", "custom_fields": ["not", "an", "object"]}, format="json"
    )
    assert resp.status_code == 400
    assert "custom_fields" in resp.json()["errors"]
    assert not Lead.objects.filter(first_name="CfBad").exists()


@pytest.mark.req("FR-01")
@pytest.mark.technique("EP")
def test_post_links_tags_teams_assignees_attachment_and_mails_assignees(
    org, admin, member, make_tag, make_team, mail_spy
):
    tag, team = make_tag(org), make_team(org)
    upload = SimpleUploadedFile("note.txt", b"hello", content_type="text/plain")
    resp = client_for(admin).post(
        URL,
        {
            "first_name": "Linked",
            "tags": json.dumps([str(tag.id)]),
            "teams": json.dumps([str(team.id)]),
            "assigned_to": json.dumps([str(member.id)]),
            "lead_attachment": upload,
        },
        format="multipart",
    )
    assert resp.status_code == 200, resp.content
    lead = Lead.objects.get(id=resp.json()["id"])
    assert list(lead.tags.all()) == [tag]
    assert list(lead.teams.all()) == [team]
    assert list(lead.assigned_to.all()) == [member]
    assert Attachments.objects.filter(object_id=lead.id).count() == 1
    assert mail_spy.calls == [([member.id], lead.id, str(org.id))]


@pytest.mark.req("FR-01", "FR-06", "FR-10")
@pytest.mark.technique("EP")
def test_post_created_as_converted_converts_once_and_mails_after_commit(
    org, admin, member, mail_spy, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        resp = client_for(admin).post(
            URL,
            {"first_name": "Conv", "email": "conv@unit.example.com", "status": "converted",
             "company_name": "Conv Co", "opportunity_amount": "10.00",
             "assigned_to": [str(member.id)]},
            format="json",
        )
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["message"] == "Lead Converted Successfully"
    lead = Lead.objects.get(id=body["id"])
    assert lead.status == "converted"
    assert Account.objects.get(id=body["account_id"]).name == "Conv Co"
    assert body["contact_id"] is not None and body["opportunity_id"] is not None
    assert Opportunity.objects.filter(org=org).count() == 1
    assert mail_spy.calls == [([member.id], lead.id, str(org.id))]


@pytest.mark.req("FR-06", "FR-10")
@pytest.mark.technique("EP")
def test_post_converted_without_assignees_sends_no_mail(org, admin, mail_spy):
    resp = client_for(admin).post(
        URL,
        {"first_name": "Solo", "email": "solo@unit.example.com", "status": "converted"},
        format="json",
    )
    assert resp.status_code == 200, resp.content
    assert resp.json()["message"] == "Lead Converted Successfully"
    assert mail_spy.calls == []


@pytest.mark.req("FR-06")
@pytest.mark.technique("EP")
def test_post_converted_without_email_is_400(org, admin):
    resp = client_for(admin).post(URL, {"first_name": "NoMail", "status": "converted"}, format="json")
    assert resp.status_code == 400
    assert "email" in resp.json()["errors"]
    assert not Lead.objects.filter(first_name="NoMail").exists()


@pytest.mark.req("FR-11", "BR-02")
@pytest.mark.technique("DT")
def test_post_converted_into_inaccessible_account_is_refused(
    org, admin, member, make_account
):
    make_account(org, admin, "Locked Ltd")
    resp = client_for(member).post(
        URL,
        {"first_name": "Into", "email": "into@unit.example.com", "status": "converted",
         "company_name": "locked ltd"},
        format="json",
    )
    assert resp.status_code == 400
    assert resp.json() == {
        "error": True,
        "errors": {"status": [
            "An account named 'Locked Ltd' already exists and you don't have access "
            "to it. Ask an admin to convert this lead or give you access."
        ]},
    }
    assert not Lead.objects.filter(first_name="Into").exists()


@pytest.mark.req("FR-05", "BR-04")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "message,expected",
    [
        ("UNIQUE constraint failed: lead.email, lead.org_id",
         {"email": ["A lead with this email already exists in your organization."]}),
        ("UNIQUE constraint failed: lead.something",
         "A lead with these details already exists."),
    ],
    ids=["email-race", "other-constraint"],
)
def test_post_integrity_error_is_400(message, expected, org, member, monkeypatch):
    def _raise(self, **kwargs):
        raise IntegrityError(message)

    monkeypatch.setattr(LeadCreateSerializer, "save", _raise)
    resp = client_for(member).post(URL, {"first_name": "Race"}, format="json")
    assert resp.status_code == 400
    assert resp.json() == {"error": True, "errors": expected}


# ===================================================== W2: get_object
@pytest.mark.req("FR-12", "FR-03")
@pytest.mark.technique("EP")
def test_hidden_or_missing_or_foreign_lead_is_404_for_every_verb(
    org, other_org, admin, member, member2, make_lead, make_profile
):
    hidden = make_lead(org, member2)
    foreign = make_lead(other_org, make_profile(other_org, role="ADMIN"))
    c = client_for(member)
    for lead in (hidden, foreign):
        assert c.patch(detail(lead), {"title": "x"}, format="json").status_code == 404
        assert c.put(detail(lead), {"first_name": "x"}, format="json").status_code == 404
        assert c.delete(detail(lead)).status_code == 404
        assert c.patch(detail(lead), {"status": "converted"}, format="json").status_code == 404
    assert c.patch("/api/leads/00000000-0000-0000-0000-000000000000/", {"title": "x"},
                   format="json").status_code == 404
    hidden.refresh_from_db()
    assert hidden.title in (None, "")


# ===================================================== W2: patch (edit)
@pytest.mark.req("FR-08")
@pytest.mark.technique("ST")
def test_patch_status_edit_is_saved(org, member, make_lead):
    lead = make_lead(org, member, status="assigned")
    resp = client_for(member).patch(detail(lead), {"status": "closed"}, format="json")
    assert resp.status_code == 200
    assert resp.json() == {"error": False, "message": "Lead updated Successfully"}
    lead.refresh_from_db()
    assert lead.status == "closed"


@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
def test_patch_invalid_edit_is_400_and_lead_unchanged(org, member, make_lead):
    lead = make_lead(org, member, status="assigned", probability=10)
    resp = client_for(member).patch(detail(lead), {"probability": -1, "status": "closed"},
                                    format="json")
    assert resp.status_code == 400
    assert resp.json()["error"] is True and "probability" in resp.json()["errors"]
    lead.refresh_from_db()
    assert (lead.status, lead.probability) == ("assigned", 10)


# ===================================================== W2: patch (convert)
@pytest.mark.req("FR-10", "BR-03")
@pytest.mark.technique("ST")
@pytest.mark.parametrize(
    "body",
    [{"status": "converted"}, {"is_converted": True}, {"is_converted": True, "title": "t"}],
    ids=["status", "is_converted", "is_converted+field"],
)
def test_patch_reconvert_guard_refuses_converted_lead(body, org, admin, make_lead):
    """lead_views.py:1025-1038: the guard that also covers ``is_converted``
    (not a serializer field, so validate_status never sees it)."""
    lead = make_lead(org, admin, status="converted", email="done@unit.example.com")
    resp = client_for(admin).patch(detail(lead), body, format="json")
    assert resp.status_code == 400
    assert resp.json() == {"error": True, "errors": {"status": [
        "This lead is already converted. Converting it again would create a "
        "second opportunity against the same account."]}}
    assert Opportunity.objects.filter(org=org).count() == 0


@pytest.mark.req("FR-11")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "stored,body",
    [
        (None, {"status": "converted"}),
        ("", {"status": "converted"}),
        ("has@unit.example.com", {"status": "converted", "email": ""}),
        (None, {"is_converted": True}),
    ],
    ids=["stored-None", "stored-blank", "blanked-in-body", "is_converted-no-email"],
)
def test_patch_conversion_without_email_is_refused(stored, body, org, admin, make_lead):
    """lead_views.py:1047-1064: e-mail as the save would leave it."""
    lead = make_lead(org, admin, status="in process", email=stored)
    resp = client_for(admin).patch(detail(lead), body, format="json")
    assert resp.status_code == 400
    assert resp.json() == {"error": True, "errors": {"email": [
        "This lead needs an email address before it can be converted. The "
        "contact record is created from it."]}}
    lead.refresh_from_db()
    assert lead.status == "in process" and lead.email == stored


@pytest.mark.req("FR-10", "FR-11")
@pytest.mark.technique("EP")
def test_patch_email_sent_with_conversion_counts(org, admin, make_lead, mail_spy):
    lead = make_lead(org, admin, status="in process", email=None)
    resp = client_for(admin).patch(
        detail(lead), {"status": "converted", "email": "late@unit.example.com"}, format="json"
    )
    assert resp.status_code == 200, resp.content
    lead.refresh_from_db()
    assert lead.status == "converted" and lead.email == "late@unit.example.com"
    assert mail_spy.calls == []


@pytest.mark.req("FR-09", "BR-04")
@pytest.mark.technique("EP")
def test_patch_conversion_with_invalid_body_is_400(org, admin, make_lead):
    lead = make_lead(org, admin, status="in process", email="ok@unit.example.com")
    resp = client_for(admin).patch(detail(lead), {"status": "converted", "probability": 500},
                                   format="json")
    assert resp.status_code == 400
    assert "probability" in resp.json()["errors"]
    lead.refresh_from_db()
    assert lead.status == "in process"


@pytest.mark.req("FR-11", "BR-02")
@pytest.mark.technique("DT")
def test_patch_conversion_refused_into_inaccessible_account(
    org, admin, member, make_lead, make_account
):
    make_account(org, admin, "Private Inc")
    lead = make_lead(org, member, status="in process", email="m@unit.example.com",
                     company_name="Private Inc")
    resp = client_for(member).patch(detail(lead), {"status": "converted", "title": "T"},
                                    format="json")
    assert resp.status_code == 400
    assert list(resp.json()["errors"]) == ["status"]
    lead.refresh_from_db()
    assert lead.status == "in process" and lead.title in (None, "")


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "cf,fmt,expected",
    [
        ({"budget": 3}, "json", {"budget": 3}),
        (json.dumps({"budget": 4}), "multipart", {"budget": 4}),
        ("{oops", "multipart", {}),
    ],
    ids=["dict", "json-text", "malformed-text"],
)
def test_patch_conversion_saves_custom_fields(cf, fmt, expected, org, admin, make_lead,
                                              budget_field):
    lead = make_lead(org, admin, status="in process", email="cf@unit.example.com")
    resp = client_for(admin).patch(
        detail(lead), {"status": "converted", "custom_fields": cf}, format=fmt
    )
    assert resp.status_code == 200, resp.content
    lead.refresh_from_db()
    assert lead.status == "converted" and lead.custom_fields == expected


@pytest.mark.req("FR-10", "FR-09")
@pytest.mark.technique("EP")
def test_patch_conversion_custom_fields_error_is_400(org, admin, make_lead, budget_field):
    lead = make_lead(org, admin, status="in process", email="cfe@unit.example.com")
    resp = client_for(admin).patch(
        detail(lead), {"status": "converted", "custom_fields": [1]}, format="json"
    )
    assert resp.status_code == 400
    assert "custom_fields" in resp.json()["errors"]
    lead.refresh_from_db()
    assert lead.status == "in process"


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_patch_conversion_replaces_relations_and_mails_assignees(
    org, other_org, admin, member, member2, make_lead, make_tag, make_team, make_contact,
    mail_spy, django_capture_on_commit_callbacks
):
    old_tag, new_tag, inactive_tag = make_tag(org), make_tag(org), make_tag(org)
    inactive_tag.is_active = False
    inactive_tag.save(update_fields=["is_active"])
    old_team, new_team = make_team(org), make_team(org)
    contact = make_contact(org, admin)
    lead = make_lead(org, admin, assignees=[member2], status="in process",
                     email="rel@unit.example.com")
    lead.tags.add(old_tag)
    lead.teams.add(old_team)
    with django_capture_on_commit_callbacks(execute=True):
        resp = client_for(admin).patch(
            detail(lead),
            {"status": "converted",
             "tags": [str(new_tag.id), str(inactive_tag.id)],
             "teams": [str(new_team.id)],
             "contacts": [str(contact.id)],
             "assigned_to": [str(member.id)]},
            format="json",
        )
    assert resp.status_code == 200, resp.content
    lead.refresh_from_db()
    assert list(lead.tags.all()) == [new_tag]
    assert list(lead.teams.all()) == [new_team]
    assert list(lead.contacts.all()) == [contact]
    assert list(lead.assigned_to.all()) == [member]
    assert mail_spy.calls == [([member.id], lead.id, str(org.id))]


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_patch_conversion_with_empty_tag_and_team_lists_clears_them(
    org, admin, make_lead, make_tag, make_team, mail_spy
):
    lead = make_lead(org, admin, status="in process", email="clr@unit.example.com")
    lead.tags.add(make_tag(org))
    lead.teams.add(make_team(org))
    resp = client_for(admin).patch(
        detail(lead), {"status": "converted", "tags": [], "teams": []}, format="json"
    )
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["message"] == "Lead Converted Successfully"
    assert set(body) == {"error", "message", "account_id", "contact_id", "opportunity_id"}
    lead.refresh_from_db()
    assert lead.tags.count() == 0 and lead.teams.count() == 0
    assert lead.status == "converted"
    assert mail_spy.calls == []


# ===================================================== W2: put
def _put_body(**over):
    body = {"first_name": "Put", "last_name": "Lead", "status": "in process"}
    body.update(over)
    return body


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_put_full_update_mails_only_new_assignees(
    org, admin, member, member2, make_lead, make_tag, make_team, mail_spy
):
    tag, team = make_tag(org), make_team(org)
    lead = make_lead(org, admin, assignees=[member2], status="assigned")
    resp = client_for(admin).put(
        detail(lead),
        _put_body(tags=[str(tag.id)], teams=[str(team.id)],
                  assigned_to=[str(member.id), str(member2.id)]),
        format="json",
    )
    assert resp.status_code == 200, resp.content
    assert resp.json() == {"error": False, "message": "Lead updated Successfully"}
    lead.refresh_from_db()
    assert lead.status == "in process"
    assert list(lead.tags.all()) == [tag] and list(lead.teams.all()) == [team]
    assert set(lead.assigned_to.all()) == {member, member2}
    assert len(mail_spy.calls) == 1
    assert mail_spy.calls[0][0] == [member.id]


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_put_without_relations_clears_them_and_sends_no_mail(
    org, admin, member, make_lead, make_tag, make_team, mail_spy
):
    lead = make_lead(org, admin, assignees=[member])
    lead.tags.add(make_tag(org))
    lead.teams.add(make_team(org))
    resp = client_for(admin).put(detail(lead), _put_body(), format="json")
    assert resp.status_code == 200, resp.content
    lead.refresh_from_db()
    assert lead.tags.count() == 0 and lead.teams.count() == 0
    assert lead.assigned_to.count() == 0
    assert mail_spy.calls == []


@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
def test_put_invalid_is_400(org, admin, make_lead):
    lead = make_lead(org, admin, status="assigned")
    resp = client_for(admin).put(detail(lead), _put_body(status="nonsense"), format="json")
    assert resp.status_code == 400
    assert "status" in resp.json()["errors"]
    lead.refresh_from_db()
    assert lead.status == "assigned"


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "cf,fmt,expected",
    [
        ({"budget": 1}, "json", {"budget": 1}),
        (json.dumps({"budget": 2}), "multipart", {"budget": 2}),
        ("{bad", "multipart", {}),
    ],
    ids=["dict", "json-text", "malformed-text"],
)
def test_put_custom_fields_shapes(cf, fmt, expected, org, admin, make_lead, budget_field):
    lead = make_lead(org, admin)
    resp = client_for(admin).put(detail(lead), _put_body(custom_fields=cf), format=fmt)
    assert resp.status_code == 200, resp.content
    lead.refresh_from_db()
    assert lead.custom_fields == expected


@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
def test_put_custom_fields_error_is_400(org, admin, make_lead, budget_field):
    lead = make_lead(org, admin, status="assigned")
    resp = client_for(admin).put(detail(lead), _put_body(custom_fields=[1]), format="json")
    assert resp.status_code == 400
    assert "custom_fields" in resp.json()["errors"]
    lead.refresh_from_db()
    assert lead.status == "assigned"


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_put_with_attachment_stores_it(org, admin, make_lead):
    lead = make_lead(org, admin)
    upload = SimpleUploadedFile("put.txt", b"data", content_type="text/plain")
    resp = client_for(admin).put(detail(lead), _put_body(lead_attachment=upload),
                                 format="multipart")
    assert resp.status_code == 200, resp.content
    assert Attachments.objects.filter(object_id=lead.id).count() == 1


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_put_conversion_converts_and_mails_all_assignees(
    org, admin, member, make_lead, mail_spy, django_capture_on_commit_callbacks
):
    lead = make_lead(org, admin, assignees=[member], status="in process")
    with django_capture_on_commit_callbacks(execute=True):
        resp = client_for(admin).put(
            detail(lead),
            _put_body(status="converted", email="put@unit.example.com",
                      assigned_to=[str(member.id)]),
            format="json",
        )
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["message"] == "Lead Converted Successfully"
    assert body["contact_id"] is not None
    lead.refresh_from_db()
    assert lead.status == "converted"
    assert mail_spy.calls == [([member.id], lead.id, str(org.id))]


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_put_conversion_without_assignees_sends_no_mail(org, admin, make_lead, mail_spy):
    lead = make_lead(org, admin, status="in process")
    resp = client_for(admin).put(
        detail(lead), _put_body(status="converted", email="put2@unit.example.com"), format="json"
    )
    assert resp.status_code == 200, resp.content
    assert mail_spy.calls == []


@pytest.mark.req("FR-11", "BR-02")
@pytest.mark.technique("DT")
def test_put_conversion_refused_into_inaccessible_account(
    org, admin, member, make_lead, make_account
):
    make_account(org, admin, "Hidden GmbH")
    lead = make_lead(org, member, status="in process")
    resp = client_for(member).put(
        detail(lead),
        _put_body(status="converted", email="h@unit.example.com", company_name="Hidden GmbH"),
        format="json",
    )
    assert resp.status_code == 400
    assert list(resp.json()["errors"]) == ["status"]
    lead.refresh_from_db()
    assert lead.status == "in process"


@pytest.mark.req("FR-10", "BR-03")
@pytest.mark.technique("ST")
def test_put_reconvert_is_refused_by_validate_status(org, admin, make_lead):
    lead = make_lead(org, admin, status="converted", email="pc@unit.example.com")
    resp = client_for(admin).put(
        detail(lead), _put_body(status="converted", email="pc@unit.example.com"), format="json"
    )
    assert resp.status_code == 400
    assert "status" in resp.json()["errors"]
    assert Opportunity.objects.filter(org=org).count() == 0


# ===================================================== W2: delete (FR-13)
@pytest.mark.req("FR-13")
@pytest.mark.technique("DT")
def test_delete_by_creator_is_200(org, member, make_lead):
    lead = make_lead(org, member)
    resp = client_for(member).delete(detail(lead))
    assert resp.status_code == 200
    assert resp.json() == {"error": False, "message": "Lead deleted Successfully"}
    assert not Lead.objects.filter(id=lead.id).exists()


@pytest.mark.req("FR-13")
@pytest.mark.technique("DT")
def test_delete_by_assignee_is_403_and_lead_kept(org, member, member2, make_lead):
    """lead_views.py:1168-1182: visible (assignee) but may not delete."""
    lead = make_lead(org, member2, assignees=[member])
    resp = client_for(member).delete(detail(lead))
    assert resp.status_code == 403
    assert resp.json() == {"error": True,
                           "errors": "you don't have permission to delete this lead"}
    assert Lead.objects.filter(id=lead.id).exists()
