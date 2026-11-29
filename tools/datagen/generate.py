#!/usr/bin/env python3
"""Spec-driven test-data generator (SE3002 SQE, area 2).

Reads an OpenAPI 3 spec (default: openapi/leads_api.yaml) and, for every input
of every operation (request-body properties, query parameters, path
parameters), writes:

  * Equivalence-partitioning (EP) cases: one VALID representative per valid
    class and ONE invalid value per invalid class (wrong type, null when not
    nullable, empty string when blank is refused, too long, out of enum, wrong
    case, malformed e-mail / URI / pattern / date, impossible date, below
    minimum, above maximum, too many decimal places, missing conditionally
    required field, duplicate of a unique field, malformed id ...).
  * 3-point boundary-value-analysis (BVA) cases: just below, at and just above
    EVERY limit found in the spec: minLength, maxLength, minimum, maximum,
    x-decimal-places, and the calendar limits of format: date.

Every case carries the expected outcome DERIVED FROM THE SPEC (accept/reject,
expected HTTP status, observable effect), its technique and class, and the
BR/FR ids found on the schema (x-business-rules / x-requirements), so the API
tests in tests/team/api are parametrised from this output only.

    python tools/datagen/generate.py                     # spec -> tools/datagen/out/
    python tools/datagen/generate.py --spec openapi/demo_changed_spec.yaml --out tools/datagen/out_demo

Only PyYAML is required. Vendor extensions are documented in
tools/datagen/README.md and in the spec's info.description.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SPEC = ROOT / "openapi" / "leads_api.yaml"
DEFAULT_OUT = ROOT / "tools" / "datagen" / "out"

# Marker the tests replace with 8 random hex chars (same length, so string
# lengths chosen for BVA stay exact) to keep e-mails unique per run.
UID = "XUIDXUID"
HTTP_METHODS = ("get", "post", "put", "patch", "delete")


# --------------------------------------------------------------------- spec
def load_spec(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def resolve(spec, node):
    """Resolve local $ref chains (``#/a/b``)."""
    seen = 0
    while isinstance(node, dict) and "$ref" in node:
        ref = node["$ref"]
        if not ref.startswith("#/"):
            raise ValueError(f"only local refs are supported: {ref}")
        target = spec
        for part in ref[2:].split("/"):
            target = target[part]
        node = target
        seen += 1
        if seen > 50:
            raise ValueError(f"$ref cycle at {ref}")
    return node


def flatten_schema(spec, schema):
    """Merge ``allOf`` parts into one object schema (properties united)."""
    schema = resolve(spec, schema)
    if "allOf" not in schema:
        return copy.deepcopy(schema)
    merged = {k: copy.deepcopy(v) for k, v in schema.items() if k != "allOf"}
    merged.setdefault("type", "object")
    props = {}
    required = []
    for part in schema["allOf"]:
        part = flatten_schema(spec, part)
        props.update(copy.deepcopy(part.get("properties", {})))
        required += part.get("required", [])
        for k, v in part.items():
            if k.startswith("x-") and k not in merged:
                merged[k] = copy.deepcopy(v)
    merged["properties"] = props
    if required:
        merged["required"] = required
    # x-patch-overrides: {field: {key: value}} adjusts properties of this body.
    for field, override in (schema.get("x-patch-overrides") or {}).items():
        if field in props:
            props[field].update(copy.deepcopy(override))
    return merged


def spec_fingerprint(path):
    # Line endings normalised to LF: the repository stores the spec with LF, but a
    # Windows checkout (core.autocrlf=true) has CRLF, which gave a different hash
    # than the Linux CI runner (GitHub first run, docs/team/ci_scenarios/README.md s.6).
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


# ------------------------------------------------------------- value makers
def text(n):
    """Deterministic plain text of exactly n characters."""
    base = "a2"
    return (base + "x" * max(0, n))[:n] if n > 0 else ""


def email_of_length(n):
    """A syntactically valid e-mail of exactly n characters containing UID.

    local part <= 64 chars, every domain label <= 63 chars (RFC 5321 / Django
    EmailValidator), so only the length decides acceptance.
    """
    suffix = "@example.com"
    local_base = "a2." + UID + "."
    if n < len(local_base) - 1 + len(suffix):
        raise ValueError(f"cannot build an e-mail of {n} chars")
    remaining = n - len(suffix)
    local_len = min(64, remaining)
    local = (local_base + "e" * 64)[:local_len]
    if local.endswith("."):
        local = local[:-1] + "e"
    rest = remaining - local_len
    labels = []
    while rest > 0:
        size = min(64, rest)  # label (<=63) + its dot
        if size == 1:  # a lone dot is not a label: move one char from local
            labels.append("d.")
            local = local[:-1]
            rest -= 1
            continue
        labels.append("d" * (size - 1) + ".")
        rest -= size
    value = local + "@" + "".join(labels) + suffix[1:]
    assert len(value) == n, (len(value), n)
    return value


def uri_of_length(n):
    base = "https://example.com/"
    return base + "p" * (n - len(base))


def phone_of_length(n):
    return "1" * n


def fmt_decimal(value, places):
    q = Decimal(1).scaleb(-places)
    return str(Decimal(str(value)).quantize(q))


# ---------------------------------------------------------- case container
class CaseBuilder:
    def __init__(self, operation, location, field, schema, meta):
        self.operation = operation
        self.location = location
        self.field = field
        self.schema = schema
        self.meta = meta  # method, path, reject_status, accept_status
        self.cases = []
        self.rules = list(schema.get("x-business-rules", []))
        self.reqs = list(schema.get("x-requirements", []))

    def add(self, technique, klass, value=None, expected="accept", note="",
            omit=False, extra=None, effect=None, limit=None, point=None,
            expected_status=None, weakness=None, encoding=None):
        idx = len(self.cases) + 1
        case_id = f"{self.operation}.{self.field}.{technique}.{klass}"
        if point:
            case_id += f".{point}"
        if any(c["id"] == case_id for c in self.cases):
            case_id += f".{idx}"
        if expected_status is None:
            expected_status = (
                self.meta["accept_status"] if expected == "accept" else self.meta["reject_status"]
            )
        case = {
            "id": case_id,
            "operation": self.operation,
            "method": self.meta["method"],
            "path": self.meta["path"],
            "location": self.location,
            "field": self.field,
            "technique": technique,
            "class": klass,
            "value": value,
            "omit": omit,
            "extra": extra or {},
            "expected": expected,
            "expected_status": expected_status,
            "effect": effect,
            "limit": limit,
            "point": point,
            "rules": self.rules,
            "requirements": self.reqs,
            "weakness": weakness or self.schema.get("x-weakness"),
            "note": note,
        }
        if encoding and encoding != "json":
            # Only written when not JSON, so every JSON case stays byte-identical.
            case["encoding"] = encoding
        self.cases.append(case)
        return case


# ------------------------------------------------------- body properties
def gen_body_property(cb):
    s = cb.schema
    typ = s.get("type", "string")
    fmt = s.get("format")
    nullable = bool(s.get("nullable"))

    # -- common EP classes -------------------------------------------------
    ignored = s.get("x-ignored")
    if "x-wrong-type" in s:
        cb.add("EP", "wrong_type", s["x-wrong-type"], "reject",
               f"{typ} field given a {type(s['x-wrong-type']).__name__}")
    for name, wrong in (s.get("x-wrong-types") or {}).items():
        if ignored:
            cb.add("EP", f"wrong_type_{name}", wrong, "accept",
                   f"{typ} field given {json.dumps(wrong)}; ignored: {ignored}", effect=_falsy_effect(s))
        else:
            cb.add("EP", f"wrong_type_{name}", wrong, "reject",
                   f"{typ} field given {json.dumps(wrong)} ({type(wrong).__name__})")
    cb.add("EP", "null", None, "accept" if nullable or ignored else "reject",
           "nullable: true" if nullable else "not nullable",
           effect=_falsy_effect(s) if nullable or ignored else None)
    if typ in ("string",) or "x-blank" in s:
        blank = s.get("x-blank")
        if blank is None:  # default: refused only when a minimum length exists
            blank = "reject" if s.get("minLength", 0) >= 1 else "accept"
        cb.add("EP", "empty_string", "", blank, f"x-blank: {blank}",
               effect=_falsy_effect(s) if blank == "accept" and typ != "string" else None)

    # -- type specific -----------------------------------------------------
    if typ == "string" and fmt == "email":
        gen_email(cb)
    elif typ == "string" and fmt == "uri":
        gen_uri(cb)
    elif typ == "string" and fmt == "date":
        gen_date(cb)
    elif typ == "string" and fmt == "decimal":
        gen_decimal(cb)
    elif typ == "string" and "enum" in s:
        gen_enum(cb)
    elif typ == "string" and "pattern" in s:
        gen_pattern_string(cb)
    elif typ == "string":
        gen_plain_string(cb)
    elif typ == "integer":
        gen_integer(cb)
    elif typ == "boolean":
        gen_boolean(cb)
    elif typ == "array":
        gen_array(cb)
    elif typ == "object":
        gen_object(cb)

    # -- business-rule classes ----------------------------------------------
    req_if = s.get("x-required-if")
    if req_if:
        trigger = {req_if["field"]: req_if["equals"]}
        if req_if.get("evaluated", "body") == "body":
            cb.add("EP", "missing_conditionally_required", None, "reject",
                   f"{cb.field} omitted while {req_if['field']} = {req_if['equals']!r}",
                   omit=True, extra=trigger)
        else:
            cb.add("EP", "blank_conditionally_required", "", "reject",
                   f"{cb.field} blanked while {req_if['field']} = {req_if['equals']!r} (checked after the save)",
                   extra=trigger)
    if s.get("x-unique"):
        u = s["x-unique"]
        cb.add("EP", "duplicate", "$dup_upper" if u.get("case_insensitive") else "$dup",
               "reject",
               f"value already used by another lead (scope {u.get('scope')}, "
               f"case-insensitive={u.get('case_insensitive')})")


def _falsy_effect(s):
    """Effect of a value meaning "false / no value" on this field (or None)."""
    if s.get("type") == "object" and s.get("x-unknown-keys") == "drop":
        return "stored_empty"
    return s.get("x-effect-false")


def _bool_case(cb, klass, value, truth, note, point=None, technique="EP", limit=None, encoding=None):
    """A boolean case: truth True/False = valid meaning, None = invalid value."""
    s = cb.schema
    ignored = s.get("x-ignored")
    if ignored:
        cb.add(technique, klass, value, "accept", f"{note}; ignored: {ignored}",
               effect=s.get("x-effect-false"), point=point, limit=limit, encoding=encoding)
    elif truth is None:
        cb.add(technique, klass, value, "reject", note, point=point, limit=limit, encoding=encoding)
    else:
        effect = s.get("x-effect-true") if truth else s.get("x-effect-false")
        cb.add(technique, klass, value, "accept", note, effect=effect, point=point, limit=limit,
               encoding=encoding)


def gen_boolean(cb):
    s = cb.schema
    _bool_case(cb, "valid", True, True, "boolean true", point="true")
    _bool_case(cb, "valid", False, False, "boolean false", point="false")
    if s.get("x-boolean-text"):
        # DRF BooleanField text forms (what form / multipart bodies carry).
        for v, truth in (("true", True), ("1", True)):
            _bool_case(cb, "text_true", v, truth, f"JSON string {v!r} means true", point=v)
        for v, truth in (("false", False), ("0", False)):
            _bool_case(cb, "text_false", v, truth, f"JSON string {v!r} means false", point=v)
    if s.get("x-int-coded"):
        _bool_case(cb, "int_true", 1, True, "integer 1 means true", point="1")
        _bool_case(cb, "int_false", 0, False, "integer 0 means false", point="0")
        if not s.get("x-ignored"):
            # The integer coding has the domain {0, 1}: 3-point BVA on both limits.
            for v, pt in ((-1, "below"), (0, "at"), (1, "above")):
                _bool_case(cb, "minimum", v, None if v < 0 else bool(v),
                           f"integer {v} vs boolean-integer minimum 0", point=pt, technique="BVA", limit=0)
            for v, pt in ((0, "below"), (1, "at"), (2, "above")):
                _bool_case(cb, "maximum", v, None if v > 1 else bool(v),
                           f"integer {v} vs boolean-integer maximum 1", point=pt, technique="BVA", limit=1)
    for enc in s.get("x-encodings") or []:
        texts = [("true", True), ("1", True), ("false", False), ("0", False)]
        for v, truth in texts:
            klass = f"{enc}_text_{'true' if truth else 'false'}"
            _bool_case(cb, klass, v, truth, f"{enc}-encoded body, text {v!r}", point=v, encoding=enc)
        if s.get("x-blank") == "accept" or s.get("nullable"):
            _bool_case(cb, f"{enc}_empty", "", False, f"{enc}-encoded body, empty text", encoding=enc)


def gen_object(cb):
    s = cb.schema
    effect = _falsy_effect(s)
    cb.add("EP", "valid", {}, "accept", "empty object", effect=effect, point="empty")
    if s.get("x-unknown-keys") == "drop":
        cb.add("EP", "valid", {"a2_unknown_key": "A2 " + UID}, "accept",
               "object with a key that has no definition (dropped)", effect=effect, point="unknown_key")
    if s.get("x-string-encoded"):
        cb.add("EP", "valid", json.dumps({"a2_unknown_key": "A2 " + UID}), "accept",
               "object sent as JSON text (parsed, then the unknown key is dropped)", effect=effect,
               point="json_text")
    # No BVA: an object schema without minProperties / maxProperties has no limit.


def _length_bva(cb, lo_valid_make, minimum=None, maximum=None):
    if minimum is not None and minimum > 0:
        for n, pt in ((minimum - 1, "below"), (minimum, "at"), (minimum + 1, "above")):
            if n < 0:
                continue
            cb.add("BVA", "minLength", lo_valid_make(n), "reject" if n < minimum else "accept",
                   f"length {n} vs minLength {minimum}", limit=minimum, point=pt)
    if maximum is not None:
        for n, pt in ((maximum - 1, "below"), (maximum, "at"), (maximum + 1, "above")):
            cb.add("BVA", "maxLength", lo_valid_make(n), "reject" if n > maximum else "accept",
                   f"length {n} vs maxLength {maximum}", limit=maximum, point=pt)


def gen_plain_string(cb):
    s = cb.schema
    cb.add("EP", "valid", "A2 value " + UID, "accept", "ordinary text")
    if "maxLength" in s:
        cb.add("EP", "too_long", text(s["maxLength"] * 2), "reject",
               f"{s['maxLength'] * 2} chars, maxLength {s['maxLength']}")
    _length_bva(cb, text, s.get("minLength"), s.get("maxLength"))


def gen_pattern_string(cb):
    s = cb.schema
    cb.add("EP", "valid", "+1 (202) 555-0147", "accept", "matches pattern")
    cb.add("EP", "pattern_mismatch", "abcdefgh", "reject", f"letters vs pattern {s['pattern']}")
    if "maxLength" in s:
        cb.add("EP", "too_long", phone_of_length(s["maxLength"] * 2), "reject",
               f"{s['maxLength'] * 2} chars")
    _length_bva(cb, phone_of_length, s.get("minLength"), s.get("maxLength"))


def gen_email(cb):
    s = cb.schema
    cb.add("EP", "valid", "a2.valid." + UID + "@example.com", "accept", "well-formed e-mail")
    cb.add("EP", "malformed_no_at", "a2." + UID + ".example.com", "reject", "no @")
    cb.add("EP", "malformed_no_tld", "a2" + UID + "@b", "reject", "domain without a dot")
    if "maxLength" in s:
        cb.add("EP", "too_long", email_of_length(s["maxLength"] + 40), "reject",
               f"{s['maxLength'] + 40} chars")
        _length_bva(cb, email_of_length, None, s["maxLength"])


def gen_uri(cb):
    s = cb.schema
    cb.add("EP", "valid", "https://www.linkedin.com/in/a2-" + UID.lower(), "accept", "absolute URL")
    cb.add("EP", "malformed_uri", "not a url", "reject", "not a URL")
    if "maxLength" in s:
        cb.add("EP", "too_long", uri_of_length(s["maxLength"] * 2), "reject",
               f"{s['maxLength'] * 2} chars")
        _length_bva(cb, uri_of_length, None, s["maxLength"])


def gen_enum(cb):
    s = cb.schema
    members = list(s["enum"])
    reps = members if len(members) <= 6 else [members[0], members[len(members) // 2], members[-1]]
    for m in reps:
        cb.add("EP", "valid", m, "accept", f"enum member ({len(members)} total)",
               point=str(m).replace(" ", "_").lower())
    cb.add("EP", "out_of_enum", "a2-not-a-member", "reject", "not in enum")
    for m in members:
        alt = m.upper() if m != m.upper() else m.lower()
        if alt != m and alt not in members:
            cb.add("EP", "wrong_case", alt, "reject", f"case variant of {m!r}")
            break
    # A maxLength on an enum is not a reachable limit: every value of length
    # max-1 / max / max+1 that is not a member is already in out_of_enum.


def gen_integer(cb):
    s = cb.schema
    lo, hi = s.get("minimum"), s.get("maximum")
    mid = (lo + hi) // 2 if lo is not None and hi is not None else (lo or 0) + 1
    cb.add("EP", "valid", mid, "accept", "inside the range")
    cb.add("EP", "non_integer", mid + 0.5, "reject", "fractional number")
    if lo is not None:
        cb.add("EP", "below_minimum", lo - 50, "reject", f"< minimum {lo}")
        for v, pt in ((lo - 1, "below"), (lo, "at"), (lo + 1, "above")):
            cb.add("BVA", "minimum", v, "reject" if v < lo else "accept",
                   f"{v} vs minimum {lo}", limit=lo, point=pt)
    if hi is not None:
        cb.add("EP", "above_maximum", hi + 50, "reject", f"> maximum {hi}")
        for v, pt in ((hi - 1, "below"), (hi, "at"), (hi + 1, "above")):
            cb.add("BVA", "maximum", v, "reject" if v > hi else "accept",
                   f"{v} vs maximum {hi}", limit=hi, point=pt)


def gen_decimal(cb):
    s = cb.schema
    places = int(s.get("x-decimal-places", 2))
    digits = s.get("x-max-digits")
    step = Decimal(1).scaleb(-places)
    lo = Decimal(str(s["minimum"])) if "minimum" in s else None
    hi = Decimal(str(s["maximum"])) if "maximum" in s else None
    if hi is None and digits is not None:
        hi = Decimal(10) ** (digits - places) - step
    cb.add("EP", "valid", fmt_decimal(1500.5, places), "accept", "inside the range")
    cb.add("EP", "non_numeric", "abc", "reject", "not a number")
    cb.add("EP", "not_finite", "NaN", "reject", "NaN is not a finite number")
    cb.add("EP", "too_many_decimal_places", "10." + "1" * (places + 3), "reject",
           f"{places + 3} decimal places > {places}")
    if lo is not None:
        cb.add("EP", "below_minimum", fmt_decimal(lo - 100, places), "reject", f"< minimum {lo}")
        for v, pt in ((lo - step, "below"), (lo, "at"), (lo + step, "above")):
            cb.add("BVA", "minimum", fmt_decimal(v, places), "reject" if v < lo else "accept",
                   f"{v} vs minimum {lo}", limit=str(lo), point=pt)
    if hi is not None:
        cb.add("EP", "above_maximum", fmt_decimal(hi * 5, places), "reject", f"> maximum {hi}")
        for v, pt in ((hi - step, "below"), (hi, "at"), (hi + step, "above")):
            cb.add("BVA", "maximum", fmt_decimal(v, places), "reject" if v > hi else "accept",
                   f"{v} vs maximum {hi} (max_digits {digits})", limit=str(hi), point=pt)
    # decimal places: (places-1), places, places+1
    for n, pt in ((places - 1, "below"), (places, "at"), (places + 1, "above")):
        if n < 0:
            continue
        value = "1" if n == 0 else "1." + "1" * n
        cb.add("BVA", "decimal_places", value, "reject" if n > places else "accept",
               f"{n} decimal places vs {places}", limit=places, point=pt)


def gen_date(cb, reject_status=None):
    kw = {"expected_status": reject_status} if reject_status else {}
    cb.add("EP", "valid", "2026-12-31", "accept", "ISO date")
    cb.add("EP", "wrong_format", "31/12/2026", "reject", "DD/MM/YYYY instead of YYYY-MM-DD", **kw)
    cb.add("EP", "impossible_date", "2026-02-30", "reject", "30 February", **kw)
    # Calendar limits (3-point): day >= 1, day <= days-in-month (Feb 2027: 28), month <= 12.
    for v, pt, ok in (("2027-01-00", "below", False), ("2027-01-01", "at", True), ("2027-01-02", "above", True)):
        cb.add("BVA", "day_minimum", v, "accept" if ok else "reject", "day-of-month lower limit 1",
               limit=1, point=pt, **({} if ok else kw))
    for v, pt, ok in (("2027-02-27", "below", True), ("2027-02-28", "at", True), ("2027-02-29", "above", False)):
        cb.add("BVA", "day_maximum", v, "accept" if ok else "reject",
               "day-of-month upper limit (28 in Feb 2027)", limit=28, point=pt, **({} if ok else kw))
    for v, pt, ok in (("2027-11-15", "below", True), ("2027-12-15", "at", True), ("2027-13-15", "above", False)):
        cb.add("BVA", "month_maximum", v, "accept" if ok else "reject", "month upper limit 12",
               limit=12, point=pt, **({} if ok else kw))


def gen_array(cb):
    s = cb.schema
    item = s.get("items", {})
    runtime = s.get("x-runtime-valid", "empty")
    if runtime and runtime != "empty":
        cb.add("EP", "valid", [runtime], "accept", f"runtime value {runtime}")
    cb.add("EP", "valid", [], "accept", "empty list", point="empty")
    if item.get("format") == "uuid":
        cb.add("EP", "malformed_item", ["not-a-uuid"], "reject", "item is not a UUID")
        cb.add("EP", "unknown_id", ["$random_uuid"], "accept",
               "well-formed UUID that is not an org record (silently dropped)",
               effect="ignored")


# --------------------------------------------------------- query / path
def gen_query_param(cb):
    s = cb.schema
    typ = s.get("type", "string")
    oor = cb.meta.get("x-out-of-range", {})
    if typ == "integer":
        lo, hi = s.get("minimum"), s.get("maximum")
        cb.add("EP", "valid", s.get("default", lo or 0) + 1, "accept", "inside the range")
        cb.add("EP", "wrong_type", "abc", "accept" if oor.get("wrong_type") in ("default",) else "reject",
               "non-integer", effect=oor.get("wrong_type"))
        if lo is not None:
            below = oor.get("below_min", "reject")
            for v, pt in ((lo - 1, "below"), (lo, "at"), (lo + 1, "above")):
                out = v < lo
                cb.add("BVA", "minimum", v, "reject" if out and below == "reject" else "accept",
                       f"{v} vs minimum {lo}", effect=below if out else None, limit=lo, point=pt)
        if hi is not None:
            above = oor.get("above_max", "reject")
            for v, pt in ((hi - 1, "below"), (hi, "at"), (hi + 1, "above")):
                out = v > hi
                cb.add("BVA", "maximum", v, "reject" if out and above == "reject" else "accept",
                       f"{v} vs maximum {hi}", effect=above if out else None, limit=hi, point=pt)
    elif typ == "string" and "enum" in s:
        members = list(s["enum"])
        reps = members if len(members) <= 6 else [members[0], members[len(members) // 2], members[-1]]
        for m in reps:
            cb.add("EP", "valid", m, "accept", f"enum member ({len(members)} total)",
                   point=m.replace(" ", "_"))
        unknown = cb.meta.get("x-unknown-enum", "reject")
        cb.add("EP", "out_of_enum", "a2-bogus", "reject" if unknown == "reject" else "accept",
               f"unknown value ({unknown})", effect=None if unknown == "reject" else unknown)
    elif typ == "string" and s.get("format") == "uuid":
        cb.add("EP", "valid", "$profile.user", "accept", "well-formed id")
        cb.add("EP", "malformed", "not-a-uuid", "reject", "not a UUID")
        cb.add("EP", "unknown_id", "$random_uuid", "accept", "well-formed, matches nothing", effect="empty")
    elif typ == "string" and s.get("format") == "date":
        cb.add("EP", "empty_string", "", "accept", "blank = no filter", effect="ignored")
        gen_date(cb)
    else:
        cb.add("EP", "valid", "$token", "accept", "matching text")
        cb.add("EP", "no_match", "a2-nothing-matches-" + UID, "accept", "matches nothing", effect="empty")
        cb.add("EP", "empty_string", "", "accept", "blank = no filter", effect="ignored")


def gen_path_param(cb):
    s = cb.schema
    if s.get("format") == "uuid":
        cb.add("EP", "valid", "$own_lead", "accept", "visible lead of the caller")
        cb.add("EP", "malformed", "not-a-uuid", "reject", "not a UUID (URL pattern does not match)")
        cb.add("EP", "unknown_id", "$random_uuid", "reject", "well-formed UUID, no such lead")
        cb.add("EP", "foreign_lead", "$foreign_lead", "reject",
               "lead of the same org the caller may not open (BR-02a)")


# --------------------------------------------------------------- driver
ACCEPT_STATUS = {"get": 200, "post": 200, "put": 200, "patch": 200, "delete": 200}


def generate(spec, spec_path=None):
    ops = {}
    for path, item in spec.get("paths", {}).items():
        item = resolve(spec, item)
        shared_params = item.get("parameters", [])
        for method in HTTP_METHODS:
            op = item.get(method)
            if not op or (op.get("x-datagen") or {}).get("skip"):
                continue
            op_id = op["operationId"]
            cases = []
            meta_base = {"method": method.upper(), "path": path,
                         "accept_status": ACCEPT_STATUS[method]}
            # parameters
            for p in list(shared_params) + list(op.get("parameters", [])):
                p = resolve(spec, p)
                if (p.get("x-datagen") or {}).get("skip"):
                    continue
                schema = dict(resolve(spec, p.get("schema", {})))
                for k in ("x-business-rules", "x-requirements", "x-weakness"):
                    if k in p:
                        schema[k] = p[k]
                meta = dict(meta_base)
                meta["x-out-of-range"] = p.get("x-out-of-range", {})
                meta["x-unknown-enum"] = p.get("x-unknown-enum", "reject")
                if p["in"] == "path":
                    meta["reject_status"] = 404
                    cb = CaseBuilder(op_id, "path", p["name"], schema, meta)
                    gen_path_param(cb)
                else:
                    meta["reject_status"] = 400
                    cb = CaseBuilder(op_id, "query", p["name"], schema, meta)
                    gen_query_param(cb)
                cases += cb.cases
            # request body
            body = (op.get("requestBody") or {}).get("content", {}).get("application/json")
            if body:
                schema = flatten_schema(spec, body["schema"])
                for name, prop in schema.get("properties", {}).items():
                    prop = flatten_schema(spec, prop)
                    if (prop.get("x-datagen") or {}).get("skip"):
                        continue
                    meta = dict(meta_base)
                    meta["reject_status"] = 400
                    cb = CaseBuilder(op_id, "body", name, prop, meta)
                    gen_body_property(cb)
                    cases += cb.cases
            ops[op_id] = {
                "operation": op_id,
                "method": method.upper(),
                "path": path,
                "requirements": op.get("x-requirements", []),
                "business_rules": op.get("x-business-rules", []),
                "cases": cases,
            }
    return ops


def summarise(ops):
    summary = {"operations": {}, "totals": {"EP": 0, "BVA": 0, "accept": 0, "reject": 0, "all": 0}}
    for op_id, op in ops.items():
        per_field = {}
        for c in op["cases"]:
            f = per_field.setdefault(c["field"], {"location": c["location"], "EP": 0, "BVA": 0,
                                                  "EP_valid": 0, "EP_invalid": 0})
            f[c["technique"]] += 1
            if c["technique"] == "EP":
                f["EP_valid" if c["expected"] == "accept" else "EP_invalid"] += 1
            summary["totals"][c["technique"]] += 1
            summary["totals"][c["expected"]] += 1
            summary["totals"]["all"] += 1
        summary["operations"][op_id] = {
            "method": op["method"], "path": op["path"], "cases": len(op["cases"]),
            "EP": sum(v["EP"] for v in per_field.values()),
            "BVA": sum(v["BVA"] for v in per_field.values()),
            "inputs": len(per_field), "fields": per_field,
        }
    return summary


def write_out(ops, out_dir, spec_path):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.json"):
        old.unlink()
    fp = spec_fingerprint(spec_path)
    try:
        spec_ref = str(Path(spec_path).resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        spec_ref = str(spec_path)
    for op_id, op in ops.items():
        doc = {"generated_from": spec_ref, "spec_sha256_16": fp, **op}
        (out_dir / f"{op_id}.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8")
    summary = summarise(ops)
    summary["generated_from"] = spec_ref
    summary["spec_sha256_16"] = fp
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    spec = load_spec(args.spec)
    ops = generate(spec, args.spec)
    summary = write_out(ops, args.out, args.spec)
    t = summary["totals"]
    print(f"spec {summary['generated_from']} sha256[:16]={summary['spec_sha256_16']}")
    for op_id, s in summary["operations"].items():
        print(f"  {op_id:24s} {s['method']:6s} {s['path']:22s} inputs={s['inputs']:3d} "
              f"EP={s['EP']:4d} BVA={s['BVA']:4d} cases={s['cases']:4d}")
    print(f"TOTAL cases={t['all']} EP={t['EP']} BVA={t['BVA']} accept={t['accept']} reject={t['reject']}")
    print(f"written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
