"""Deterministic synthetic test data for the SQE team test suites.

Run INSIDE the backend container through Django's shell (the wrapper
`scripts/team/seed_team_data.sh` does this):

    docker compose exec -T backend python manage.py shell < scripts/team/seed_team_data.py

What it does (idempotent; running it twice gives the same state):
  1. Deletes the team org "SQE Team Org" (cascade: every lead, account,
     contact, opportunity, comment, ... created in it) and the team users.
  2. Creates the org, three users and their memberships:
       sqe.admin@example.com   role ADMIN
       sqe.user@example.com    role USER
       sqe.user2@example.com   role USER  (a second member, for "not mine" checks)
  3. Creates the org's default lead sources and three baseline leads with
     fixed e-mails (see SEED_LEADS below).
  4. Prints a JSON document between the markers TEAM_SEED_JSON_BEGIN / END
     with the org id, user ids, lead ids and freshly minted JWT access /
     refresh tokens (access lifetime: 1 hour, crm/settings.py SIMPLE_JWT).

All values are synthetic and use the reserved example.com domain.
"""

import json

from django.db import connection, transaction

from common.models import Org, Profile, User
from common.serializer import OrgAwareRefreshToken
from leads.models import Lead
from leads.sources import org_sources

ORG_NAME = "SQE Team Org"
PASSWORD = "SqeTeam#2026"  # Not used by the API (no password login); kept for /admin.
USERS = [
    ("admin", "sqe.admin@example.com", "ADMIN"),
    ("user", "sqe.user@example.com", "USER"),
    ("user2", "sqe.user2@example.com", "USER"),
]
# (key, owner key, fields)
SEED_LEADS = [
    (
        "lead_admin",
        "admin",
        {
            "first_name": "Ada",
            "last_name": "Admin-Owned",
            "email": "seed.admin.lead@example.com",
            "company_name": "Seed Admin Co",
            "status": "assigned",
            "probability": 10,
        },
    ),
    (
        "lead_user",
        "user",
        {
            "first_name": "Uma",
            "last_name": "User-Owned",
            "email": "seed.user.lead@example.com",
            "company_name": "Seed User Co",
            "status": "in process",
            "probability": 50,
        },
    ),
    (
        "lead_user_noemail",
        "user",
        {
            "first_name": "Nora",
            "last_name": "No-Email",
            "email": None,
            "company_name": "Seed NoEmail Co",
            "status": "assigned",
            "probability": 0,
        },
    ),
]


def _set_rls(org_id):
    if connection.vendor == "postgresql":
        with connection.cursor() as cur:
            cur.execute("SELECT set_config('app.current_org', %s, false)", [str(org_id)])


def _clear_rls():
    if connection.vendor == "postgresql":
        with connection.cursor() as cur:
            cur.execute("SELECT set_config('app.current_org', '', false)")


def reset():
    for org in Org.objects.filter(name=ORG_NAME):
        _set_rls(org.id)
        with transaction.atomic():
            org.delete()
    _clear_rls()
    User.objects.filter(email__in=[email for _, email, _ in USERS]).delete()


def seed():
    org = Org.objects.create(name=ORG_NAME, company_name=ORG_NAME, default_currency="USD")
    _set_rls(org.id)
    users, profiles = {}, {}
    for key, email, role in USERS:
        user = User.objects.create_user(email=email, password=PASSWORD)
        users[key] = user
        profiles[key] = Profile.objects.create(user=user, org=org, role=role, is_active=True)
    org_sources(org)  # the default lead sources every org starts with
    leads = {}
    for key, owner, fields in SEED_LEADS:
        lead = Lead.objects.create(org=org, created_by=users[owner], **fields)
        leads[key] = str(lead.id)
    return org, users, profiles, leads


def tokens(org, users, profiles):
    out = {}
    for key, user in users.items():
        refresh = OrgAwareRefreshToken.for_user_and_org(user, org, profiles[key])
        out[key] = {
            "email": user.email,
            "role": profiles[key].role,
            "user_id": str(user.id),
            "profile_id": str(profiles[key].id),
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
    return out


reset()
_org, _users, _profiles, _leads = seed()
_doc = {
    "org": {"id": str(_org.id), "name": _org.name},
    "users": tokens(_org, _users, _profiles),
    "leads": _leads,
}
_clear_rls()
print("TEAM_SEED_JSON_BEGIN")
print(json.dumps(_doc, indent=2))
print("TEAM_SEED_JSON_END")
