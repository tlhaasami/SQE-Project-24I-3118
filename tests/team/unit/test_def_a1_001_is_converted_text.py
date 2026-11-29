"""DEF-A1-001 reproduction at the request level (in-process Django test client,
SQLite test DB; no running stack involved).

A multipart/form PATCH can only carry text, so a client that sends the
checkbox value ``is_converted=false`` sends the string "false".
``leads.updates.converts`` evaluates ``bool("false")`` -> True, the view takes
the conversion branch and the lead is irreversibly converted (Account +
Contact + Opportunity created) although the client said *not* converted.

Expected (FR-08 / BR-03): the edit is applied and the status is unchanged.
Regression test for the fix (docs/team/ci_scenarios/fix_pr/).
"""

import pytest

from leads.models import Lead
from opportunity.models import Opportunity

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


@pytest.mark.req("FR-08", "BR-03")
@pytest.mark.technique("EP")
def test_multipart_patch_with_is_converted_false_does_not_convert(admin_client, org_a, admin_user):
    lead = Lead.objects.create(
        org=org_a, created_by=admin_user, first_name="Keep", status="in process",
        email="keep-open@x.example.com", company_name="Keep Open Ltd",
    )
    resp = admin_client.patch(
        f"/api/leads/{lead.id}/",
        {"title": "edited", "is_converted": "false"},
        format="multipart",
    )
    lead.refresh_from_db()
    assert resp.status_code == 200, resp.content
    assert resp.json()["message"] == "Lead updated Successfully"
    assert lead.status == "in process"
    assert Opportunity.objects.filter(org=org_a).count() == 0


@pytest.mark.req("FR-08", "BR-03")
@pytest.mark.technique("EP")
@pytest.mark.parametrize("value", ["abc", [1], -1, 2], ids=["word", "array", "minus-1", "two"])
def test_json_patch_with_invalid_is_converted_is_refused(admin_client, org_a, admin_user, value):
    lead = Lead.objects.create(
        org=org_a, created_by=admin_user, first_name="Keep", status="in process",
        email="keep-open@x.example.com", company_name="Keep Open Ltd",
    )
    resp = admin_client.patch(
        f"/api/leads/{lead.id}/", {"title": "edited", "is_converted": value}, format="json",
    )
    lead.refresh_from_db()
    assert resp.status_code == 400, resp.content
    assert resp.json() == {"is_converted": ["Must be a valid boolean."]}
    assert lead.status == "in process" and lead.title != "edited"
    assert Opportunity.objects.filter(org=org_a).count() == 0
