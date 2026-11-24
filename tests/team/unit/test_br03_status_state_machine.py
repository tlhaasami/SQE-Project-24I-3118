"""BR-03 / FR-06 / FR-08 / FR-10: the lead status state machine.

States: assigned, in process, recycled, closed (working, mutually reachable)
and converted (terminal). The serializer guard is
``LeadCreateSerializer.validate_status`` (serializer.py:210-250); the sets come
from ``leads.workflow``.

State-transition coverage: all 25 (from, to) pairs are executed against the
real serializer with a stored lead as ``instance``: every allowed transition
(20, incl. the 4 x -> converted that start a conversion) and every disallowed
one (the 5 transitions out of / back into ``converted``), i.e. at least one
disallowed transition from each state that has any (only ``converted`` has).
"""

import itertools

import pytest

from leads.serializer import LeadCreateSerializer
from leads.workflow import CLOSING_STATUSES, EMAIL_REQUIRED_STATUSES, IRREVERSIBLE_STATUSES

pytestmark = [pytest.mark.django_db, pytest.mark.unit]

STATES = ["assigned", "in process", "recycled", "closed", "converted"]
WORKING = STATES[:4]


@pytest.mark.req("BR-03")
def test_workflow_sets_are_exactly_the_documented_ones():
    assert IRREVERSIBLE_STATUSES == {"converted"}
    assert CLOSING_STATUSES == {"closed"}
    assert EMAIL_REQUIRED_STATUSES == {"converted"}
    # closed is reversible: it must not be in the irreversible set
    assert not (CLOSING_STATUSES & IRREVERSIBLE_STATUSES)


def _validate(lead, request, status):
    ser = LeadCreateSerializer(
        data={"status": status}, instance=lead, request_obj=request, partial=True
    )
    return ser.is_valid(), ser.errors


ALLOWED = [(f, t) for f, t in itertools.product(WORKING, STATES)]
DISALLOWED = [("converted", t) for t in STATES]


@pytest.mark.req("BR-03", "FR-08", "FR-10")
@pytest.mark.technique("ST")
@pytest.mark.parametrize("src,dst", ALLOWED, ids=[f"T-{f}->{t}" for f, t in ALLOWED])
def test_allowed_transition(src, dst, org, admin, make_lead, req_for):
    lead = make_lead(org, admin, status=src, email=f"st-{src[:3]}-{dst[:3]}@x.example.com")
    ok, errors = _validate(lead, req_for(admin), dst)
    assert ok, errors


@pytest.mark.req("BR-03", "FR-10")
@pytest.mark.technique("ST")
@pytest.mark.parametrize("src,dst", DISALLOWED, ids=[f"X-{f}->{t}" for f, t in DISALLOWED])
def test_disallowed_transition_out_of_converted(src, dst, org, admin, make_lead, req_for):
    lead = make_lead(org, admin, status=src, email="conv@x.example.com")
    ok, errors = _validate(lead, req_for(admin), dst)
    assert not ok
    assert list(errors) == ["status"]
    msg = str(errors["status"][0])
    if dst == "converted":
        assert msg.startswith("This lead is already converted.")
        assert "second opportunity" in msg
    else:
        assert msg.startswith(f"A converted lead cannot be changed back to '{dst}'.")
    lead.refresh_from_db()
    assert lead.status == "converted"


# ---- Decision table for validate_status ------------------------------------
# C1 instance is None | C2 current in IRREVERSIBLE | C3 value == current | outcome
# R1  T                 -                            -                     accept (create)
# R2  F                 F                            -                     accept
# R3  F                 T                            T                     reject "already"
# R4  F                 T                            F                     reject "changed back"


@pytest.mark.req("BR-03", "FR-06")
@pytest.mark.technique("DT")
@pytest.mark.parametrize("status", STATES, ids=[f"R1-create-as-{s}" for s in STATES])
def test_dt_r1_create_accepts_every_status(status, org, admin, req_for):
    ser = LeadCreateSerializer(
        data={"first_name": "N", "status": status, "email": f"c-{status.replace(' ', '')}@x.example.com"},
        request_obj=req_for(admin),
    )
    assert ser.is_valid(), ser.errors
    assert ser.validated_data["status"] == status


@pytest.mark.req("BR-03")
@pytest.mark.technique("DT")
def test_dt_r2_direct_call_working_status_returns_value(org, admin, make_lead, req_for):
    lead = make_lead(org, admin, status="closed")
    ser = LeadCreateSerializer(data={}, instance=lead, request_obj=req_for(admin), partial=True)
    assert ser.validate_status("assigned") == "assigned"


@pytest.mark.req("BR-03", "FR-06")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("bad", ["open", "Converted", "converted "], ids=["unknown", "wrong-case", "trailing-space"])
def test_status_not_in_choices_is_rejected(bad, org, admin, req_for):
    ser = LeadCreateSerializer(data={"first_name": "N", "status": bad}, request_obj=req_for(admin))
    assert not ser.is_valid()
    assert list(ser.errors) == ["status"]


@pytest.mark.req("FR-06")
@pytest.mark.technique("EP")
@pytest.mark.xfail(
    strict=True,
    reason="DEF-A1-002: blank/null status is accepted (model blank=True,null=True), "
    "FR-06 says status must be one of the five values",
)
@pytest.mark.parametrize("bad", ["", None], ids=["empty", "null"])
def test_blank_or_null_status_is_rejected(bad, org, admin, req_for):
    ser = LeadCreateSerializer(data={"first_name": "N", "status": bad}, request_obj=req_for(admin))
    assert not ser.is_valid()
