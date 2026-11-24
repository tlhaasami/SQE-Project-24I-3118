"""Exploratory probe for the review fixes (G1b, G1c): raw observations, no assertions.

    tests/team/api/.venv/Scripts/python tests/team/api/review_probe.py > docs/team/results/area2_review_probe_raw.txt

Runs against the live API (A2_API, default http://localhost:8000) as the seeded
USER, creates its own leads (and, for conversions, Account/Contact/Opportunity)
and deletes exactly those afterwards as ADMIN. Prints one line per request:
method, body encoding, sent value, HTTP status, response (cut), lead status after.
"""

import datetime
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a2lib  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
seed = a2lib.fresh_seed()
API = a2lib.API
H = {"Authorization": "Bearer " + seed["users"]["user"]["access"]}
A = {"Authorization": "Bearer " + seed["users"]["admin"]["access"]}
leads, related = [], []


def mk():
    b = a2lib.base_body(a2lib.new_token(), "probe", status="assigned")
    r = requests.post(API + "/api/leads/", json=b, headers=H, timeout=60)
    leads.append(r.json()["id"])
    return r.json()["id"], b


def read(i):
    return requests.get(f"{API}/api/leads/{i}/", headers=H, timeout=60).json()["lead_obj"]


def send(method, path, body, enc):
    if enc == "json":
        return requests.request(method, API + path, json=body, headers=H, timeout=60)
    if enc == "form":
        return requests.request(method, API + path, data=body, headers=H, timeout=60)
    return requests.request(method, API + path, files={k: (None, str(v)) for k, v in body.items()},
                            headers=H, timeout=60)


def note(r):
    try:
        j = r.json()
    except ValueError:
        return r.text[:100]
    for k in ("account_id", "contact_id", "opportunity_id"):
        if isinstance(j, dict) and j.get(k):
            related.append((k, j[k]))
    return json.dumps(j)[:120]


try:
    print(f"== review probe {datetime.datetime.now().astimezone().isoformat(timespec='seconds')} API {API}")
    print("== 1. is_converted on PATCH / PUT (lead status before: assigned)")
    values = [("json", True), ("json", False), ("json", "false"), ("json", "true"), ("json", "0"), ("json", "1"),
              ("json", None), ("json", 0), ("json", 1), ("json", 2), ("json", -1), ("json", ""), ("json", "abc"),
              ("json", [1]), ("form", "false"), ("form", "true"), ("form", "0"), ("form", "1"), ("form", ""),
              ("multipart", "false"), ("multipart", "0"), ("multipart", "true")]
    for method in ("PATCH", "PUT"):
        for enc, v in values:
            i, b = mk()
            body = {"title": "edited", "is_converted": v}
            if method == "PUT":
                body = dict(b, is_active=True, **body)
            r = send(method, f"/api/leads/{i}/", body, enc)
            print(f"{method:5s} {enc:9s} is_converted={json.dumps(v):8s} -> {r.status_code} {note(r)} | status after={read(i)['status']!r}")

    print("== 2. custom_fields (JSON body)")
    for v in [{}, {"x": 1}, [], [1], "not-json", '{"a": 1}', 5, True, False, None, ""]:
        for method in ("POST", "PATCH", "PUT"):
            if method == "POST":
                b = a2lib.base_body(a2lib.new_token(), "pcf", custom_fields=v)
                r = requests.post(API + "/api/leads/", json=b, headers=H, timeout=60)
                if r.status_code == 200:
                    leads.append(r.json()["id"])
                stored = read(r.json()["id"]).get("custom_fields") if r.status_code == 200 else "-"
            else:
                i, b = mk()
                body = {"custom_fields": v} if method == "PATCH" else dict(b, custom_fields=v)
                r = requests.request(method, f"{API}/api/leads/{i}/", json=body, headers=H, timeout=60)
                stored = read(i).get("custom_fields")
            print(f"{method:5s} custom_fields={json.dumps(v):12s} -> {r.status_code} {r.text[:110]} | stored={json.dumps(stored)}")

    print("== 3. PUT without is_active: JSON vs form vs multipart (is_active before: true)")
    for enc in ("json", "form", "multipart"):
        i, b = mk()
        r = send("PUT", f"/api/leads/{i}/", dict(b, title="edited"), enc)
        print(f"PUT   {enc:9s} body without is_active -> {r.status_code} {note(r)} | is_active after={read(i)['is_active']}")

    print("== 4. duplicate e-mail: pre-check path vs DB-constraint path (Kelvin sign U+212A)")
    tok = a2lib.new_token()
    b1 = a2lib.base_body(tok, "k")
    b1["email"] = f"k.{tok}@example.com"
    r1 = requests.post(API + "/api/leads/", json=b1, headers=H, timeout=60)
    leads.append(r1.json().get("id"))
    print("create  k.<tok>@example.com       ->", r1.status_code, r1.text[:120])
    r2 = requests.post(API + "/api/leads/", json=dict(b1, first_name="dup"), headers=H, timeout=60)
    print("same    k.<tok>@example.com       ->", r2.status_code, r2.text[:160])
    r3 = requests.post(API + "/api/leads/", json=dict(b1, email=f"\u212a.{tok}@example.com"), headers=H, timeout=60)
    print("kelvin  U+212A.<tok>@example.com ->", r3.status_code, r3.text[:160])
    if r3.status_code == 200:
        leads.append(r3.json()["id"])

finally:
    # cleanup: exactly what this probe created
    for k, x in related:
        path = {"account_id": "accounts", "contact_id": "contacts", "opportunity_id": "opportunities"}[k]
        requests.delete(f"{API}/api/{path}/{x}/", headers=A, timeout=60)
    gone = 0
    for i in filter(None, leads):
        gone += requests.delete(f"{API}/api/leads/{i}/", headers=A, timeout=60).status_code == 200
    print(f"== cleanup: {gone}/{len([x for x in leads if x])} leads, {len(related)} related records deleted")
