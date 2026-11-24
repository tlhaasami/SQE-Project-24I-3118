"""Environment smoke test: proves the team suite runs against the real
backend code with a real (SQLite in-memory) Django test database. Not a
business-rule test; the white-box suite replaces/extends this."""

import pytest

from leads.models import Lead
from leads.workflow import EMAIL_REQUIRED_STATUSES, IRREVERSIBLE_STATUSES

pytestmark = [pytest.mark.smoke, pytest.mark.django_db]


def test_workflow_constants_are_the_real_ones():
    assert IRREVERSIBLE_STATUSES == {"converted"}
    assert EMAIL_REQUIRED_STATUSES == {"converted"}


def test_admin_can_create_lead_in_process(admin_client):
    resp = admin_client.post(
        "/api/leads/",
        {"first_name": "Smoke", "email": "smoke@example.com", "status": "assigned"},
        format="json",
    )
    assert resp.status_code == 200, resp.content
    assert Lead.objects.filter(email="smoke@example.com").count() == 1
