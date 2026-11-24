"""Mutants of the first mutation run that were WRONGLY classified as
equivalent (teacher review, finding F4). Each is observable; each test below
kills it. Mutant ids refer to docs/team/results/area1_mutation_analysis.md
section 3 (first-run numbering).

#2   LeadCreateSerializer.__init__: kwargs.pop("request_obj", None) -> pop("request_obj")
     The exception TYPE is observable behaviour (AttributeError vs KeyError).
#21  convert_lead_to_account: Comment filter loses content_type=lead_ct
#25  convert_lead_to_account: Attachments filter loses content_type=lead_ct
     Killed with the "duplicate UUID" technique: a comment / attachment of
     ANOTHER model whose object_id equals the lead's UUID (constructible: the
     generic relation stores only (content_type, object_id)).
#23  convert_lead_to_account: Comment filter loses org=
#27  convert_lead_to_account: Attachments filter loses org=
     Killed with deliberately inconsistent cross-org data, exactly as #16 was:
     a row of ANOTHER org that points at this lead.
#34  convert_lead_to_account: contact.save(update_fields=["account"]) ->
     update_fields=None (lost update). Killed DETERMINISTICALLY by simulating
     the concurrent writer at the one point between load (get_or_create) and
     save where the code yields to another function (has_contact_access): the
     spy changes the contact row in the DB, then returns. The original writes
     only `account` and keeps the concurrent change; the mutant writes every
     field from its stale copy and erases it.
"""

import pytest
from django.contrib.contenttypes.models import ContentType

import leads.services as services
from accounts.models import Account
from common.models import Attachments, Comment
from contacts.models import Contact
from leads.serializer import LeadCreateSerializer
from leads.services import convert_lead_to_account

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


@pytest.mark.req("FR-01")
@pytest.mark.technique("EP")
def test_serializer_without_request_obj_raises_attribute_error_not_key_error():
    """kills #2: the documented contract is 'request_obj is optional to pop,
    then required to read' -> AttributeError on None.profile."""
    with pytest.raises(AttributeError):
        LeadCreateSerializer(data={"first_name": "x"})


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_conversion_does_not_move_other_models_rows_sharing_the_lead_uuid(
    org, admin, make_lead, make_contact, req_for
):
    """kills #21 / #25 (duplicate-UUID technique)."""
    lead = make_lead(org, admin, company_name="Dup UUID Co", email="dup@x.example.com")
    contact_ct = ContentType.objects.get_for_model(Contact)
    Comment.objects.create(org=org, content_type=contact_ct, object_id=lead.id,
                           comment="other-model")
    Attachments.objects.create(org=org, content_type=contact_ct, object_id=lead.id,
                               file_name="other-model.txt",
                               attachment="attachments/other-model.txt")
    convert_lead_to_account(lead, req_for(admin))
    for model, key in ((Comment, {"comment": "other-model"}),
                       (Attachments, {"file_name": "other-model.txt"})):
        row = model.objects.get(**key)
        assert (row.content_type, row.object_id) == (contact_ct, lead.id)


@pytest.mark.req("FR-10", "BR-02")
@pytest.mark.technique("EP")
def test_conversion_does_not_move_another_orgs_rows_pointing_at_the_lead(
    org, other_org, admin, make_lead, req_for
):
    """kills #23 / #27 (inconsistent cross-org data, as #16)."""
    lead = make_lead(org, admin, company_name="Tenant Co", email="tenant@x.example.com")
    lead_ct = ContentType.objects.get_for_model(lead.__class__)
    # Model.save() refuses an org that differs from the referenced object's
    # org (defence in depth), so the inconsistent row is made the way a bad
    # import / manual SQL would: created consistent, then re-homed by UPDATE.
    c = Comment.objects.create(org=org, content_type=lead_ct, object_id=lead.id,
                               comment="foreign")
    a = Attachments.objects.create(org=org, content_type=lead_ct, object_id=lead.id,
                                   file_name="foreign.txt", attachment="attachments/foreign.txt")
    Comment.objects.filter(pk=c.pk).update(org=other_org)
    Attachments.objects.filter(pk=a.pk).update(org=other_org)
    convert_lead_to_account(lead, req_for(admin))
    for model, key in ((Comment, {"comment": "foreign"}),
                       (Attachments, {"file_name": "foreign.txt"})):
        row = model.objects.get(**key)
        assert (row.content_type, row.object_id, row.org_id) == (lead_ct, lead.id, other_org.id)


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_linking_existing_contact_does_not_overwrite_a_concurrent_change(
    org, admin, make_lead, make_contact, req_for, monkeypatch
):
    """kills #34 (lost update) with a deterministic interleaving."""
    contact = make_contact(org, admin, email="race@x.example.com", account=None)
    lead = make_lead(org, admin, company_name="Race Co", email="race@x.example.com")
    real = services.has_contact_access

    def concurrent_writer(profile, c):
        Contact.objects.filter(pk=c.pk).update(first_name="ChangedConcurrently")
        return real(profile, c)

    monkeypatch.setattr(services, "has_contact_access", concurrent_writer)
    account, linked, _ = convert_lead_to_account(lead, req_for(admin))
    assert linked.pk == contact.pk
    contact.refresh_from_db()
    assert contact.account_id == account.id
    assert contact.first_name == "ChangedConcurrently"
    assert Account.objects.filter(pk=account.pk).exists()
