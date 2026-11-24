"""BR-02a / FR-03 / FR-12 / FR-13: who may open, edit and delete a lead.

Critical module (docs/team/mcc/mcc_tables.md). Atomic conditions:

    A = profile.role == "ADMIN"                 (is_org_admin, permissions.py:50)
    B = profile.user.is_superuser is True       (is_org_admin, permissions.py:53)
    C = profile.user_id == lead.created_by_id   (access.py:31 / 40)
    D = profile.id in {assignees}               (access.py:33)

has_lead_access  = (A or B) or C or D
may_delete_lead  = (A or B) or C

Every one of the 16 (resp. 8) input combinations is a separate test case with
the MCC row id in the pytest id (``M01`` .. ``M16``, ``D1`` .. ``D8``). Because
Python's ``or`` short-circuits, rows that share a prefix of True conditions
evaluate the same conditions; the table in mcc_tables.md lists, for each row,
which conditions are actually evaluated, and ``test_short_circuit_*`` proves it
with query counts (D is the only condition that needs a query).
"""

import pytest

from common.permissions import is_org_admin
from leads.access import has_lead_access, may_delete_lead, visible_leads_qs

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


def _actor(org, make_profile, a, b):
    return make_profile(org, role="ADMIN" if a else "USER", superuser=b)


def _lead_for(org, actor, make_profile, make_lead, c, d):
    """A lead whose creator is ``actor`` iff c, assigned to ``actor`` iff d."""
    owner = actor if c else make_profile(org, role="USER")
    assignees = [actor] if d else [make_profile(org, role="USER")]
    return make_lead(org, owner, assignees=assignees)


# (row id, A, B, C, D, expected has_lead_access, conditions evaluated)
MCC_ACCESS = [
    ("M01", 0, 0, 0, 0, False, "A,B,C,D"),
    ("M02", 0, 0, 0, 1, True, "A,B,C,D"),
    ("M03", 0, 0, 1, 0, True, "A,B,C"),
    ("M04", 0, 0, 1, 1, True, "A,B,C"),
    ("M05", 0, 1, 0, 0, True, "A,B"),
    ("M06", 0, 1, 0, 1, True, "A,B"),
    ("M07", 0, 1, 1, 0, True, "A,B"),
    ("M08", 0, 1, 1, 1, True, "A,B"),
    ("M09", 1, 0, 0, 0, True, "A"),
    ("M10", 1, 0, 0, 1, True, "A"),
    ("M11", 1, 0, 1, 0, True, "A"),
    ("M12", 1, 0, 1, 1, True, "A"),
    ("M13", 1, 1, 0, 0, True, "A"),
    ("M14", 1, 1, 0, 1, True, "A"),
    ("M15", 1, 1, 1, 0, True, "A"),
    ("M16", 1, 1, 1, 1, True, "A"),
]


@pytest.mark.req("BR-02", "FR-03", "FR-12")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize(
    "row,a,b,c,d,expected,evaluated", MCC_ACCESS, ids=[r[0] for r in MCC_ACCESS]
)
def test_has_lead_access_mcc(
    row, a, b, c, d, expected, evaluated, org, make_profile, make_lead
):
    actor = _actor(org, make_profile, a, b)
    lead = _lead_for(org, actor, make_profile, make_lead, c, d)
    assert has_lead_access(actor, lead) is expected
    # The queryset form must give the same answer (one rule, asked two ways).
    assert visible_leads_qs(actor).filter(pk=lead.pk).exists() is expected


# (row id, A, B, C, expected may_delete_lead)  D is not an input of the rule:
# every row is run with the actor ALSO assigned, to prove assignment does not
# grant delete (FR-13).
MCC_DELETE = [
    ("D1", 0, 0, 0, False),
    ("D2", 0, 0, 1, True),
    ("D3", 0, 1, 0, True),
    ("D4", 0, 1, 1, True),
    ("D5", 1, 0, 0, True),
    ("D6", 1, 0, 1, True),
    ("D7", 1, 1, 0, True),
    ("D8", 1, 1, 1, True),
]


@pytest.mark.req("BR-02", "FR-13")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize("row,a,b,c,expected", MCC_DELETE, ids=[r[0] for r in MCC_DELETE])
def test_may_delete_lead_mcc(row, a, b, c, expected, org, make_profile, make_lead):
    actor = _actor(org, make_profile, a, b)
    lead = _lead_for(org, actor, make_profile, make_lead, c, d=True)
    assert may_delete_lead(actor, lead) is expected


# ---- MC/DC independence pairs (subset of the MCC rows above, re-asserted) --
# For an OR decision the pair for condition X is (all-false row, row with only
# X true): the outcome flips False -> True and only X changed.
MCDC_ACCESS_PAIRS = [
    ("A", "M01", "M09"),
    ("B", "M01", "M05"),
    ("C", "M01", "M03"),
    ("D", "M01", "M02"),
]


@pytest.mark.req("BR-02")
@pytest.mark.technique("MCDC")
@pytest.mark.parametrize("cond,false_row,true_row", MCDC_ACCESS_PAIRS, ids=lambda v: v)
def test_has_lead_access_mcdc_pair(cond, false_row, true_row, org, make_profile, make_lead):
    rows = {r[0]: r for r in MCC_ACCESS}
    results = []
    for rid in (false_row, true_row):
        _, a, b, c, d, expected, _ = rows[rid]
        actor = _actor(org, make_profile, a, b)
        lead = _lead_for(org, actor, make_profile, make_lead, c, d)
        results.append(has_lead_access(actor, lead))
    assert results == [False, True]
    # Exactly one condition differs between the two rows.
    fa, ta = rows[false_row][1:5], rows[true_row][1:5]
    assert sum(x != y for x, y in zip(fa, ta)) == 1


# ---- Short-circuit evidence: D (the M2M lookup) is evaluated only when A, B
# and C are all False. A, B, C read loaded attributes; D runs one query.


@pytest.mark.req("BR-02")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize(
    "a,b,c,queries",
    [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)],
    ids=["A-true-stops", "B-true-stops", "C-true-stops", "all-false-reaches-D"],
)
def test_short_circuit_query_count(
    a, b, c, queries, org, make_profile, make_lead, django_assert_num_queries
):
    actor = _actor(org, make_profile, a, b)
    lead = _lead_for(org, actor, make_profile, make_lead, c, d=False)
    actor.user  # make sure the related user is cached (A/B read it)
    with django_assert_num_queries(queries):
        has_lead_access(actor, lead)


# ---- is_org_admin (permissions.py:11-53), its own MCC over P, A, B ---------
# P = profile is None.  When P is True nothing else can be evaluated (there is
# no profile), so the 8 combinations collapse to 5 feasible rows.


@pytest.mark.req("BR-02")
@pytest.mark.technique("MCC")
def test_is_org_admin_none_profile_is_not_admin():
    assert is_org_admin(None) is False


@pytest.mark.req("BR-02")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize(
    "role,superuser,expected",
    [("USER", False, False), ("USER", True, True), ("ADMIN", False, True), ("ADMIN", True, True)],
    ids=["I2-user", "I3-superuser", "I4-admin", "I5-admin-superuser"],
)
def test_is_org_admin_rows(role, superuser, expected, org, make_profile):
    assert is_org_admin(make_profile(org, role=role, superuser=superuser)) is expected


class _Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


@pytest.mark.req("BR-02")
@pytest.mark.technique("EP")
@pytest.mark.parametrize(
    "profile,expected",
    [
        (_Obj(), False),  # no role, no user attribute at all
        (_Obj(role="admin"), False),  # role is case-sensitive
        (_Obj(role="USER", user=None), False),  # user missing
        (_Obj(role="USER", user=_Obj()), False),  # user without is_superuser
        (_Obj(role="USER", user=_Obj(is_superuser=1)), False),  # truthy, not True
        (_Obj(role="USER", user=_Obj(is_superuser="True")), False),
        (_Obj(role="USER", user=_Obj(is_superuser=True)), True),
    ],
    ids=["no-attrs", "role-lowercase", "user-None", "user-no-flag", "flag-int-1", "flag-str", "flag-True"],
)
def test_is_org_admin_equivalence_classes(profile, expected):
    """``is_superuser`` must be literally True; role must be exactly "ADMIN"."""
    assert is_org_admin(profile) is expected


@pytest.mark.req("BR-02", "FR-03")
@pytest.mark.technique("EP")
def test_visible_leads_qs_is_org_scoped_and_not_duplicated(
    org, other_org, make_profile, make_lead
):
    """An admin sees every lead of *their* org only; a member assigned twice
    over (creator and assignee) gets the lead once."""
    adm = make_profile(org, role="ADMIN")
    mem = make_profile(org, role="USER")
    foreign = make_profile(other_org, role="ADMIN")
    own = make_lead(org, mem, assignees=[mem, make_profile(org)])
    other = make_lead(org, adm)
    make_lead(other_org, foreign)
    assert set(visible_leads_qs(adm)) == {own, other}
    assert list(visible_leads_qs(mem)) == [own]
