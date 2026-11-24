"""Area 3b - failure-and-recovery tests against the ISOLATED real stack
(compose project ``area3b``: real Django + real Postgres + real Redis, API on
http://localhost:18000). The dependency is made unavailable for real
(``docker compose -p area3b stop <service>``) before the write is attempted,
then restored (``start``), and the persisted state is read straight from the
isolated Postgres (as the superuser, so RLS cannot hide rows).

The shared team stack (project ``repo``) is never touched.

Run (host Python, pytest + requests), via scripts/team/run_recovery.sh or:
    python -m pytest -c tests/team/perf/isolated/pytest.ini tests/team/perf/isolated -v -s
"""

import json
import re
import subprocess
import time
import uuid
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[4]
COMPOSE = ["docker", "compose", "-p", "area3b", "-f", str(ROOT / "tests/team/perf/docker-compose.area3b.yml")]
API = "http://localhost:18000"
LOG = []


def sh(args, **kw):
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", **kw)
    return r


def compose(*args, **kw):
    return sh(COMPOSE + list(args), **kw)


def log(step, **data):
    LOG.append({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": step, **data})
    print(f"[recovery] {step} {json.dumps(data, default=str)}", flush=True)


def psql(sql):
    r = compose("exec", "-T", "db", "psql", "-U", "postgres", "-d", "crm_db", "-At", "-c", sql)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def lead_rows(email):
    """(lead id, status, number of assignees) for this e-mail, read from Postgres."""
    out = psql(
        "SELECT l.id, l.status, (SELECT count(*) FROM lead_assigned_to a WHERE a.lead_id = l.id) "
        f"FROM lead l WHERE lower(l.email) = lower('{email}') ORDER BY l.created_at;"
    )
    return [tuple(line.split("|")) for line in out.splitlines() if line]


def wait_api(timeout=180):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if requests.get(f"{API}/healthz/", timeout=5).status_code == 200:
                return round(time.time() - t0, 1)
        except requests.RequestException:
            pass
        time.sleep(1)
    raise AssertionError("isolated API did not come back")


def wait_db(timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if compose("exec", "-T", "db", "pg_isready", "-U", "postgres").returncode == 0:
            return round(time.time() - t0, 1)
        time.sleep(1)
    raise AssertionError("isolated Postgres did not come back")


@pytest.fixture(scope="session")
def tok():
    script = (ROOT / "scripts/team/mint_tokens.py").read_text(encoding="utf-8")
    r = compose("exec", "-T", "backend", "python", "manage.py", "shell", input=script)
    m = re.search(r"TEAM_SEED_JSON_BEGIN\s*(.*?)\s*TEAM_SEED_JSON_END", r.stdout, re.S)
    assert m, f"mint failed: {r.stdout}\n{r.stderr}"
    return json.loads(m.group(1))


@pytest.fixture(scope="session", autouse=True)
def write_log():
    yield
    out = ROOT / "docs/team/results/area3b_raw/recovery"
    out.mkdir(parents=True, exist_ok=True)
    (out / "isolated_stack_recovery_log.json").write_text(json.dumps(LOG, indent=2, default=str), encoding="utf-8")


def post_lead(tok, role, payload, timeout=90):
    h = {"Authorization": f"Bearer {tok['users'][role]['access']}", "Content-Type": "application/json"}
    t0 = time.time()
    try:
        r = requests.post(f"{API}/api/leads/", json=payload, headers=h, timeout=timeout)
        return r.status_code, r.text[:300], round(time.time() - t0, 2)
    except requests.RequestException as e:
        return None, f"{type(e).__name__}: {e}"[:300], round(time.time() - t0, 2)


def test_create_lead_postgres_unavailable_then_retry(tok):
    """W1 POST /api/leads/ while Postgres is DOWN: nothing may be stored; after
    the DB is restored the retry stores exactly one lead; a further retry is
    refused (BR-04) and stores nothing."""
    email = f"recov.db.{uuid.uuid4()}@example.com"
    payload = {"first_name": "Recov", "last_name": "DbDown", "email": email, "company_name": "Recov DB Co",
               "status": "assigned", "assigned_to": [tok["users"]["user"]["profile_id"]]}
    assert lead_rows(email) == []
    r = compose("stop", "db")
    log("dependency stopped", service="db", rc=r.returncode)
    try:
        status, body, secs = post_lead(tok, "admin", payload)
        log("request during outage", status=status, seconds=secs, body=body)
    finally:
        compose("start", "db")
        log("dependency restored", service="db", db_ready_after_s=wait_db(), api_ready_after_s=wait_api())
    # The write must be refused (any non-200). The exact code is recorded:
    # a 5xx/503 is the correct signal; a 401/403 masks the outage (DEF-A3B-005).
    assert status != 200, "a write was accepted while the DB was down"
    after_failure = lead_rows(email)
    log("persisted after failure", rows=after_failure)
    assert after_failure == [], "partial record persisted"
    status2, body2, secs2 = post_lead(tok, "admin", payload)
    log("retry", status=status2, seconds=secs2, body=body2)
    assert status2 == 200
    final = lead_rows(email)
    log("final state", rows=final)
    assert len(final) == 1 and final[0][1] == "assigned" and final[0][2] == "1"
    status3, body3, _ = post_lead(tok, "admin", payload)
    log("second retry (same payload)", status=status3, body=body3)
    assert status3 == 400 and "email" in body3
    assert lead_rows(email) == final


def test_create_lead_broker_unavailable_then_retry(tok):
    """W1 POST /api/leads/ with an assignee while Redis (the Celery broker used
    for the assignment e-mail) is DOWN. Invariants asserted: after the failure
    either nothing or exactly one COMPLETE lead is stored; after restoring
    Redis and retrying, exactly one complete lead exists (no duplicate).
    The response/persisted-state consistency is recorded (see DEF-A3B-006)."""
    email = f"recov.redis.{uuid.uuid4()}@example.com"
    payload = {"first_name": "Recov", "last_name": "BrokerDown", "email": email, "company_name": "Recov Broker Co",
               "status": "assigned", "assigned_to": [tok["users"]["user"]["profile_id"]]}
    assert wait_db() is not None and wait_api() is not None
    r = compose("stop", "redis")
    log("dependency stopped", service="redis", rc=r.returncode)
    try:
        status, body, secs = post_lead(tok, "admin", payload)
        log("request during outage", status=status, seconds=secs, body=body)
    finally:
        compose("start", "redis")
        log("dependency restored", service="redis", api_ready_after_s=wait_api())
    after_failure = lead_rows(email)
    log("persisted after failure", rows=after_failure,
        consistent_with_response=(status == 200) == (len(after_failure) == 1))
    assert len(after_failure) <= 1
    assert all(row[2] == "1" for row in after_failure), "lead stored without its assignee"
    status2, body2, secs2 = post_lead(tok, "admin", payload)
    log("retry", status=status2, seconds=secs2, body=body2)
    final = lead_rows(email)
    log("final state", rows=final)
    assert len(final) == 1 and final[0][2] == "1", "expected exactly one complete lead"
    if after_failure:
        # The write had in fact happened: the retry must not create a second one.
        assert status2 == 400 and "email" in body2
    else:
        assert status2 == 200
