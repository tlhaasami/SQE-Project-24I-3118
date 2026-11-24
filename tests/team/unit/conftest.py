"""Fixtures and factories for the Area-1 white-box unit suite.

Everything here builds *real* Django model rows in the SQLite in-memory test
database (crm.test_settings) so the code under test runs unmodified. The only
test doubles are the request object (a SimpleNamespace carrying ``profile`` and
``META``, which is all the code under test reads from a request) and, in a few
named tests, the Celery task / Interaction manager spies.

Requirement tagging: every test carries ``@pytest.mark.req("FR-xx"|"BR-xx")``.
With ``AREA1_REQ_CSV=<path>`` set, the run writes test-id, requirement ids and
outcome to that CSV (used for the traceability matrix).
"""

import csv
import os
from types import SimpleNamespace

import pytest

from accounts.models import Account
from common.models import Org, Profile, Tags, Teams, User
from contacts.models import Contact
from leads.models import Lead


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "req(*ids): functional requirement / business rule ids a test verifies"
    )
    config.addinivalue_line(
        "markers", "technique(name): black/white-box technique (EP, BVA, DT, ST, MCC, BC)"
    )


_REQ_ROWS = []


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        reqs = []
        for m in item.iter_markers("req"):
            reqs.extend(m.args)
        techs = [a for m in item.iter_markers("technique") for a in m.args]
        _REQ_ROWS.append(
            (item.nodeid, ";".join(sorted(set(reqs))), ";".join(sorted(set(techs))), rep.outcome)
        )


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get("AREA1_REQ_CSV")
    if not path or not _REQ_ROWS:
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["test_id", "requirements", "techniques", "outcome"])
        w.writerows(_REQ_ROWS)


# --------------------------------------------------------------------------
# Factories
# --------------------------------------------------------------------------

_counter = {"n": 0}


def _next():
    _counter["n"] += 1
    return _counter["n"]


@pytest.fixture
def org(db):
    return Org.objects.create(name=f"Unit Org {_next()}")


@pytest.fixture
def other_org(db):
    return Org.objects.create(name=f"Other Org {_next()}")


@pytest.fixture
def make_profile(db):
    def _make(org, role="USER", superuser=False, email=None):
        user = User.objects.create_user(
            email=email or f"u{_next()}@unit.example.com", password="x"
        )
        if superuser:
            user.is_superuser = True
            user.save(update_fields=["is_superuser"])
        profile = Profile.objects.create(user=user, org=org, role=role, is_active=True)
        return profile

    return _make


@pytest.fixture
def admin(org, make_profile):
    return make_profile(org, role="ADMIN")


@pytest.fixture
def member(org, make_profile):
    return make_profile(org, role="USER")


@pytest.fixture
def member2(org, make_profile):
    return make_profile(org, role="USER")


@pytest.fixture
def make_lead(db):
    def _make(org, creator_profile, assignees=(), **fields):
        fields.setdefault("first_name", "Lead")
        fields.setdefault("last_name", f"N{_next()}")
        fields.setdefault("status", "assigned")
        lead = Lead.objects.create(org=org, created_by=creator_profile.user, **fields)
        if assignees:
            lead.assigned_to.set(assignees)
        return lead

    return _make


def fake_request(profile, user_agent=None, app_header=None):
    """The parts of an HTTP request the code under test reads."""
    meta = {}
    if user_agent is not None:
        meta["HTTP_USER_AGENT"] = user_agent
    if app_header is not None:
        meta["HTTP_X_BOTTLECRM_APP"] = app_header
    return SimpleNamespace(profile=profile, user=profile.user, META=meta)


@pytest.fixture
def req_for():
    return fake_request


@pytest.fixture
def make_account(db):
    def _make(org, creator_profile, name, assignees=()):
        acc = Account.objects.create(org=org, name=name, created_by=creator_profile.user)
        if assignees:
            acc.assigned_to.set(assignees)
        return acc

    return _make


@pytest.fixture
def make_contact(db):
    def _make(org, creator_profile, email=None, account=None, assignees=()):
        c = Contact.objects.create(
            org=org,
            first_name="Con",
            last_name=f"T{_next()}",
            email=email,
            account=account,
            created_by=creator_profile.user,
        )
        if assignees:
            c.assigned_to.set(assignees)
        return c

    return _make


@pytest.fixture
def make_tag(db):
    def _make(org, name=None):
        return Tags.objects.create(org=org, name=name or f"tag{_next()}")

    return _make


@pytest.fixture
def make_team(db):
    def _make(org, name=None):
        return Teams.objects.create(org=org, name=name or f"team{_next()}", description="d")

    return _make
