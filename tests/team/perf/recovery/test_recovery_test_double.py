"""Area 3b - controlled failure-and-recovery tests with a TEST DOUBLE.

A dependency (the database) "becomes unavailable before the write completes":
a test double replaces one step of the real write path with a function that
raises ``django.db.OperationalError`` (what psycopg / Django raise when the
server connection drops). The rest of the request runs for real (DRF view,
serializer, services, ORM) on a real database that COMMITS (``transaction=True``:
no test-wrapping transaction, so what we read back is what was persisted).

For each case:
  1. persisted state BEFORE the failure is snapshotted,
  2. the request is sent with the dependency "down" at a chosen point,
  3. the persisted state AFTER the failure is asserted (no partial record,
     no half-converted lead),
  4. the dependency is restored (double removed) and the SAME request retried,
  5. the final state is asserted: exactly one lead / exactly one Account +
     Contact + Opportunity, lead status converted, no duplicates; a further
     retry is refused and changes nothing.

Run (inside the shared backend container; SQLite in-memory test DB, so the
shared Postgres data is never touched):
    docker compose exec -T backend bash -c "cd /tests/team && pytest perf/recovery -v"
"""

from unittest import mock

import pytest
from django.db import OperationalError

from accounts.models import Account
from contacts.models import Contact
from leads.models import Lead
from opportunity.models import Opportunity

pytestmark = [pytest.mark.django_db(transaction=True)]

DB_DOWN = OperationalError("server closed the connection unexpectedly (simulated by test double)")


def _state(org, email):
    """What is persisted for this lead e-mail / org (fresh queries)."""
    leads = list(Lead.objects.filter(org=org, email__iexact=email).values("id", "status"))
    return {
        "leads": leads,
        "accounts": Account.objects.filter(org=org).count(),
        "contacts": Contact.objects.filter(org=org, email__iexact=email).count(),
        "opportunities": Opportunity.objects.filter(org=org).count(),
    }


def _no_raise(client):
    # Behave like a real HTTP client: an unhandled server error is a 500 response.
    client.raise_request_exception = False
    return client


# Failure points inside `leads.services.convert_lead_to_account`, in write order.
CONVERT_FAILURE_POINTS = {
    # Account already created/joined in the transaction, contact not yet written.
    "before_contact_write": "leads.services.Contact.objects.get_or_create",
    # Account + Contact written, the deal (Opportunity) INSERT fails.
    "before_opportunity_write": "leads.services.Opportunity.objects.create",
    # Account + Contact + Opportunity written, the last steps (re-homing
    # interactions, then the lead status UPDATE) fail.
    "before_lead_status_write": "leads.services._move_interactions",
}


@pytest.mark.parametrize("point", list(CONVERT_FAILURE_POINTS))
def test_convert_lead_db_failure_then_retry(admin_client, org_a, point, capsys):
    client = _no_raise(admin_client)
    email = f"recov.convert.{point}@example.com"
    r = client.post(
        "/api/leads/",
        {"first_name": "Rita", "last_name": "Recovery", "email": email,
         "company_name": f"Recovery Co {point}", "status": "in process",
         "opportunity_amount": "1500.00", "probability": 40},
        format="json",
    )
    assert r.status_code == 200, r.content
    lead_id = r.json()["id"]
    before = _state(org_a, email)
    assert before["leads"] == [{"id": before["leads"][0]["id"], "status": "in process"}]

    # 1) Dependency fails part-way through the conversion write.
    with mock.patch(CONVERT_FAILURE_POINTS[point], side_effect=DB_DOWN) as double:
        failed = client.patch(f"/api/leads/{lead_id}/", {"status": "converted"}, format="json")
    assert double.called, "the failure point was not reached"
    assert failed.status_code == 500

    # 2) Persisted state after the failure: nothing half-done.
    after_failure = _state(org_a, email)
    assert after_failure == before, f"partial write persisted: {after_failure} vs {before}"
    assert Lead.objects.get(id=lead_id).status == "in process"

    # 3) Dependency restored; the same request is retried.
    retried = client.patch(f"/api/leads/{lead_id}/", {"status": "converted"}, format="json")
    assert retried.status_code == 200, retried.content
    body = retried.json()
    assert body["message"] == "Lead Converted Successfully"

    # 4) Final state: exactly one of each, lead converted, ids match the response.
    final = _state(org_a, email)
    assert Lead.objects.get(id=lead_id).status == "converted"
    assert len(final["leads"]) == 1
    assert final["accounts"] == before["accounts"] + 1
    assert final["contacts"] == 1
    assert final["opportunities"] == before["opportunities"] + 1
    assert Account.objects.filter(org=org_a, name__iexact=f"Recovery Co {point}").count() == 1
    assert str(Account.objects.get(org=org_a, name__iexact=f"Recovery Co {point}").id) == body["account_id"]
    assert str(Contact.objects.get(org=org_a, email__iexact=email).id) == body["contact_id"]
    assert Opportunity.objects.filter(org=org_a, account_id=body["account_id"]).count() == 1

    # 5) A second retry (e.g. the user presses Convert again) changes nothing.
    again = client.patch(f"/api/leads/{lead_id}/", {"status": "converted"}, format="json")
    assert again.status_code == 400
    assert _state(org_a, email) == final
    print(f"RECOVERY convert[{point}]: before={before} after_failure={after_failure} "
          f"final={final} retry2={again.status_code}")


def test_create_lead_db_down_before_insert_then_retry(admin_client, org_a):
    """W1: the DB fails on the INSERT itself (serializer.save); nothing may be
    stored; the retry stores exactly one lead."""
    client = _no_raise(admin_client)
    email = "recov.create.insert@example.com"
    payload = {"first_name": "Cora", "last_name": "Create", "email": email, "status": "assigned"}
    with mock.patch("leads.serializer.LeadCreateSerializer.create", side_effect=DB_DOWN) as double:
        failed = client.post("/api/leads/", payload, format="json")
    assert double.called
    assert failed.status_code == 500
    assert _state(org_a, email)["leads"] == []
    retried = client.post("/api/leads/", payload, format="json")
    assert retried.status_code == 200, retried.content
    assert len(_state(org_a, email)["leads"]) == 1
    dup = client.post("/api/leads/", payload, format="json")
    assert dup.status_code == 400 and "email" in dup.json()["errors"]
    assert len(_state(org_a, email)["leads"]) == 1
    print(f"RECOVERY create[insert]: failed={failed.status_code} retry={retried.status_code} dup={dup.status_code} final_leads=1")


@pytest.mark.xfail(strict=True, reason="DEF-A3B-004: lead create is not atomic; a failure after the "
                   "INSERT leaves a committed lead without its assignees and the retry is refused as a duplicate")
def test_create_lead_db_down_after_insert_leaves_no_partial_record(admin_client, admin_profile, org_a):
    """W1 with an assignee: the DB fails AFTER the lead INSERT but before the
    related rows (contacts/teams/assignees) are written. Expected (FR-01 +
    recovery requirement): no partial lead; retry creates exactly one complete
    lead. Observed: see DEF-A3B-004 (strict xfail documents the defect)."""
    client = _no_raise(admin_client)
    email = "recov.create.after_insert@example.com"
    payload = {"first_name": "Pia", "last_name": "Partial", "email": email, "status": "assigned",
               "assigned_to": [str(admin_profile.id)]}
    with mock.patch("leads.views.lead_views.replace_visible_contacts", side_effect=DB_DOWN) as double:
        failed = client.post("/api/leads/", payload, format="json")
    assert double.called
    assert failed.status_code == 500
    persisted = _state(org_a, email)["leads"]
    print(f"RECOVERY create[after_insert]: failed={failed.status_code} persisted_after_failure={persisted}")
    retried = client.post("/api/leads/", payload, format="json")
    print(f"RECOVERY create[after_insert]: retry={retried.status_code} {retried.content[:160]!r}")
    leads = Lead.objects.filter(org=org_a, email__iexact=email)
    print(f"RECOVERY create[after_insert]: final leads={leads.count()} "
          f"assignees={[list(l.assigned_to.values_list('id', flat=True)) for l in leads]}")
    # Expected behaviour (fails today):
    assert persisted == [], "a lead was committed although the request failed"
    assert retried.status_code == 200
    assert leads.count() == 1 and leads.get().assigned_to.filter(id=admin_profile.id).exists()
