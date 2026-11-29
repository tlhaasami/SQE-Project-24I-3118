"""Killers for the surviving mutants of the mutation re-run on the EXPANDED
scope (review fix F4): mutmut ``review_before`` run, survivors in
``leads/views/lead_views.py`` (LeadListView.post, LeadDetailView.get_object /
put / patch / delete). Classification of every survivor:
docs/team/results/area1_mutation_analysis.md section 6.

Each test names the mutant ids it kills (mutmut numbering of the
``review_before`` run). The three write verbs share most survivor classes, so
most tests are parametrised over POST (create), PUT and PATCH-with-conversion.
"""

import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

import common.utils
import leads.views.lead_views as lead_views
from accounts.models import Account
from common.models import CustomFieldDefinition
from common.testing import _make_authenticated_client, set_modules_off
from contacts.models import Contact
from leads.models import Lead
from opportunity.models import Opportunity

pytestmark = [pytest.mark.django_db, pytest.mark.unit]

VERBS = ["post", "put", "patch-convert"]


def client_for(profile):
    return _make_authenticated_client(profile.user, profile.org, profile)


def send(verb, client, lead, body, fmt="json"):
    """POST creates (``lead`` unused), PUT replaces, PATCH converts."""
    if verb == "post":
        return client.post("/api/leads/", {"first_name": "K", **body}, format=fmt)
    if verb == "put":
        return client.put(f"/api/leads/{lead.id}/",
                          {"first_name": "K", "status": "in process", **body}, format=fmt)
    return client.patch(f"/api/leads/{lead.id}/", {"status": "converted", **body}, format=fmt)


@pytest.fixture
def target(org, admin, make_lead):
    return make_lead(org, admin, status="in process", email="target@unit.example.com",
                     company_name="Target Co")


# ------------------------------------------------- custom_fields error body
@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("verb", VERBS)
def test_custom_fields_error_body_is_exact(verb, org, admin, target):
    """kills post _29/_30/_31, put _49/_50/_51 and the patch twins (weak
    assertion: only the key ``custom_fields`` was checked)."""
    CustomFieldDefinition.objects.create(org=org, target_model="Lead", key="budget",
                                         label="Budget", field_type="number")
    before = Lead.objects.count()
    resp = send(verb, client_for(admin), target, {"custom_fields": [1]})
    assert resp.status_code == 400
    assert resp.json() == {"error": True,
                           "errors": {"custom_fields": {"custom_fields": "must be an object"}}}
    assert Lead.objects.count() == before
    target.refresh_from_db()
    assert target.status == "in process"


# ------------------------------------------------- stored custom fields kept
@pytest.mark.req("FR-08", "FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("verb", ["put", "patch-convert"])
def test_stored_custom_fields_not_sent_are_kept(verb, org, admin, make_lead):
    """kills put _35/_39/_44 and the patch twins (missing test): the
    ``existing=`` stored values must be passed to the validator."""
    for key, kind in (("budget", "number"), ("region", "text")):
        CustomFieldDefinition.objects.create(org=org, target_model="Lead", key=key, label=key,
                                             field_type=kind)
    lead = make_lead(org, admin, status="in process", email="cf.keep@unit.example.com",
                     custom_fields={"budget": 5})
    resp = send(verb, client_for(admin), lead, {"custom_fields": {"region": "EU"}})
    assert resp.status_code == 200, resp.content
    lead.refresh_from_db()
    assert lead.custom_fields == {"budget": 5, "region": "EU"}


# ------------------------------------------------- malformed id lists
@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("field", ["tags", "contacts", "teams", "assigned_to"])
def test_malformed_id_list_names_the_field_and_writes_nothing(verb, field, org, admin, target):
    """kills post _38/_44/_45, _48/_54/_55, _58/_64/_65, _68/_74/_75, put
    _61/_67/_68, _71/_77/_78, _81/_87/_88, _91/_97/_98 and the patch twins
    (weak assertion: the 400 must name the wrong field)."""
    before = Lead.objects.count()
    resp = send(verb, client_for(admin), target, {"title": "changed", field: "[broken"})
    assert resp.status_code == 400
    assert resp.json() == {field: [f"{field} must be a list of ids."]}
    assert Lead.objects.count() == before
    target.refresh_from_db()
    assert target.status == "in process" and target.title in (None, "")


# ------------------------------------------------- relation filters
@pytest.mark.req("FR-01", "FR-08", "FR-10", "BR-02")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("verb", VERBS)
def test_only_sent_active_same_org_relations_are_linked(
    verb, org, other_org, admin, member, make_profile, make_lead, make_tag, make_team,
    make_contact, target, mail_spy_views
):
    """kills post _46/_47/_51-_53, _133/_134/_135, _138, _158/_159, _165/_166,
    put _69/_70/_74-_76, _119/_120/_121, _136, _144/_145, _151/_152 and the
    patch twins: each id list must be read from its own key, filtered by
    id, by org and (tags, assignees) by is_active, and contacts linked."""
    ok_tag, unsent_tag, inactive_tag = make_tag(org), make_tag(org), make_tag(org)
    inactive_tag.is_active = False
    inactive_tag.save(update_fields=["is_active"])
    foreign_tag = make_tag(other_org)
    ok_team, unsent_team, foreign_team = make_team(org), make_team(org), make_team(other_org)
    inactive_member = make_profile(org, role="USER")
    inactive_member.is_active = False
    inactive_member.save(update_fields=["is_active"])
    foreign_profile = make_profile(other_org, role="USER")
    contact = make_contact(org, admin)
    make_contact(org, admin)  # an unsent contact
    body = {
        "tags": [str(ok_tag.id), str(inactive_tag.id), str(foreign_tag.id)],
        "teams": [str(ok_team.id), str(foreign_team.id)],
        "assigned_to": [str(member.id), str(inactive_member.id), str(foreign_profile.id)],
        "contacts": [str(contact.id)],
    }
    resp = send(verb, client_for(admin), target, body)
    assert resp.status_code == 200, resp.content
    lead = Lead.objects.get(id=resp.json()["id"]) if verb == "post" else target
    lead.refresh_from_db()
    assert list(lead.tags.all()) == [ok_tag]
    assert list(lead.teams.all()) == [ok_team]
    assert list(lead.assigned_to.all()) == [member]
    assert list(lead.contacts.all()) == [contact]


@pytest.fixture
def mail_spy_views(monkeypatch):
    class _Spy:
        calls = []

        def delay(self, *a):
            self.calls.append(a)

    spy = _Spy()
    spy.calls = []
    monkeypatch.setattr(lead_views, "send_email_to_assigned_user", spy)
    return spy


# ------------------------------------------------- attachment refused before any write
@pytest.mark.req("FR-01", "FR-09")
@pytest.mark.technique("BVA")
@pytest.mark.parametrize("verb", ["post", "put"])
def test_oversized_attachment_is_refused_before_anything_is_written(
    verb, org, admin, target, monkeypatch
):
    """kills post _76-_79 and put _99-_102 (missing test): the size check must
    run on the uploaded file BEFORE the save; ``create_attachment`` checks
    again but only after the lead was written, leaving a partial write."""
    monkeypatch.setattr(common.utils, "ATTACHMENT_MAX_BYTES", 4)
    before = Lead.objects.count()
    upload = SimpleUploadedFile("big.txt", b"12345", content_type="text/plain")
    resp = send(verb, client_for(admin), target, {"title": "partial", "lead_attachment": upload},
                fmt="multipart")
    assert resp.status_code == 400
    assert "attachment" in resp.json()
    assert Lead.objects.count() == before
    target.refresh_from_db()
    assert target.title in (None, "")


# ------------------------------------------------- converted responses exact
@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("verb", VERBS)
def test_conversion_response_names_the_created_records(verb, org, admin, make_lead):
    """kills post _224/_225/_226, _242, _247 and the put / patch twins (weak
    assertion: ids were only checked for not-None)."""
    # POST creates the lead itself, so the pre-existing one must not hold the e-mail
    lead = make_lead(org, admin, status="in process",
                     email=None if verb == "post" else "exact@unit.example.com",
                     company_name="Exact Co")
    body = {"status": "converted", "email": "exact@unit.example.com", "company_name": "Exact Co"}
    resp = send(verb, client_for(admin), lead, body)
    assert resp.status_code == 200, resp.content
    got = resp.json()
    new = Lead.objects.get(id=got["id"]) if verb == "post" else lead
    account = Account.objects.get(org=org, name="Exact Co")
    contact = Contact.objects.get(org=org, email="exact@unit.example.com")
    opp = Opportunity.objects.get(org=org, account=account)
    expected = {"error": False, "message": "Lead Converted Successfully",
                "account_id": str(account.id), "contact_id": str(contact.id),
                "opportunity_id": str(opp.id)}
    if verb == "post":
        expected["id"] = str(new.id)
    assert got == expected


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("verb", VERBS)
def test_conversion_without_contact_or_deal_answers_null_ids(
    verb, org, admin, member, make_lead, make_contact
):
    """kills post _241, _246 and the put / patch twins (missing test): a
    conversion can legitimately create no contact (the e-mail belongs to a
    contact the converter may not open) and no deal (Deals module off);
    both ids must then be null, not a crash on ``None.id``."""
    make_contact(org, admin, email="private@unit.example.com")  # member cannot open it
    set_modules_off(org, "deals")
    lead = make_lead(org, member, status="in process",
                     email=None if verb == "post" else "private@unit.example.com")
    body = {"status": "converted", "email": "private@unit.example.com"}
    resp = send(verb, client_for(member), lead, body)
    assert resp.status_code == 200, resp.content
    got = resp.json()
    assert got["contact_id"] is None and got["opportunity_id"] is None
    assert Opportunity.objects.filter(org=org).count() == 0


# ------------------------------------------------- the conversion lock
@pytest.mark.req("FR-10", "BR-03")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "body,locked",
    [({"title": "edit"}, False), ({"status": "converted"}, True), ({"is_converted": True}, True)],
    ids=["edit-no-lock", "convert-locks", "is_converted-locks"],
)
def test_conversion_looks_the_lead_up_with_a_row_lock_and_edits_do_not(
    body, locked, org, admin, make_lead, monkeypatch
):
    """kills get_object _3, _9, _10 (lock never taken) and _11 (lock taken
    on ordinary edits). The rule (``_atomic_when_converting`` docstring): a
    converting write looks the lead up with SELECT ... FOR UPDATE inside a
    transaction so a second conversion waits and then reads "converted"; an
    edit must not lock (and on PostgreSQL may not: select_for_update outside
    a transaction raises). SQLite ignores the lock, so the decision is
    asserted on the queryset handed to get_object_or_404."""
    seen = []
    real = lead_views.get_object_or_404

    def spy(qs, **kw):
        seen.append(bool(qs.query.select_for_update))
        return real(qs, **kw)

    monkeypatch.setattr(lead_views, "get_object_or_404", spy)
    lead = make_lead(org, admin, status="in process", email="lock@unit.example.com")
    resp = client_for(admin).patch(f"/api/leads/{lead.id}/", body, format="json")
    assert resp.status_code == 200, resp.content
    assert seen == [locked]


@pytest.mark.req("FR-08", "FR-10", "BR-03")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("flag", ["abc", [1]], ids=["word", "array"])
def test_put_ignores_an_invalid_is_converted_and_takes_no_lock(flag, org, admin, make_lead, monkeypatch):
    """DEF-A1-001 fix: only PATCH reads ``is_converted`` (a non-boolean is its
    400); PUT ignores the field as before, so it neither fails nor locks
    (kills ``_converting`` returning True on the invalid flag)."""
    seen = []
    real = lead_views.get_object_or_404

    def spy(qs, **kw):
        seen.append(bool(qs.query.select_for_update))
        return real(qs, **kw)

    monkeypatch.setattr(lead_views, "get_object_or_404", spy)
    lead = make_lead(org, admin, status="in process", email="put-flag@unit.example.com")
    resp = client_for(admin).put(f"/api/leads/{lead.id}/",
                                 {"first_name": "K", "status": "in process", "is_converted": flag},
                                 format="json")
    assert resp.status_code == 200, resp.content
    assert resp.json()["message"] == "Lead updated Successfully"
    lead.refresh_from_db()
    assert lead.status == "in process"
    assert seen == [False]


# ------------------------------------------------- invalid body: exact error envelope
@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("verb", VERBS)
def test_invalid_body_error_envelope_is_exact(verb, org, admin, target):
    """kills put _252/_253/_254 and the post / patch twins (weak assertion:
    only the field key was checked, not the envelope)."""
    resp = send(verb, client_for(admin), target, {"probability": 101})
    assert resp.status_code == 400
    assert resp.json() == {"error": True, "errors": {
        "probability": ["Ensure this value is less than or equal to 100."]}}


# ------------------------------------------------- PUT e-mails: who, what, when
@pytest.mark.req("FR-08", "FR-10")
@pytest.mark.technique("EP")
def test_put_edit_mails_new_assignee_with_lead_and_org(org, admin, member, make_lead,
                                                       mail_spy_views):
    """kills put _175, _176, _178, _179, _180 (weak assertion: only the
    recipient list was checked)."""
    lead = make_lead(org, admin, status="assigned")
    resp = client_for(admin).put(f"/api/leads/{lead.id}/",
                                 {"first_name": "K", "status": "in process",
                                  "assigned_to": [str(member.id)]}, format="json")
    assert resp.status_code == 200, resp.content
    assert mail_spy_views.calls == [([member.id], lead.id, str(org.id))]


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_put_conversion_with_new_assignee_mails_once_after_commit(
    org, admin, member, make_lead, mail_spy_views, django_capture_on_commit_callbacks
):
    """kills put _154, _155, _156, _158, _159 (missing test): the
    newly-assigned e-mail of an ordinary PUT must be skipped on conversion,
    which e-mails every assignee once, after the commit."""
    lead = make_lead(org, admin, status="in process")
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        resp = client_for(admin).put(
            f"/api/leads/{lead.id}/",
            {"first_name": "K", "status": "converted", "email": "newas@unit.example.com",
             "assigned_to": [str(member.id)]}, format="json")
        assert resp.status_code == 200, resp.content
        assert mail_spy_views.calls == []  # nothing before the commit
    for cb in callbacks:
        cb()
    assert mail_spy_views.calls == [([member.id], lead.id, str(org.id))]

# ------------------------------------------------- IntegrityError: e-mail matched case-insensitively
@pytest.mark.req("FR-05", "BR-04")
@pytest.mark.technique("EP")
def test_integrity_error_naming_email_in_capitals_is_the_email_400(org, member, monkeypatch):
    """kills rule-operator mutant OP-CASE (drop ``.lower()`` in
    ``"email" in str(e).lower()``, lead_views.py:456): the code matches the
    word case-insensitively, so a driver message spelling it EMAIL / Email
    must still be reported as the e-mail duplicate."""
    from django.db import IntegrityError

    from leads.serializer import LeadCreateSerializer

    def _raise(self, **kwargs):
        raise IntegrityError('duplicate key value violates unique constraint "LEAD_EMAIL_UNIQUE"')

    monkeypatch.setattr(LeadCreateSerializer, "save", _raise)
    resp = client_for(member).post("/api/leads/", {"first_name": "Caps"}, format="json")
    assert resp.status_code == 400
    assert resp.json() == {"error": True, "errors": {
        "email": ["A lead with this email already exists in your organization."]}}