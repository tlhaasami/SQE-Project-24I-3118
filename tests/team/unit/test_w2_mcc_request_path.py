"""MCC / MC/DC on the REAL decisions of the W2 request path (review fix F2).

docs/team/mcc/mcc_tables.md sections 2-4. Every MCC row is one parametrised
test case (pytest id = row id) executed as a real HTTP request through
``LeadDetailView`` (DRF APIClient + JWT, in-memory SQLite):

Decision V  (who reaches the handler; ``get_object`` -> ``visible_leads_qs``)
    V = O and (A or B or C or D)
      O  lead.org == request.profile.org          (SQL: filter(org=profile.org))
      A  profile.role == "ADMIN"                  (Python, is_org_admin)
      B  profile.user.is_superuser is True        (Python, is_org_admin)
      C  lead.created_by == profile.user          (SQL, only when not A or B)
      D  profile in lead.assigned_to              (SQL subquery, only when not A or B)
    PATCH (non-converting edit): 200 iff V, else 404.
    DELETE: 404 if not V; else 200 iff (A or B or C) (``may_delete_lead``) else 403.

Decision P  (conversion precondition, ``LeadDetailView.patch`` lines 1025-1092)
    accept = not K and E and (not M or X)
      K  stored status in IRREVERSIBLE_STATUSES   (line 1025)
      E  e-mail after the save is non-blank       (lines 1051-1052)
      M  an account of the org has the lead's conversion name (iexact)
                                                  (services.conversion_refusal)
      X  the caller may open that account          (accounts.access.has_account_access)
    400 "already converted" | 400 email | 400 status refusal | 200 converted.
"""

import pytest

import accounts.access
import leads.services as services
import leads.views.lead_views as lead_views
from accounts.models import Account
from common.testing import _make_authenticated_client
from leads.models import Lead
from opportunity.models import Opportunity

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


def client_for(profile):
    return _make_authenticated_client(profile.user, profile.org, profile)


def detail(lead):
    return f"/api/leads/{lead.id}/"


# ======================================================================
# Decision V: visibility as used by the views, and the delete rule on top
# ======================================================================
def _v_rows():
    rows = []
    n = 0
    for o in (0, 1):
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    for d in (0, 1):
                        n += 1
                        visible = bool(o and (a or b or c or d))
                        if not visible:
                            delete = 404
                        elif a or b or c:
                            delete = 200
                        else:
                            delete = 403
                        if a:
                            evaluated = "O,A"
                        elif b:
                            evaluated = "O,A,B"
                        else:
                            evaluated = "O,A,B,C,D"
                        rows.append((f"V{n:02d}", o, a, b, c, d, visible, delete, evaluated))
    return rows


V_ROWS = _v_rows()


def _setup_v(org, other_org, make_profile, make_lead, o, a, b, c, d):
    """Actor in ``org``; lead in ``org`` iff o, created by the actor's USER
    iff c, assigned to the actor's profile iff d. O=F with C=T is a User who
    is a member of ``org`` and created a lead in ``other_org`` (legal: a User
    can belong to several orgs); O=F with D=T is a lead of ``other_org``
    whose assignee list (wrongly) holds a profile of ``org`` -- inconsistent
    data, built on purpose to show the org condition is not masked by D."""
    actor = make_profile(org, role="ADMIN" if a else "USER", superuser=bool(b))
    lead_org = org if o else other_org
    owner_profile = actor if c else make_profile(lead_org, role="USER")
    lead = Lead.objects.create(
        org=lead_org, created_by=owner_profile.user, first_name="V", last_name="Row",
        status="assigned",
    )
    lead.assigned_to.set([actor] if d else [make_profile(lead_org, role="USER")])
    return actor, lead


@pytest.mark.req("BR-02", "FR-12", "FR-03")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize(
    "row,o,a,b,c,d,visible,delete,evaluated", V_ROWS, ids=[r[0] for r in V_ROWS]
)
def test_v_mcc_patch(row, o, a, b, c, d, visible, delete, evaluated, org, other_org,
                     make_profile, make_lead):
    actor, lead = _setup_v(org, other_org, make_profile, make_lead, o, a, b, c, d)
    resp = client_for(actor).patch(detail(lead), {"title": f"edited-{row}"}, format="json")
    assert resp.status_code == (200 if visible else 404), resp.content
    lead.refresh_from_db()
    assert (lead.title == f"edited-{row}") is visible


@pytest.mark.req("BR-02", "FR-13")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize(
    "row,o,a,b,c,d,visible,delete,evaluated", V_ROWS, ids=[r[0] for r in V_ROWS]
)
def test_v_mcc_delete(row, o, a, b, c, d, visible, delete, evaluated, org, other_org,
                      make_profile, make_lead):
    actor, lead = _setup_v(org, other_org, make_profile, make_lead, o, a, b, c, d)
    resp = client_for(actor).delete(detail(lead))
    assert resp.status_code == delete, resp.content
    assert Lead.objects.filter(id=lead.id).exists() is (delete != 200)


# MC/DC pairs for V (unique-cause, taken from the MCC rows; only the named
# condition differs and the PATCH outcome flips).
V_PAIRS = [
    ("O", "V02", "V18"),  # O=F,...,D=T  vs  O=T,...,D=T
    ("A", "V17", "V25"),  # O=T, all F    vs  O=T, A=T
    ("B", "V17", "V21"),  # O=T, all F    vs  O=T, B=T
    ("C", "V17", "V19"),
    ("D", "V17", "V18"),
]


@pytest.mark.req("BR-02")
@pytest.mark.technique("MCDC")
@pytest.mark.parametrize("cond,r_false,r_true", V_PAIRS, ids=[p[0] for p in V_PAIRS])
def test_v_mcdc_pairs(cond, r_false, r_true, org, other_org, make_profile, make_lead):
    rows = {r[0]: r for r in V_ROWS}
    f, t = rows[r_false], rows[r_true]
    assert sum(x != y for x, y in zip(f[1:6], t[1:6])) == 1
    idx = "OABCD".index(cond) + 1
    assert f[idx] != t[idx]
    got = []
    for r in (f, t):
        actor, lead = _setup_v(org, other_org, make_profile, make_lead, *r[1:6])
        got.append(client_for(actor).patch(detail(lead), {"title": "p"}, format="json").status_code)
    assert got == [404, 200]


# Delete outcome 200 vs 403 inside V: pairs for A, B, C with D=T (visible)
DEL_PAIRS = [("A", "V18", "V26"), ("B", "V18", "V22"), ("C", "V18", "V20")]


@pytest.mark.req("FR-13")
@pytest.mark.technique("MCDC")
@pytest.mark.parametrize("cond,r_false,r_true", DEL_PAIRS, ids=[p[0] for p in DEL_PAIRS])
def test_delete_mcdc_pairs(cond, r_false, r_true, org, other_org, make_profile, make_lead):
    rows = {r[0]: r for r in V_ROWS}
    got = []
    for rid in (r_false, r_true):
        actor, lead = _setup_v(org, other_org, make_profile, make_lead, *rows[rid][1:6])
        got.append(client_for(actor).delete(detail(lead)).status_code)
    assert got == [403, 200]


# Short-circuit evidence for V: A/B are Python (is_org_admin); when either is
# True the query has no creator / assignee predicate at all.
@pytest.mark.req("BR-02")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize(
    "a,b,has_cd", [(1, 0, False), (0, 1, False), (0, 0, True)],
    ids=["A-true-no-C-D-in-SQL", "B-true-no-C-D-in-SQL", "A-B-false-C-D-in-SQL"],
)
def test_v_short_circuit_sql(a, b, has_cd, org, make_profile):
    from leads.access import visible_leads_qs

    actor = make_profile(org, role="ADMIN" if a else "USER", superuser=bool(b))
    where = str(visible_leads_qs(actor).query).split(" WHERE ", 1)[1]
    assert "org_id" in where  # O is always part of the lookup
    assert ("created_by_id" in where) is has_cd
    assert ("lead_assigned_to" in where) is has_cd


# ======================================================================
# Decision P: conversion precondition on PATCH
# ======================================================================
def _p_rows():
    rows = []
    n = 0
    for k in (0, 1):
        for e in (0, 1):
            for m in (0, 1):
                for x in (0, 1):
                    n += 1
                    if k:
                        outcome, evaluated = "already", "K"
                    elif not e:
                        outcome, evaluated = "email", "K,E"
                    elif not m:
                        outcome, evaluated = "converted", "K,E,M"
                    elif not x:
                        outcome, evaluated = "refused", "K,E,M,X"
                    else:
                        outcome, evaluated = "converted", "K,E,M,X"
                    rows.append((f"P{n:02d}", k, e, m, x, outcome, evaluated))
    return rows


P_ROWS = _p_rows()


def _setup_p(org, admin, make_profile, k, e, m, x, tag=""):
    """Caller = a USER who created the lead (so V holds). One account always
    exists, created by an admin; its name matches the lead's company name
    (in a different case) iff m; it is assigned to the caller iff x. With
    M=F, X describes an account the conversion never looks at, which is how
    the table shows X is irrelevant there."""
    actor = make_profile(org, role="USER")
    acc = Account.objects.create(
        org=org, created_by=admin.user,
        name=f"Target Corp{tag}" if m else f"Unrelated Corp{tag}",
    )
    if x:
        acc.assigned_to.set([actor])
    lead = Lead.objects.create(
        org=org, created_by=actor.user, first_name="P", last_name="Row",
        company_name=f"TARGET CORP{tag}".upper(), status="converted" if k else "in process",
        email=f"p.row{tag.strip()}@unit.example.com" if e else None,
    )
    return actor, lead, acc


class _Counter:
    def __init__(self, fn):
        self.fn, self.calls = fn, 0

    def __call__(self, *a, **kw):
        self.calls += 1
        return self.fn(*a, **kw)


@pytest.mark.req("BR-02", "BR-03", "FR-10", "FR-11")
@pytest.mark.technique("MCC")
@pytest.mark.parametrize("row,k,e,m,x,outcome,evaluated", P_ROWS, ids=[r[0] for r in P_ROWS])
def test_p_mcc_patch_conversion(row, k, e, m, x, outcome, evaluated, org, admin,
                                make_profile, monkeypatch):
    actor, lead, acc = _setup_p(org, admin, make_profile, k, e, m, x)
    refusal_spy = _Counter(lead_views.conversion_refusal)
    access_spy = _Counter(accounts.access.has_account_access)
    monkeypatch.setattr(lead_views, "conversion_refusal", refusal_spy)
    monkeypatch.setattr(services, "has_account_access", access_spy)
    accounts_before = Account.objects.count()

    resp = client_for(actor).patch(detail(lead), {"status": "converted"}, format="json")
    body = resp.json()
    lead.refresh_from_db()
    if outcome == "converted":
        assert resp.status_code == 200, body
        assert body["message"] == "Lead Converted Successfully"
        assert lead.status == "converted"
        assert Opportunity.objects.filter(org=org).count() == 1
        if m:  # joined the accessible same-named account
            assert body["account_id"] == str(acc.id)
            assert Account.objects.count() == accounts_before
        else:  # a new account
            assert Account.objects.count() == accounts_before + 1
    else:
        assert resp.status_code == 400, body
        key = "email" if outcome == "email" else "status"
        assert list(body["errors"]) == [key]
        if outcome == "already":
            assert body["errors"]["status"][0].startswith("This lead is already converted.")
        if outcome == "refused":
            assert "already exists and you don't have access" in body["errors"]["status"][0]
        assert lead.status == ("converted" if k else "in process")
        assert Opportunity.objects.filter(org=org).count() == 0
        assert Account.objects.count() == accounts_before
    # Which conditions were evaluated (short-circuit evidence): M is evaluated
    # iff conversion_refusal runs; X iff has_account_access runs.
    assert (refusal_spy.calls == 1) is ("M" in evaluated)
    assert (access_spy.calls >= 1) is ("X" in evaluated)


P_PAIRS = [
    ("K", "P05", "P13"),  # K=F,E=T,M=F,X=F accept  vs  K=T refused
    ("E", "P05", "P01"),  # E=T accept vs E=F refused
    ("M", "P05", "P07"),  # M=F accept vs M=T (X=F) refused
    ("X", "P08", "P07"),  # X=T accept vs X=F refused (M=T)
]


@pytest.mark.req("BR-02", "BR-03", "FR-11")
@pytest.mark.technique("MCDC")
@pytest.mark.parametrize("cond,r_accept,r_refuse", P_PAIRS, ids=[p[0] for p in P_PAIRS])
def test_p_mcdc_pairs(cond, r_accept, r_refuse, org, admin, make_profile):
    rows = {r[0]: r for r in P_ROWS}
    a, r = rows[r_accept], rows[r_refuse]
    assert sum(p != q for p, q in zip(a[1:5], r[1:5])) == 1
    assert a[5] == "converted" and r[5] != "converted"
    got = []
    for row in (a, r):
        actor, lead, _ = _setup_p(org, admin, make_profile, *row[1:5], tag=f" {row[0]}")
        got.append(client_for(actor).patch(detail(lead), {"status": "converted"},
                                           format="json").status_code)
    assert got == [200, 400]


# The same precondition through PUT (status in the body; K via validate_status,
# E via the serializer's required e-mail). Asked with the e-mail blank.
@pytest.mark.req("FR-11")
@pytest.mark.technique("EP")
@pytest.mark.xfail(
    strict=True,
    reason="DEF-A1-004: PUT {status: converted, email: ''} converts the lead without an "
    "e-mail (no contact created); PATCH refuses the same request",
)
def test_put_conversion_with_blank_email_is_refused(org, admin, make_profile):
    actor = make_profile(org, role="USER")
    lead = Lead.objects.create(org=org, created_by=actor.user, first_name="Put",
                               status="in process", email="before@unit.example.com")
    resp = client_for(actor).put(
        detail(lead), {"first_name": "Put", "status": "converted", "email": ""}, format="json"
    )
    lead.refresh_from_db()
    assert resp.status_code == 400, resp.content
    assert lead.status == "in process"
