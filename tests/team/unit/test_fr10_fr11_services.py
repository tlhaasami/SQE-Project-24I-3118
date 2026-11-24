"""FR-10 / FR-11 / BR-02b / BR-03: ``leads.services`` (conversion).

conversion_account_name, conversion_refusal, _move_interactions and
convert_lead_to_account against the real models.
"""

from decimal import Decimal

import pytest
from rest_framework.exceptions import ValidationError

import leads.services as services
from accounts.models import Account
from common.models import Attachments, Comment
from common.testing import set_modules_off
from contacts.models import Contact
from interactions.models import Interaction
from leads.services import (
    CONVERSION_REFUSED,
    _move_interactions,
    conversion_account_name,
    conversion_refusal,
    convert_lead_to_account,
)
from opportunity.models import Opportunity

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


# ---------------------------------------------------------------- account name
NAME_ROWS = [
    ("N1", {"company_name": "Acme"}, "Acme"),
    ("N2", {"company_name": "", "first_name": " Ada ", "last_name": "Lovelace"}, "Ada Lovelace"),
    ("N3", {"company_name": None, "first_name": None, "last_name": "Solo"}, "Solo"),
    ("N4", {"company_name": None, "first_name": "  ", "last_name": None}, "Lead {id}"),
]


@pytest.mark.req("FR-10")
@pytest.mark.technique("DT")
@pytest.mark.parametrize("row,fields,expected", NAME_ROWS, ids=[r[0] for r in NAME_ROWS])
def test_conversion_account_name(row, fields, expected, org, admin, make_lead):
    lead = make_lead(org, admin, **fields)
    assert conversion_account_name(lead) == expected.format(id=lead.id)


# ---------------------------------------------------------------- refusal (BR-02b, FR-11)
# R1 no same-named account                        -> None
# R2 same-named account the caller can open        -> None
# R3 same-named account the caller cannot open     -> message
# R4 same as R3 but caller is ADMIN                -> None
@pytest.mark.req("BR-02", "FR-11")
@pytest.mark.technique("DT")
def test_refusal_r1_no_matching_account(org, member, make_lead, req_for):
    lead = make_lead(org, member, company_name="Nobody Inc")
    assert conversion_refusal(req_for(member), lead) is None


@pytest.mark.req("BR-02", "FR-11")
@pytest.mark.technique("DT")
def test_refusal_r2_matching_account_accessible(org, member, make_lead, make_account, req_for):
    make_account(org, member, "Mine Ltd")
    lead = make_lead(org, member, company_name="MINE LTD")
    assert conversion_refusal(req_for(member), lead) is None


@pytest.mark.req("BR-02", "FR-11")
@pytest.mark.technique("DT")
def test_refusal_r3_matching_account_not_accessible(org, admin, member, make_lead, make_account, req_for):
    make_account(org, admin, "Secret Corp")
    lead = make_lead(org, member, company_name="secret corp")
    assert conversion_refusal(req_for(member), lead) == CONVERSION_REFUSED.format(name="Secret Corp")


@pytest.mark.req("BR-02", "FR-11")
@pytest.mark.technique("DT")
def test_refusal_r4_admin_may_convert_into_any_account(org, admin, member, make_lead, make_account, req_for):
    make_account(org, member, "Secret Corp")
    lead = make_lead(org, member, company_name="Secret Corp")
    assert conversion_refusal(req_for(admin), lead) is None


@pytest.mark.req("BR-02", "FR-11")
@pytest.mark.technique("EP")
def test_refusal_ignores_other_orgs_account(org, other_org, member, make_profile, make_lead, make_account, req_for):
    make_account(other_org, make_profile(other_org, role="ADMIN"), "Shared Name")
    lead = make_lead(org, member, company_name="Shared Name")
    assert conversion_refusal(req_for(member), lead) is None


# ---------------------------------------------------------------- _move_interactions
@pytest.mark.req("FR-10")
@pytest.mark.technique("DT")
@pytest.mark.parametrize(
    "with_contact,with_opp",
    [(True, True), (True, False), (False, True), (False, False)],
    ids=["contact+deal", "contact-only", "deal-only", "neither"],
)
def test_move_interactions(with_contact, with_opp, org, admin, make_lead, make_account, make_contact):
    lead = make_lead(org, admin)
    other = make_lead(org, admin)
    account = make_account(org, admin, "Acc")
    contact = make_contact(org, admin) if with_contact else None
    opp = (
        Opportunity.objects.create(name="O", account=account, org=org, created_by=admin.user)
        if with_opp
        else None
    )
    mine = Interaction.objects.create(org=org, kind="call", home="lead", lead=lead)
    theirs = Interaction.objects.create(org=org, kind="call", home="lead", lead=other)
    _move_interactions(lead, contact, account, opp)
    mine.refresh_from_db()
    theirs.refresh_from_db()
    assert mine.home == ("contact" if with_contact else "account")
    assert mine.account_id == account.id
    assert mine.lead_id == lead.id  # the lead link is kept
    assert mine.contact_id == (contact.id if with_contact else None)
    assert mine.opportunity_id == (opp.id if with_opp else None)
    assert theirs.home == "lead" and theirs.account_id is None


# ---------------------------------------------------------------- convert_lead_to_account
@pytest.mark.req("FR-10", "BR-03")
@pytest.mark.technique("ST")
def test_convert_full_path_creates_account_contact_deal(
    org, admin, member, make_lead, make_tag, make_team, make_contact, req_for
):
    tag, team = make_tag(org), make_team(org)
    lead = make_lead(
        org, admin, assignees=[member], status="in process", email="conv@x.example.com",
        company_name="Conv Co", first_name="Ada", last_name="L",
        opportunity_amount=Decimal("500.00"), probability=40, source="call",
    )
    lead.tags.add(tag)
    lead.teams.add(team)
    linked = make_contact(org, admin, email="linked@x.example.com")
    lead.contacts.add(linked)
    from django.contrib.contenttypes.models import ContentType

    ct = ContentType.objects.get_for_model(lead.__class__)
    Comment.objects.create(org=org, content_type=ct, object_id=lead.id, comment="hi")
    Attachments.objects.create(org=org, content_type=ct, object_id=lead.id, file_name="f.txt", attachment="attachments/f.txt")

    account, contact, opp = convert_lead_to_account(lead, req_for(admin))

    lead.refresh_from_db()
    assert lead.status == "converted"
    assert account.name == "Conv Co" and account.email == "conv@x.example.com"
    assert list(account.tags.all()) == [tag]
    assert list(account.assigned_to.all()) == [member]
    assert list(account.teams.all()) == [team]
    acct_ct = ContentType.objects.get_for_model(Account)
    assert Comment.objects.get(comment="hi").content_type == acct_ct
    assert Attachments.objects.get(file_name="f.txt").object_id == account.id
    assert contact.email == "conv@x.example.com" and contact.account == account
    assert list(contact.assigned_to.all()) == [member]
    assert set(account.contacts.all()) == {contact, linked}
    assert opp.name == "Conv Co - Ada L"
    assert (opp.amount, opp.probability, opp.stage) == (Decimal("500.00"), 40, "QUALIFICATION")
    assert list(opp.contacts.all()) == [contact]
    assert list(opp.assigned_to.all()) == [member]
    assert Opportunity.objects.count() == 1


@pytest.mark.req("FR-11", "BR-02")
@pytest.mark.technique("DT")
def test_convert_refused_writes_nothing(org, admin, member, make_lead, make_account, req_for):
    make_account(org, admin, "Locked")
    lead = make_lead(org, member, company_name="Locked", email="l@x.example.com")
    with pytest.raises(ValidationError) as exc:
        convert_lead_to_account(lead, req_for(member))
    assert exc.value.detail == {"status": [CONVERSION_REFUSED.format(name="Locked")]}
    lead.refresh_from_db()
    assert lead.status == "assigned"
    assert Contact.objects.count() == 0 and Opportunity.objects.count() == 0


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_convert_without_email_makes_no_contact(org, admin, make_lead, req_for):
    lead = make_lead(org, admin, email=None, company_name=None, first_name="Only", last_name=None)
    account, contact, opp = convert_lead_to_account(lead, req_for(admin))
    assert contact is None
    assert account.name == "Only"
    assert opp.name == "Only" and opp.contacts.count() == 0
    assert Contact.objects.count() == 0


# Existing contact with the lead's e-mail:
#  X1 accessible, not linked to an account -> linked to the new account
#  X2 accessible, already linked elsewhere -> account kept, still added to M2M
#  X3 not accessible                       -> left alone, contact None
@pytest.mark.req("FR-10")
@pytest.mark.technique("DT")
def test_convert_x1_links_existing_unlinked_contact(org, admin, make_lead, make_contact, req_for):
    existing = make_contact(org, admin, email="ex@x.example.com")
    lead = make_lead(org, admin, email="EX@x.example.com", company_name="X1")
    account, contact, _ = convert_lead_to_account(lead, req_for(admin))
    existing.refresh_from_db()
    assert contact == existing and existing.account == account
    assert existing in account.contacts.all()
    assert Contact.objects.count() == 1


@pytest.mark.req("FR-10")
@pytest.mark.technique("DT")
def test_convert_x2_keeps_existing_contacts_account(org, admin, make_lead, make_contact, make_account, req_for):
    home = make_account(org, admin, "Home")
    existing = make_contact(org, admin, email="ex2@x.example.com", account=home)
    lead = make_lead(org, admin, email="ex2@x.example.com", company_name="X2")
    account, contact, _ = convert_lead_to_account(lead, req_for(admin))
    existing.refresh_from_db()
    assert contact == existing and existing.account == home
    assert existing in account.contacts.all()


@pytest.mark.req("FR-10", "BR-02")
@pytest.mark.technique("DT")
def test_convert_x3_hidden_contact_left_alone(org, admin, member, make_lead, make_contact, req_for):
    hidden = make_contact(org, admin, email="hid@x.example.com")
    lead = make_lead(org, member, email="hid@x.example.com", company_name="X3")
    account, contact, opp = convert_lead_to_account(lead, req_for(member))
    hidden.refresh_from_db()
    assert contact is None
    assert hidden.account is None
    assert hidden not in account.contacts.all()
    assert opp.contacts.count() == 0


# Opportunity creation decision:
#  O1 create_opportunity=False                  -> no deal
#  O2 deals module off                           -> no deal
#  O3 no amount, no first name, no company       -> no deal
#  O4 amount only (no names, no company)         -> "Opportunity <id>"
#  O5 company only                               -> "<company>"
#  O6 last name only + amount                    -> "<last>"
@pytest.mark.req("FR-10")
@pytest.mark.technique("DT")
@pytest.mark.parametrize(
    "row,kwargs,fields,deals_off,expected_name",
    [
        ("O1", {"create_opportunity": False}, {"company_name": "C"}, False, None),
        ("O2", {}, {"company_name": "C"}, True, None),
        ("O3", {}, {"company_name": None, "first_name": None, "last_name": "Z"}, False, None),
        ("O4", {}, {"company_name": None, "first_name": None, "last_name": None,
                    "opportunity_amount": Decimal("1.00")}, False, "Opportunity {id}"),
        ("O5", {}, {"company_name": "Solo Co", "first_name": None, "last_name": None}, False, "Solo Co"),
        ("O6", {}, {"company_name": None, "first_name": None, "last_name": "Last",
                    "opportunity_amount": Decimal("2.00")}, False, "Last"),
    ],
    ids=["O1-flag-off", "O2-module-off", "O3-no-data", "O4-amount-only", "O5-company-only", "O6-last-name"],
)
def test_convert_opportunity_decision(row, kwargs, fields, deals_off, expected_name, org, admin, make_lead, req_for):
    if deals_off:
        set_modules_off(org, "deals")
    lead = make_lead(org, admin, **fields)
    _, _, opp = convert_lead_to_account(lead, req_for(admin), **kwargs)
    if expected_name is None:
        assert opp is None
        assert Opportunity.objects.count() == 0
    else:
        assert opp.name == expected_name.format(id=lead.id)
        # lead.probability 0 -> "or 0" -> Opportunity.save fills the stage's
        # default (QUALIFICATION = 25, opportunity/models.py:460-465)
        assert opp.probability == 25
    lead.refresh_from_db()
    assert lead.status == "converted"


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_convert_reuses_same_named_account(org, admin, make_lead, make_account, req_for):
    existing = make_account(org, admin, "Reuse Inc")
    lead = make_lead(org, admin, company_name="reuse inc", email="r@x.example.com")
    account, _, _ = convert_lead_to_account(lead, req_for(admin))
    assert account == existing
    assert Account.objects.filter(org=org).count() == 1


@pytest.mark.req("FR-10")
@pytest.mark.technique("EP")
def test_convert_moves_interactions(org, admin, make_lead, req_for):
    lead = make_lead(org, admin, email="i@x.example.com", company_name="Int")
    i = Interaction.objects.create(org=org, kind="call", home="lead", lead=lead)
    account, contact, opp = convert_lead_to_account(lead, req_for(admin))
    i.refresh_from_db()
    assert (i.home, i.contact_id, i.account_id, i.opportunity_id) == (
        "contact", contact.id, account.id, opp.id
    )


def test_module_constant_is_used_for_refusal_message():
    assert "{name}" in services.CONVERSION_REFUSED
