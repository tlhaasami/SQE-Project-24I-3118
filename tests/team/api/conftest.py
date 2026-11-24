"""Fixtures for the area-2 API tests (black box, running stack)."""

import json
import uuid

import pytest
import requests

import a2lib
from a2lib import API, Client


@pytest.fixture(scope="session")
def seed():
    try:
        requests.get(f"{API}/healthz/", timeout=10)
    except requests.RequestException:
        pytest.exit(f"API not reachable at {API}", returncode=3)
    return a2lib.fresh_seed()


@pytest.fixture(scope="session")
def users(seed):
    return {k: Client(k, v["access"]) for k, v in seed["users"].items()}


@pytest.fixture(scope="session")
def admin(users):
    return users["admin"]


@pytest.fixture(scope="session")
def user(users):
    return users["user"]


@pytest.fixture(scope="session")
def user2(users):
    return users["user2"]


@pytest.fixture(scope="session")
def anon():
    return Client("anonymous")


class Tracker:
    """Records what a test created and deletes exactly that afterwards."""

    def __init__(self, admin):
        self.admin = admin
        self.leads, self.accounts, self.contacts, self.opps = [], [], [], []
        self.mark = len(a2lib.CREATED)

    def lead(self, lead_id):
        if lead_id:
            self.leads.append(lead_id)
        return lead_id

    def conversion(self, body):
        if isinstance(body, dict):
            for key, bucket in (("account_id", self.accounts), ("contact_id", self.contacts),
                                ("opportunity_id", self.opps)):
                if body.get(key):
                    bucket.append(body[key])

    def cleanup(self):
        buckets = {"lead": self.leads, "opportunity_id": self.opps, "contact_id": self.contacts,
                   "account_id": self.accounts}
        for kind, rid in a2lib.CREATED[self.mark:]:
            if rid not in buckets[kind]:
                buckets[kind].append(rid)
        for lid in self.leads:
            r = self.admin.call("DELETE", f"/api/leads/{lid}/")
            if r.status == 500:
                # DEF-A2-001: a lead whose "first last" name exceeds 255 chars
                # cannot be deleted (activity log DataError). Shorten, retry.
                self.admin.call("PATCH", f"/api/leads/{lid}/",
                                {"first_name": "a2-cleanup", "last_name": "a2-cleanup", "title": ""})
                self.admin.call("DELETE", f"/api/leads/{lid}/")
        for oid in self.opps:
            self.admin.call("DELETE", f"/api/opportunities/{oid}/")
        for cid in self.contacts:
            self.admin.call("DELETE", f"/api/contacts/{cid}/")
        for aid in dict.fromkeys(self.accounts):
            self.admin.call("DELETE", f"/api/accounts/{aid}/")


@pytest.fixture
def tracker(admin):
    t = Tracker(admin)
    yield t
    t.cleanup()


@pytest.fixture
def make_lead(tracker):
    """Create a lead through W1 (as `client`) and track it. Returns (id, body)."""

    def _make(client, tok=None, tag="fx", **over):
        tok = tok or a2lib.new_token()
        body = a2lib.base_body(tok, tag, **over)
        r = client.post("/api/leads/", body)
        assert r.status == 200, r
        tracker.lead(r.json["id"])
        tracker.conversion(r.json)
        return r.json["id"], body, r

    return _make


@pytest.fixture
def resolve(seed, make_lead, user):
    """Resolve the generator's runtime placeholders ($profile.x, $random_uuid, $dup_upper)."""

    def _resolve(value, tok8, actor=None):
        value = a2lib.sub_uid(value, tok8)
        if isinstance(value, list):
            return [_resolve(v, tok8, actor) for v in value]
        if not isinstance(value, str) or not value.startswith("$"):
            return value
        if value.startswith("$profile."):
            return seed["users"][value.split(".", 1)[1]]["profile_id"]
        if value == "$random_uuid":
            return str(uuid.uuid4())
        if value in ("$dup", "$dup_upper"):
            _, body, _ = make_lead(actor or user, tag="dup")
            return body["email"].upper() if value == "$dup_upper" else body["email"]
        raise ValueError(f"unknown placeholder {value}")

    return _resolve


def pytest_sessionfinish(session, exitstatus):
    # Only the full run (run_api_tests.sh sets A2_FULL_RUN=1) writes the
    # status-code evidence; a partial run (e.g. the regeneration demo) must not
    # overwrite it with a subset.
    import os
    if os.environ.get("A2_FULL_RUN") != "1":
        return
    out = a2lib.REPO / "docs" / "team" / "results" / "area2_observed_status_codes.json"
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        data = sorted([list(x) for x in a2lib.OBSERVED])
        if data:
            out.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    except OSError:
        pass
