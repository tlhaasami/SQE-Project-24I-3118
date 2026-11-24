"""Mint fresh JWTs for the seeded team users without touching any data.

    docker compose exec -T backend python manage.py shell < scripts/team/mint_tokens.py

Same token helper the real sign-in paths use
(`common.serializer.OrgAwareRefreshToken.for_user_and_org`, also used by the
upstream `devlogin` command). Prints the same JSON shape as
seed_team_data.py, between TEAM_SEED_JSON_BEGIN / END, minus "leads".
"""

import json

from common.models import Org, Profile
from common.serializer import OrgAwareRefreshToken

ORG_NAME = "SQE Team Org"
KEYS = {
    "sqe.admin@example.com": "admin",
    "sqe.user@example.com": "user",
    "sqe.user2@example.com": "user2",
}

_org = Org.objects.get(name=ORG_NAME)
_users = {}
for _p in Profile.objects.filter(org=_org, user__email__in=KEYS).select_related("user"):
    _refresh = OrgAwareRefreshToken.for_user_and_org(_p.user, _org, _p)
    _users[KEYS[_p.user.email]] = {
        "email": _p.user.email,
        "role": _p.role,
        "user_id": str(_p.user.id),
        "profile_id": str(_p.id),
        "access": str(_refresh.access_token),
        "refresh": str(_refresh),
    }
print("TEAM_SEED_JSON_BEGIN")
print(json.dumps({"org": {"id": str(_org.id), "name": _org.name}, "users": _users}, indent=2))
print("TEAM_SEED_JSON_END")
