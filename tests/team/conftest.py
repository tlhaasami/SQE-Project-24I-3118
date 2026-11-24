"""Root conftest for the team's own tests (tests/team/).

Upstream tests live in backend/*/tests and earn no marks; nothing here imports
them. This file only makes the real application code importable and re-uses
upstream's *fixture helpers* (common.testing) so that unit / integration tests
run against the real Django models, serializers and views.

Where the backend code is found:
  * $TEAM_BACKEND_DIR if set,
  * else <repo>/backend (local run from a checkout),
  * else /app (inside the backend Docker container).
"""

import os
import sys
from pathlib import Path

_here = Path(__file__).resolve()
_candidates = [
    os.environ.get("TEAM_BACKEND_DIR"),
    str(_here.parents[2] / "backend"),
    "/app",
]
for _c in _candidates:
    if _c and (Path(_c) / "manage.py").exists():
        if _c not in sys.path:
            sys.path.insert(0, _c)
        break

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "crm.test_settings")

import pytest  # noqa: E402

# Fixtures that need the Django DB. They are only imported when a test module
# asks for them (django_db is not autoused here), so the API / E2E suites that
# talk to the running stack over HTTP don't need a test database.
from common.testing import (  # noqa: E402,F401
    _make_authenticated_client,
    admin_client,
    admin_profile,
    admin_user,
    org_a,
    org_b,
    org_b_client,
    profile_b,
    regular_user,
    set_rls_context,
    unauthenticated_client,
    user_b,
    user_client,
    user_profile,
)


@pytest.fixture
def team_seed():
    """The JSON written by scripts/team/seed_team_data.sh (tokens, ids)."""
    import json

    path = _here.parent / ".auth" / "team_seed.json"
    if not path.exists():
        pytest.skip("run `bash scripts/team/seed_team_data.sh` first")
    return json.loads(path.read_text(encoding="utf-8"))
