"""Shared helpers for the area-2 API tests (pytest + requests).

Everything talks to the RUNNING stack (default http://localhost:8000, override
with A2_API). Test data is synthetic and unique per test: every lead carries a
random token in first/last/company name and an e-mail
``a2.<tag>.<token>@example.com``; the tests delete exactly the records they
created (tracked by id), never anything else.
"""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests
import yaml

REPO = Path(__file__).resolve().parents[3]
API = os.environ.get("A2_API", "http://localhost:8000").rstrip("/")
SEED_FILE = REPO / "tests" / "team" / ".auth" / "team_seed.json"
SPEC_FILE = Path(os.environ.get("A2_SPEC", REPO / "openapi" / "leads_api.yaml"))
DATAGEN_OUT = Path(os.environ.get("A2_DATAGEN_OUT", REPO / "tools" / "datagen" / "out"))
UID = "XUIDXUID"
TIMEOUT = 60

# (operationId, status) pairs observed during the run -> status-code coverage.
OBSERVED = set()
# (kind, id) of every record created through Client.call (see Tracker).
CREATED = []


def new_token():
    return uuid.uuid4().hex[:10]


# ------------------------------------------------------------------ tokens
def load_seed():
    return json.loads(SEED_FILE.read_text(encoding="utf-8"))


def _token_ok(access):
    try:
        r = requests.get(f"{API}/api/leads/?limit=1", headers={"Authorization": f"Bearer {access}"},
                         timeout=TIMEOUT)
        return r.status_code == 200
    except requests.RequestException:
        return False


def fresh_seed():
    """Seed JSON with valid access tokens; re-mints them (1 h lifetime) if needed."""
    seed = load_seed() if SEED_FILE.exists() else None
    if seed and all(_token_ok(u["access"]) for u in seed["users"].values()):
        return seed
    subprocess.run(["bash", str(REPO / "scripts" / "team" / "seed_team_data.sh"), "--tokens"],
                   cwd=REPO, check=True, capture_output=True, text=True)
    seed = load_seed()
    assert all(_token_ok(u["access"]) for u in seed["users"].values()), "token minting failed"
    return seed


# ------------------------------------------------------------------ client
class Resp:
    def __init__(self, r):
        self.raw = r
        self.status = r.status_code
        self.ctype = r.headers.get("Content-Type", "")
        try:
            self.json = r.json()
        except ValueError:
            self.json = None
        self.text = r.text

    def __repr__(self):
        body = json.dumps(self.json)[:400] if self.json is not None else self.text[:200]
        return f"<{self.raw.request.method} {self.raw.request.url} -> {self.status} {body}>"


def _as_text(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, dict)):
        return json.dumps(v)
    return str(v)


class Client:
    def __init__(self, name, access=None, headers=None):
        self.name = name
        self.headers = dict(headers or {})
        if access:
            self.headers["Authorization"] = f"Bearer {access}"

    def call(self, method, path, body=None, params=None, op=None, raw_body=None, encoding="json"):
        kw = {"headers": dict(self.headers), "params": params, "timeout": TIMEOUT}
        if encoding == "form":
            # application/x-www-form-urlencoded: every value travels as text.
            kw["data"] = {k: _as_text(v) for k, v in (body or {}).items() if v is not None}
        elif encoding == "multipart":
            # multipart/form-data, one text part per field (no file).
            kw["files"] = {k: (None, _as_text(v)) for k, v in (body or {}).items() if v is not None}
        elif raw_body is not None:
            kw["data"] = raw_body
            kw["headers"]["Content-Type"] = "application/json"
        elif body is not None or method in ("POST", "PUT", "PATCH"):
            kw["json"] = body if body is not None else {}
        r = Resp(requests.request(method, API + path, **kw))
        if op:
            OBSERVED.add((op, r.status))
        # Safety net for teardown: remember EVERY record a request created,
        # even when the test fails before it could register it.
        if r.status == 200 and isinstance(r.json, dict):
            if method == "POST" and path == "/api/leads/" and r.json.get("id"):
                CREATED.append(("lead", r.json["id"]))
            for key in ("opportunity_id", "contact_id", "account_id"):
                if r.json.get(key):
                    CREATED.append((key, r.json[key]))
        return r

    def get(self, path, params=None, op=None):
        return self.call("GET", path, params=params, op=op)

    def post(self, path, body, op="leads_create"):
        return self.call("POST", path, body, op=op)

    def patch(self, path, body, op="leads_partial_update"):
        return self.call("PATCH", path, body, op=op)

    def put(self, path, body, op="leads_update"):
        return self.call("PUT", path, body, op=op)

    def delete(self, path, op="leads_destroy"):
        return self.call("DELETE", path, op=op)


# ----------------------------------------------------------- data helpers
def base_body(tok, tag="lead", **over):
    body = {
        "first_name": f"A2 {tok}",
        "last_name": f"T{tok}",
        "company_name": f"A2Co {tok}",
        "email": f"a2.{tag}.{tok}@example.com",
    }
    body.update(over)
    return body


def sub_uid(value, tok8):
    if isinstance(value, str):
        return value.replace(UID, tok8)
    if isinstance(value, list):
        return [sub_uid(v, tok8) for v in value]
    if isinstance(value, dict):
        return {k: sub_uid(v, tok8) for k, v in value.items()}
    return value


def lead_detail(client, lead_id):
    r = client.get(f"/api/leads/{lead_id}/", op="leads_retrieve")
    return r, (r.json or {}).get("lead_obj") if r.status == 200 else None


def search_leads(client, text):
    """All leads (open + closed lists) matching `text` visible to client."""
    r = client.get("/api/leads/", params={"search": text, "limit": 1000}, op="leads_list")
    assert r.status == 200, r
    return r.json["open_leads"]["open_leads"] + r.json["close_leads"]["close_leads"]


def error_fields(body):
    """Field names named in any of the three 400 envelopes."""
    if not isinstance(body, dict):
        return set()
    if isinstance(body.get("errors"), dict):
        return set(body["errors"])
    return {k for k in body if k not in ("error", "detail")}


VOLATILE = {"updated_at", "phone_e164", "kanban_order", "waiting_since", "is_unanswered",
            "first_response_at", "first_response_by", "first_response_by_details",
            "last_outbound_at", "last_enquiry_at"}


def strip(lead, extra=()):
    return {k: v for k, v in lead.items() if k not in VOLATILE and k not in extra}


def _ids(items):
    out = set()
    for i in items or []:
        out.add(str(i["id"]) if isinstance(i, dict) else str(i))
    return out


def assert_stored(field, sent, stored_lead, case=None):
    """Assert the read-back value equals what was sent (type-aware)."""
    stored = stored_lead.get(field)
    if case and case.get("effect") == "ignored":
        assert not (_ids(stored) & _ids(sent)), f"{field}: ignored id was stored: {stored}"
        return
    if field in ("assigned_to", "teams", "tags", "contacts"):
        assert _ids(sent) <= _ids(stored), f"{field}: sent {sent}, stored {stored}"
        return
    if field == "custom_fields" or (case and case.get("effect") == "stored_empty"):
        # The team org has no custom-field definitions: every key is dropped.
        assert stored in ({}, None), f"{field}: sent {sent!r}, stored {stored!r}"
        return
    if sent in (None, ""):
        assert stored in (None, ""), f"{field}: sent {sent!r}, stored {stored!r}"
        return
    if field == "probability":
        assert stored == int(Decimal(str(sent))), f"{field}: sent {sent!r}, stored {stored!r}"
    elif field == "opportunity_amount":
        assert Decimal(str(stored)) == Decimal(str(sent)), f"{field}: {sent!r} vs {stored!r}"
    elif field == "is_active":
        assert stored is bool(sent), f"{field}: {sent!r} vs {stored!r}"
    elif field == "email":
        assert str(stored).lower() == str(sent).lower(), f"{field}: {sent!r} vs {stored!r}"
    else:
        assert stored == sent, f"{field}: sent {sent!r}, stored {stored!r}"


# ---------------------------------------------------------- generated data
def load_cases(op_id, where=None):
    path = DATAGEN_OUT / f"{op_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing - run python tools/datagen/generate.py first")
    doc = json.loads(path.read_text(encoding="utf-8"))
    cases = doc["cases"]
    if where:
        cases = [c for c in cases if where(c)]
    return cases


# Generated cases whose SPEC-DERIVED expectation is broken by a recorded defect.
# They run as strict xfail with raises=AssertionError: only a failed assertion
# (the defect) counts as the expected failure; a crash, ConnectionError or
# timeout is reported as a real failure, and a fixed defect XPASSes and fails
# the run, which forces this table (and the defect status) to be updated.
KNOWN_DEFECTS = {
    # first_name / last_name of 245..255 chars are valid per field (maxLength 255),
    # but "first last" (> 255) is written to Activity.entity_name varchar(255)
    # by common/signals.py get_entity_name -> DataError -> HTTP 500.
    r"^leads_(create|partial_update|update)\.(first_name|last_name)\.BVA\.maxLength\.(below|at)$":
        ("DEF-A2-001", "spec says accept, API answers 500"),
    # leads.updates.converts() uses bool(value): every non-empty string
    # ("false", "0", "abc"), [1], -1 and 2 take the irreversible conversion branch.
    r"^leads_partial_update\.is_converted\.(EP\.((form_|multipart_)?text_false\.(false|0)"
    r"|wrong_type_(string_word|array))|BVA\.(minimum\.below|maximum\.above))$":
        ("DEF-A1-001", "is_converted read with bool(): a 'false' / invalid value converts the lead"),
    # validate_payload is called with `payload or {}` and a non-JSON string is
    # turned into None: "not-an-object", [] and false are accepted silently.
    r"^leads_(create|partial_update|update)\.custom_fields\.EP\.wrong_type_(string_not_json|empty_array|boolean_false)$":
        ("DEF-A2-012", "custom_fields of the wrong type accepted silently (200)"),
}


def known_defect(case_id):
    for pattern, (defect, _) in KNOWN_DEFECTS.items():
        if re.search(pattern, case_id):
            return defect
    return None


def known_defect_reason(case_id):
    for pattern, (defect, why) in KNOWN_DEFECTS.items():
        if re.search(pattern, case_id):
            return f"{defect}: {why}"
    return None


def case_marks(case, pytest):
    marks = [pytest.mark.api, getattr(pytest.mark, case["technique"].lower())]
    reason = known_defect_reason(case["id"])
    if reason:
        marks.append(pytest.mark.xfail(strict=True, raises=AssertionError, reason=reason))
    for rid in case.get("rules", []) + case.get("requirements", []):
        marks.append(getattr(pytest.mark, rid.replace("-", "_")))
    return marks


def params_from(op_id, pytest, where=None):
    return [pytest.param(c, id=c["id"], marks=case_marks(c, pytest)) for c in load_cases(op_id, where)]


# ---------------------------------------------------------- contract check
_SPEC = None


def spec():
    global _SPEC
    if _SPEC is None:
        _SPEC = yaml.safe_load(SPEC_FILE.read_text(encoding="utf-8"))
    return _SPEC


def _resolve(node):
    s = spec()
    while isinstance(node, dict) and "$ref" in node:
        target = s
        for part in node["$ref"][2:].split("/"):
            target = target[part]
        node = target
    return node


def to_jsonschema(node):
    """OpenAPI 3.0 schema -> JSON Schema (nullable, refs inlined, x-* dropped)."""
    node = _resolve(node)
    if isinstance(node, list):
        return [to_jsonschema(n) for n in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for k, v in node.items():
        if k.startswith("x-") or k in ("example", "nullable", "format", "description", "title"):
            continue
        if k == "properties":
            out[k] = {pk: to_jsonschema(pv) for pk, pv in v.items()}
        elif k in ("items", "additionalProperties", "not"):
            out[k] = to_jsonschema(v) if isinstance(v, dict) else v
        elif k in ("oneOf", "anyOf", "allOf"):
            out[k] = [to_jsonschema(x) for x in v]
        else:
            out[k] = copy.deepcopy(v)
    if node.get("nullable"):
        out = {"anyOf": [out, {"type": "null"}]}
    return out


def find_operation(op_id):
    for path, item in spec()["paths"].items():
        for method, op in item.items():
            if isinstance(op, dict) and op.get("operationId") == op_id:
                return path, method, op
    raise KeyError(op_id)


def check_contract(op_id, resp):
    """The response's status is documented for op_id and (JSON) body matches."""
    import jsonschema

    _, _, op = find_operation(op_id)
    responses = op["responses"]
    key = str(resp.status)
    assert key in responses, f"{op_id}: status {key} is not documented in the spec ({list(responses)})"
    content = _resolve(responses[key]).get("content", {})
    if "application/json" in content and resp.json is not None:
        schema = to_jsonschema(content["application/json"]["schema"])
        jsonschema.validate(resp.json, schema)
    elif resp.json is None:
        assert "text/html" in content or not content, f"{op_id}: non-JSON body not documented for {key}"
