"""LeadCreateSerializer (serializer.py:143-299): BR-01 limits, BR-04 e-mail
uniqueness, FR-06 e-mail required for "converted", FR-07 source hook, and the
currency default in ``create``.

EP: one invalid value per test. BVA: 3 points (just below / at / just above)
on every limit: probability 0 and 100 (integer step 1), opportunity_amount 0.00
(step 0.01) and the max_digits=12/decimal_places=2 ceiling 9 999 999 999.99.
"""

from decimal import Decimal

import pytest

from leads.models import Lead
from leads.serializer import LeadCreateSerializer

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


def _ser(req, data, instance=None, partial=False, context=None):
    return LeadCreateSerializer(
        data=data,
        instance=instance,
        request_obj=req,
        partial=partial,
        context=context or {},
    )


# ---------------------------------------------------------------- BR-01 BVA
PROB_BVA = [
    ("P-lo-below", -1, False),
    ("P-lo-at", 0, True),
    ("P-lo-above", 1, True),
    ("P-hi-below", 99, True),
    ("P-hi-at", 100, True),
    ("P-hi-above", 101, False),
]


@pytest.mark.req("BR-01", "FR-04")
@pytest.mark.technique("BVA")
@pytest.mark.parametrize("case,value,valid", PROB_BVA, ids=[c[0] for c in PROB_BVA])
def test_probability_bva(case, value, valid, org, admin, req_for):
    ser = _ser(req_for(admin), {"first_name": "B", "probability": value})
    assert ser.is_valid() is valid, ser.errors
    if valid:
        assert ser.save(org=org, created_by=admin.user).probability == value
    else:
        assert list(ser.errors) == ["probability"]
        expected = "greater than or equal to 0" if value < 0 else "less than or equal to 100"
        assert expected in str(ser.errors["probability"][0])
        assert Lead.objects.count() == 0


AMOUNT_BVA = [
    ("A-lo-below", "-0.01", False),
    ("A-lo-at", "0.00", True),
    ("A-lo-above", "0.01", True),
    ("A-hi-below", "9999999999.98", True),
    ("A-hi-at", "9999999999.99", True),
    ("A-hi-above", "10000000000.00", False),
]


@pytest.mark.req("BR-01", "FR-04")
@pytest.mark.technique("BVA")
@pytest.mark.parametrize("case,value,valid", AMOUNT_BVA, ids=[c[0] for c in AMOUNT_BVA])
def test_opportunity_amount_bva(case, value, valid, org, admin, req_for):
    ser = _ser(req_for(admin), {"first_name": "B", "opportunity_amount": value})
    assert ser.is_valid() is valid, ser.errors
    if valid:
        lead = ser.save(org=org, created_by=admin.user)
        lead.refresh_from_db()
        assert lead.opportunity_amount == Decimal(value)
    else:
        assert list(ser.errors) == ["opportunity_amount"]
        assert Lead.objects.count() == 0


# ---------------------------------------------------------------- BR-01 EP
NUMERIC_EP = [
    ("probability", "abc", "not-an-int"),
    ("probability", "50.5", "fraction"),
    ("probability", 10**6, "far-above"),
    ("probability", -(10**6), "far-below"),
    ("opportunity_amount", "1.001", "3-decimals"),
    ("opportunity_amount", "ten", "not-a-number"),
    ("opportunity_amount", "-5", "negative-int"),
]


@pytest.mark.req("BR-01", "FR-04")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("field,value,case", NUMERIC_EP, ids=[c[2] for c in NUMERIC_EP])
def test_numeric_invalid_classes(field, value, case, org, admin, req_for):
    ser = _ser(req_for(admin), {"first_name": "E", field: value})
    assert not ser.is_valid()
    assert list(ser.errors) == [field]


@pytest.mark.req("BR-01", "FR-04")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("field", ["probability", "opportunity_amount"])
def test_numeric_null_and_absent_are_valid(field, org, admin, req_for):
    assert _ser(req_for(admin), {"first_name": "E", field: None}).is_valid()
    assert _ser(req_for(admin), {"first_name": "E"}).is_valid()


# ---------------------------------------------------------------- BR-04
# Decision table for validate_email:
#   C1 value empty | C2 update (instance) | C3 another lead has it (iexact) | outcome
# E1  T              -                     -                                 accept, no query
# E2  F              F                     F                                 accept
# E3  F              F                     T                                 reject
# E4  F              T                     F (only itself has it)            accept
# E5  F              T                     T                                 reject


@pytest.mark.req("BR-04", "FR-05")
@pytest.mark.technique("DT")
@pytest.mark.parametrize("empty", ["", None], ids=["E1-empty", "E1-null"])
def test_dt_e1_empty_email_is_exempt(empty, org, admin, make_lead, req_for):
    make_lead(org, admin, email="")
    ser = _ser(req_for(admin), {"first_name": "A", "email": empty})
    assert ser.is_valid(), ser.errors
    ser.save(org=org, created_by=admin.user)
    ser2 = _ser(req_for(admin), {"first_name": "B", "email": empty})
    assert ser2.is_valid(), ser2.errors


@pytest.mark.req("BR-04", "FR-05")
@pytest.mark.technique("DT")
def test_dt_e2_new_unique_email_accepted(org, admin, make_lead, req_for):
    make_lead(org, admin, email="someone@x.example.com")
    assert _ser(req_for(admin), {"email": "new@x.example.com"}).is_valid()


@pytest.mark.req("BR-04", "FR-05")
@pytest.mark.technique("DT")
@pytest.mark.parametrize(
    "variant",
    ["dup@x.example.com", "DUP@X.EXAMPLE.COM", "Dup@X.example.com"],
    ids=["E3-same-case", "E3-upper", "E3-mixed"],
)
def test_dt_e3_duplicate_email_rejected_case_insensitive(
    variant, org, member, member2, make_lead, req_for
):
    """Stored by one member, re-submitted by another member in any case."""
    make_lead(org, member, email="dup@x.example.com")
    ser = _ser(req_for(member2), {"first_name": "D", "email": variant})
    assert not ser.is_valid()
    assert ser.errors["email"][0] == (
        "Another lead in this organisation already uses that email address."
    )
    assert Lead.objects.filter(email__iexact="dup@x.example.com").count() == 1


@pytest.mark.req("BR-04", "FR-05")
@pytest.mark.technique("DT")
def test_dt_e4_update_keeps_its_own_email(org, admin, make_lead, req_for):
    lead = make_lead(org, admin, email="self@x.example.com")
    ser = _ser(req_for(admin), {"email": "SELF@x.example.com"}, instance=lead, partial=True)
    assert ser.is_valid(), ser.errors


@pytest.mark.req("BR-04", "FR-05")
@pytest.mark.technique("DT")
def test_dt_e5_update_to_another_leads_email_rejected(org, admin, make_lead, req_for):
    make_lead(org, admin, email="taken@x.example.com")
    lead = make_lead(org, admin, email="mine@x.example.com")
    ser = _ser(req_for(admin), {"email": "taken@x.example.com"}, instance=lead, partial=True)
    assert not ser.is_valid()
    assert list(ser.errors) == ["email"]


@pytest.mark.req("BR-04", "FR-05")
@pytest.mark.technique("EP")
def test_same_email_in_another_org_is_allowed(org, other_org, admin, make_profile, make_lead, req_for):
    make_lead(other_org, make_profile(other_org, role="ADMIN"), email="cross@x.example.com")
    assert _ser(req_for(admin), {"email": "cross@x.example.com"}).is_valid()


@pytest.mark.req("BR-04")
@pytest.mark.technique("EP")
def test_repeated_create_does_not_duplicate(org, admin, req_for):
    first = _ser(req_for(admin), {"first_name": "R", "email": "rep@x.example.com"})
    assert first.is_valid()
    first.save(org=org, created_by=admin.user)
    second = _ser(req_for(admin), {"first_name": "R", "email": "rep@x.example.com"})
    assert not second.is_valid()
    assert Lead.objects.filter(email="rep@x.example.com").count() == 1


@pytest.mark.req("FR-05")
@pytest.mark.technique("EP")
def test_malformed_email_rejected(org, admin, req_for):
    ser = _ser(req_for(admin), {"first_name": "M", "email": "not-an-email"})
    assert not ser.is_valid()
    assert list(ser.errors) == ["email"]


# ---------------------------------------------------------------- FR-06 __init__
# Decision: initial_data non-empty AND initial_data.status == "converted"
#   -> email required.


@pytest.mark.req("FR-06", "BR-03")
@pytest.mark.technique("DT")
@pytest.mark.parametrize(
    "data,email_required",
    [
        ({}, False),
        ({"first_name": "X", "status": "assigned"}, False),
        ({"first_name": "X", "status": "converted"}, True),
        ({"first_name": "X"}, False),
    ],
    ids=["I1-empty-data", "I2-other-status", "I3-converted", "I4-no-status"],
)
def test_init_email_required_only_when_creating_as_converted(data, email_required, org, admin, req_for):
    ser = _ser(req_for(admin), data)
    assert ser.fields["email"].required is email_required
    # names are always optional on this serializer
    for name in ("first_name", "last_name", "salutation"):
        assert ser.fields[name].required is False
    assert ser.org == org


@pytest.mark.req("FR-06")
@pytest.mark.technique("EP")
def test_create_as_converted_without_email_rejected(org, admin, req_for):
    ser = _ser(req_for(admin), {"first_name": "X", "status": "converted"})
    assert not ser.is_valid()
    assert list(ser.errors) == ["email"]
    assert ser.errors["email"][0].code == "required"


@pytest.mark.req("FR-07")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "ua,app,legacy",
    [(None, None, False), ("Dart/3.1 (dart:io)", None, True), ("Dart/3.1", "1.20", False), ("Mozilla/5.0", None, False)],
    ids=["no-ua", "old-phone", "new-phone-with-header", "browser"],
)
def test_init_legacy_phone_flag(ua, app, legacy, org, admin, req_for):
    ser = _ser(req_for(admin, user_agent=ua, app_header=app), {"first_name": "X"})
    assert ser.legacy_phone is legacy


# ---------------------------------------------------------------- FR-07 validate_source
@pytest.mark.req("FR-07")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "value,valid",
    [("call", True), ("", True), ("nonsense", False), ("CALL", False)],
    ids=["active-key", "blank", "unknown", "uppercase-from-browser"],
)
def test_validate_source_through_serializer(value, valid, org, admin, req_for):
    ser = _ser(req_for(admin), {"first_name": "S", "source": value})
    assert ser.is_valid() is valid, ser.errors
    if not valid:
        assert ser.errors["source"][0] == "Choose one of your lead sources."


@pytest.mark.req("FR-07")
@pytest.mark.technique("EP")
def test_validate_source_keeps_stored_value_on_update(org, admin, make_lead, req_for):
    lead = make_lead(org, admin, source="retired-key")
    ser = _ser(req_for(admin), {"source": "retired-key"}, instance=lead, partial=True)
    assert ser.is_valid(), ser.errors


# ---------------------------------------------------------------- create(): currency default
# C1 currency given | C2 amount truthy | C3 request in context | C4 request has profile | C5 org truthy
@pytest.mark.req("FR-01")
@pytest.mark.technique("DT")
def test_create_defaults_currency_from_org(org, admin, req_for):
    org.default_currency = "EUR"
    org.save()
    req = req_for(admin)
    ser = _ser(req, {"first_name": "C", "opportunity_amount": "10.00"}, context={"request": req})
    assert ser.is_valid(), ser.errors
    assert ser.save(org=org, created_by=admin.user).currency == "EUR"


@pytest.mark.req("FR-01")
@pytest.mark.technique("DT")
@pytest.mark.parametrize(
    "case",
    ["currency-given", "no-amount", "zero-amount", "no-request", "request-without-profile", "profile-without-org"],
)
def test_create_does_not_default_currency(case, org, admin, req_for):
    from types import SimpleNamespace

    org.default_currency = "EUR"
    org.save()
    req = req_for(admin)
    data = {"first_name": "C", "opportunity_amount": "10.00"}
    context = {"request": req}
    expected = None
    if case == "currency-given":
        data["currency"] = "USD"
        expected = "USD"
    elif case == "no-amount":
        del data["opportunity_amount"]
    elif case == "zero-amount":
        data["opportunity_amount"] = "0.00"
    elif case == "no-request":
        context = {}
    elif case == "request-without-profile":
        context = {"request": SimpleNamespace(META={})}
    elif case == "profile-without-org":
        context = {"request": SimpleNamespace(profile=SimpleNamespace(org=None))}
    ser = _ser(req, data, context=context)
    assert ser.is_valid(), ser.errors
    assert ser.save(org=org, created_by=admin.user).currency == expected
