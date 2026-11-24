"""Tests added after the first mutation run (mutmut 3.8.1, 73 survivors).

Each test names the surviving mutant(s) it kills (ids from
docs/team/results/area1_raw/mutation/mutmut_before_results.txt) and the
analysis class: "missing test" (behaviour never exercised) or "weak
assertion" (exercised, but the outcome was not checked). Equivalent mutants
get no test; they are argued in docs/team/results/area1_mutation_analysis.md.
"""

import datetime
from decimal import Decimal

import pytest
from django.contrib.contenttypes.models import ContentType
from django.http import QueryDict
from django.utils import timezone
from rest_framework.exceptions import ValidationError

import leads.updates as updates
from accounts.models import Account
from common.models import Attachments, Comment, CustomFieldDefinition, Notification
from interactions.models import Interaction
from leads.serializer import LeadCreateSerializer
from leads.services import (
    _move_interactions,
    conversion_refusal,
    convert_lead_to_account,
)
from leads.source_rules import NOT_A_SOURCE, check_source
from leads.sources import org_sources
from leads.updates import update_lead

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


# ------------------------------------------------------------ serializer
@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_positional_instance_argument_is_honoured(org, admin, make_lead, req_for):
    """kills __init____mutmut_7 (missing test): super().__init__(**kwargs) drops
    the positional instance, turning an update into a create."""
    lead = make_lead(org, admin, title="old")
    ser = LeadCreateSerializer(lead, data={"title": "new"}, request_obj=req_for(admin), partial=True)
    assert ser.instance is lead
    assert ser.is_valid(), ser.errors
    saved = ser.save()
    assert saved.pk == lead.pk and saved.title == "new"


@pytest.mark.req("FR-07")
@pytest.mark.technique("EP")
def test_legacy_phone_source_alias_applied_through_serializer(org, admin, req_for):
    """kills validate_source__mutmut_4 and _8 (missing test): the serializer
    must pass its legacy_phone flag on to check_source."""
    org_sources(org)
    ser = LeadCreateSerializer(
        data={"first_name": "P", "source": "CALL"},
        request_obj=req_for(admin, user_agent="Dart/2.19 (dart:io)"),
    )
    assert ser.is_valid(), ser.errors
    assert ser.validated_data["source"] == "call"


@pytest.mark.req("BR-03", "FR-10")
@pytest.mark.technique("ST")
def test_terminal_state_messages_are_exact(org, admin, make_lead, req_for):
    """kills validate_status__mutmut_6, _9.._14 (weak assertion): the client
    shows these texts; assert them completely."""
    lead = make_lead(org, admin, status="converted", email="m@x.example.com")
    again = LeadCreateSerializer(data={"status": "converted"}, instance=lead,
                                 request_obj=req_for(admin), partial=True)
    assert not again.is_valid()
    assert str(again.errors["status"][0]) == (
        "This lead is already converted. Converting it again would create a "
        "second opportunity against the same account."
    )
    back = LeadCreateSerializer(data={"status": "closed"}, instance=lead,
                                request_obj=req_for(admin), partial=True)
    assert not back.is_valid()
    assert str(back.errors["status"][0]) == (
        "A converted lead cannot be changed back to 'closed'. The account, "
        "contact and opportunity created by the conversion are not removed, so "
        "the lead would reopen with duplicates already downstream of it."
    )


@pytest.mark.req("FR-07")
@pytest.mark.technique("EP")
def test_check_source_default_is_not_legacy(org):
    """kills check_source__mutmut_1 (missing test): callers that omit
    legacy_phone (contacts, deals) must not get the phone aliases."""
    org_sources(org)
    with pytest.raises(ValueError, match=NOT_A_SOURCE):
        check_source("CALL", org, None)


# ------------------------------------------------------------ services: refusal
@pytest.mark.req("BR-02", "FR-11")
@pytest.mark.technique("DT")
def test_refusal_only_considers_same_named_account(org, admin, member, make_lead, make_account, req_for):
    """kills conversion_refusal__mutmut_5 (missing test): an inaccessible
    account with a DIFFERENT name must not block the conversion."""
    make_account(org, admin, "Somebody Else Ltd")
    lead = make_lead(org, member, company_name="Mine Ltd")
    assert conversion_refusal(req_for(member), lead) is None


# ------------------------------------------------------------ services: interactions
@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_move_interactions_touches_only_lead_homed_rows_of_the_org(
    org, other_org, admin, make_lead, make_account, make_contact
):
    """kills _move_interactions__mutmut_21 (weak assertion: updated_at),
    _26 (missing test: org filter) and _28 (missing test: home filter)."""
    lead = make_lead(org, admin)
    account = make_account(org, admin, "Acc")
    contact = make_contact(org, admin)
    old = timezone.now() - datetime.timedelta(days=3)
    homed = Interaction.objects.create(org=org, kind="call", home="lead", lead=lead)
    elsewhere = Interaction.objects.create(org=org, kind="call", home="account", lead=lead, account=account)
    foreign = Interaction.objects.create(org=other_org, kind="call", home="lead", lead=lead)
    Interaction.objects.filter(pk__in=[homed.pk, elsewhere.pk, foreign.pk]).update(updated_at=old)

    _move_interactions(lead, contact, account, None)

    for row in (homed, elsewhere, foreign):
        row.refresh_from_db()
    assert homed.home == "contact" and homed.updated_at > old
    assert (elsewhere.home, elsewhere.contact_id, elsewhere.updated_at) == ("account", None, old)
    assert (foreign.home, foreign.account_id, foreign.updated_at) == ("lead", None, old)


# ------------------------------------------------------------ services: conversion
@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_conversion_creates_new_account_when_only_other_accounts_exist(org, admin, make_lead, make_account, req_for):
    """kills convert_lead_to_account__mutmut_16 (missing test): get_or_create
    without the name lookup would hijack an unrelated account."""
    unrelated = make_account(org, admin, "Unrelated Co")
    lead = make_lead(org, admin, company_name="Brand New Co", email="bn@x.example.com")
    account, _, _ = convert_lead_to_account(lead, req_for(admin))
    assert account != unrelated
    assert account.name == "Brand New Co" and account.is_active is True  # also kills _33
    assert Account.objects.filter(org=org).count() == 2


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_conversion_moves_only_this_leads_comments_and_attachments(org, admin, make_lead, req_for):
    """kills _54, _63 (weak assertion: content type / object id not both
    checked) and _59, _69 (missing test: another lead's rows must stay)."""
    lead = make_lead(org, admin, company_name="Move Co", email="mv@x.example.com")
    other = make_lead(org, admin)
    lead_ct = ContentType.objects.get_for_model(lead.__class__)
    for target, tag in ((lead, "mine"), (other, "theirs")):
        Comment.objects.create(org=org, content_type=lead_ct, object_id=target.id, comment=tag)
        Attachments.objects.create(org=org, content_type=lead_ct, object_id=target.id,
                                   file_name=f"{tag}.txt", attachment=f"attachments/{tag}.txt")
    account, _, _ = convert_lead_to_account(lead, req_for(admin))
    acct_ct = ContentType.objects.get_for_model(Account)
    for model, key in ((Comment, {"comment": "mine"}), (Attachments, {"file_name": "mine.txt"})):
        row = model.objects.get(**key)
        assert (row.content_type, row.object_id) == (acct_ct, account.id)
    for model, key in ((Comment, {"comment": "theirs"}), (Attachments, {"file_name": "theirs.txt"})):
        row = model.objects.get(**key)
        assert (row.content_type, row.object_id) == (lead_ct, other.id)


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "fields,expected",
    [
        ({"first_name": "Ada", "last_name": "King", "company_name": "Analytical", "source": "call"},
         {"first_name": "Ada", "last_name": "King", "organization": "Analytical", "source": "call"}),
        ({"first_name": None, "last_name": None, "company_name": None, "source": None},
         {"first_name": "", "last_name": "", "organization": "", "source": ""}),
    ],
    ids=["all-present", "all-missing"],
)
def test_contact_created_from_lead_fields(fields, expected, org, admin, make_lead, req_for):
    """kills _81, _82, _86, _94, _101, _102 (weak assertion: the new
    contact's copied fields were never checked)."""
    lead = make_lead(org, admin, email="cf@x.example.com", **fields)
    _, contact, _ = convert_lead_to_account(lead, req_for(admin))
    contact.refresh_from_db()
    got = {k: getattr(contact, k) for k in expected}
    assert got == expected


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_opportunity_copies_lead_fields(org, admin, make_lead, req_for):
    """kills _169, _172, _173, _176, _178, _181, _184.._188, _190 (weak
    assertion: the deal's copied fields were never checked)."""
    lead = make_lead(
        org, admin, company_name="Deal Co", email="d@x.example.com",
        opportunity_amount=Decimal("99.50"), probability=60, source="partner",
        source_detail="fair 2026", source_ref="REF-7", description="hot lead",
        close_date=datetime.date(2026, 12, 31),
    )
    account, _, opp = convert_lead_to_account(lead, req_for(admin))
    opp.refresh_from_db()
    assert opp.account_id == account.id
    assert opp.closed_on == datetime.date(2026, 12, 31)
    assert (opp.lead_source, opp.source_detail, opp.source_ref) == ("partner", "fair 2026", "REF-7")
    assert opp.description == "hot lead"
    assert opp.created_by_id == admin.user_id
    assert (opp.amount, opp.probability) == (Decimal("99.50"), 60)


# ------------------------------------------------------------ updates
@pytest.mark.req("FR-08", "FR-09")
@pytest.mark.technique("EP")
def test_form_encoded_partial_update_keeps_unsent_fields(org, admin, make_lead, req_for):
    """kills update_lead__mutmut_18, _22, _23 (missing test): with a form /
    multipart body (QueryDict) a non-partial serializer treats an absent
    boolean as False, so sending only a title would deactivate the lead."""
    lead = make_lead(org, admin, title="old", is_active=True)
    body = QueryDict("title=new")
    assert update_lead(req_for(admin), lead, body) is None
    lead.refresh_from_db()
    assert (lead.title, lead.is_active) == ("new", True)


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_custom_fields_not_sent_are_kept(org, admin, make_lead, req_for):
    """kills update_lead__mutmut_40, _44, _49 (missing test): a PATCH that
    sends one custom field must keep the stored value of another."""
    for key, kind in (("budget", "number"), ("region", "text")):
        CustomFieldDefinition.objects.create(org=org, target_model="Lead", key=key, label=key, field_type=kind)
    lead = make_lead(org, admin, custom_fields={"budget": 5})
    assert update_lead(req_for(admin), lead, {"custom_fields": {"region": "EU"}}) is None
    lead.refresh_from_db()
    assert lead.custom_fields == {"budget": 5, "region": "EU"}


@pytest.mark.req("FR-09")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("field", ["tags", "contacts", "teams", "assigned_to"])
def test_malformed_id_list_error_names_the_field(field, org, admin, make_lead, req_for):
    """kills update_lead__mutmut_57/63/64, _67/73/74, _77/83/84, _87/93/94
    (weak assertion): the 400 must name the field that was wrong."""
    lead = make_lead(org, admin, title="keep")
    with pytest.raises(ValidationError) as exc:
        update_lead(req_for(admin), lead, {"title": "x", field: "[broken"})
    assert exc.value.detail == {field: [f"{field} must be a list of ids."]}
    lead.refresh_from_db()
    assert lead.title == "keep"


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_only_active_same_org_tags_and_same_org_teams_are_linked(
    org, other_org, admin, make_lead, req_for, make_tag, make_team
):
    """kills update_lead__mutmut_103, _104, _121 (missing test: foreign and
    inactive ids must be dropped)."""
    lead = make_lead(org, admin)
    good_tag, inactive_tag, foreign_tag = make_tag(org), make_tag(org), make_tag(other_org)
    inactive_tag.is_active = False
    inactive_tag.save()
    good_team, foreign_team = make_team(org), make_team(other_org)
    data = {
        "tags": [str(t.id) for t in (good_tag, inactive_tag, foreign_tag)],
        "teams": [str(good_team.id), str(foreign_team.id)],
    }
    assert update_lead(req_for(admin), lead, data) is None
    assert list(lead.tags.all()) == [good_tag]
    assert list(lead.teams.all()) == [good_team]


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_assigner_is_not_alerted_and_is_named_as_actor(org, admin, member, make_lead, req_for):
    """kills update_lead__mutmut_125 (missing test): assigned_by(profile)
    makes the in-app alert skip the person assigning and name them."""
    lead = make_lead(org, admin)
    Notification.objects.all().delete()
    assert update_lead(req_for(admin), lead, {"assigned_to": [str(admin.id), str(member.id)]}) is None
    alerts = list(Notification.objects.filter(entity_id=lead.id))
    assert [(n.recipient_id, n.actor_id) for n in alerts] == [(member.id, admin.id)]


class _BrokenBroker:
    def delay(self, *args):
        raise ConnectionError("broker unavailable")


@pytest.mark.req("FR-08")
@pytest.mark.technique("EP")
def test_assignment_mail_failure_does_not_break_the_update(
    org, admin, member, make_lead, req_for, monkeypatch, django_capture_on_commit_callbacks
):
    """kills update_lead__mutmut_152, _154, _162 (missing test): the e-mail is
    queued with robust=True, so a broker outage after commit is logged, not
    raised into the request."""
    lead = make_lead(org, admin)
    monkeypatch.setattr(updates, "send_email_to_assigned_user", _BrokenBroker())
    with django_capture_on_commit_callbacks(execute=True):
        result = update_lead(req_for(admin), lead, {"assigned_to": [str(member.id)]})
    assert result is None
    assert list(lead.assigned_to.all()) == [member]
