"""Unit tests of the generator itself (no network)."""

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import generate as g  # noqa: E402

MINI = {
    "openapi": "3.0.3",
    "info": {"title": "t", "version": "1"},
    "paths": {
        "/things/": {
            "get": {
                "operationId": "things_list",
                "parameters": [
                    {"name": "limit", "in": "query", "schema": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
                     "x-out-of-range": {"below_min": "default", "above_max": "clamp", "wrong_type": "default"}},
                    {"name": "kind", "in": "query", "schema": {"type": "string", "enum": ["a", "b"]}, "x-unknown-enum": "ignore"},
                ],
                "responses": {"200": {"description": "ok"}},
            },
            "post": {
                "operationId": "things_create",
                "requestBody": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Thing"}}}},
                "responses": {"200": {"description": "ok"}},
            },
        },
        "/things/{id}/": {
            "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string", "format": "uuid"}}],
            "patch": {
                "operationId": "things_patch",
                "requestBody": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/ThingPatch"}}}},
                "responses": {"200": {"description": "ok"}},
            },
            "get": {"operationId": "skipped", "x-datagen": {"skip": "x"}, "responses": {"200": {"description": "ok"}}},
        },
    },
    "components": {"schemas": {
        "Thing": {"type": "object", "properties": {
            "name": {"type": "string", "minLength": 1, "maxLength": 10, "nullable": True, "x-wrong-type": ["x"],
                     "x-business-rules": ["BR-X"]},
            "score": {"type": "integer", "minimum": 0, "maximum": 100, "x-blank": "reject", "x-wrong-type": "abc"},
            "price": {"type": "string", "format": "decimal", "minimum": 0, "x-max-digits": 6, "x-decimal-places": 2,
                      "nullable": True},
            "mail": {"type": "string", "format": "email", "maxLength": 254, "x-unique": {"scope": "org", "case_insensitive": True},
                     "x-required-if": {"field": "state", "equals": "done", "evaluated": "body"}},
            "state": {"type": "string", "enum": ["new", "done"]},
            "when": {"type": "string", "format": "date"},
            "flag": {"type": "boolean"},
            "hidden": {"type": "object", "x-datagen": {"skip": "no"}},
        }},
        "ThingPatch": {"allOf": [{"$ref": "#/components/schemas/Thing"}],
                       "x-patch-overrides": {"mail": {"x-required-if": {"field": "state", "equals": "done",
                                                                          "evaluated": "after-save"}}}},
    }},
}


@pytest.fixture(scope="module")
def ops():
    return g.generate(MINI)


def _cases(ops, op, field):
    return {c["id"].split(".", 2)[2]: c for c in ops[op]["cases"] if c["field"] == field}


def test_operations_found_and_skips_respected(ops):
    assert set(ops) == {"things_list", "things_create", "things_patch"}
    assert not any(c["field"] == "hidden" for c in ops["things_create"]["cases"])


def test_string_bva_three_points_on_each_limit(ops):
    c = _cases(ops, "things_create", "name")
    assert [len(c[f"BVA.minLength.{p}"]["value"]) for p in ("below", "at", "above")] == [0, 1, 2]
    assert [c[f"BVA.minLength.{p}"]["expected"] for p in ("below", "at", "above")] == ["reject", "accept", "accept"]
    assert [len(c[f"BVA.maxLength.{p}"]["value"]) for p in ("below", "at", "above")] == [9, 10, 11]
    assert [c[f"BVA.maxLength.{p}"]["expected"] for p in ("below", "at", "above")] == ["accept", "accept", "reject"]


def test_string_ep_classes_one_invalid_value_each(ops):
    c = _cases(ops, "things_create", "name")
    assert c["EP.null"]["expected"] == "accept"  # nullable
    assert c["EP.empty_string"]["expected"] == "reject"  # minLength 1
    assert c["EP.wrong_type"]["value"] == ["x"] and c["EP.wrong_type"]["expected"] == "reject"
    assert len(c["EP.too_long"]["value"]) == 20
    assert c["EP.valid"]["rules"] == ["BR-X"]
    invalid = [x for x in c.values() if x["technique"] == "EP" and x["expected"] == "reject"]
    assert all(not isinstance(x["value"], dict) for x in invalid)  # one value per case


def test_integer_bva_and_ep(ops):
    c = _cases(ops, "things_create", "score")
    assert [c[f"BVA.minimum.{p}"]["value"] for p in ("below", "at", "above")] == [-1, 0, 1]
    assert [c[f"BVA.maximum.{p}"]["value"] for p in ("below", "at", "above")] == [99, 100, 101]
    assert c["BVA.maximum.above"]["expected"] == "reject" and c["BVA.maximum.above"]["expected_status"] == 400
    assert c["EP.non_integer"]["value"] == 50.5
    assert c["EP.empty_string"]["expected"] == "reject"
    assert c["EP.null"]["expected"] == "reject"  # not nullable


def test_decimal_bva_uses_max_digits_and_places(ops):
    c = _cases(ops, "things_create", "price")
    assert [c[f"BVA.minimum.{p}"]["value"] for p in ("below", "at", "above")] == ["-0.01", "0.00", "0.01"]
    assert [c[f"BVA.maximum.{p}"]["value"] for p in ("below", "at", "above")] == ["9999.98", "9999.99", "10000.00"]
    assert [c[f"BVA.decimal_places.{p}"]["value"] for p in ("below", "at", "above")] == ["1.1", "1.11", "1.111"]
    assert c["BVA.decimal_places.above"]["expected"] == "reject"


def test_email_lengths_exact_and_wellformed(ops):
    c = _cases(ops, "things_create", "mail")
    for p, n in (("below", 253), ("at", 254), ("above", 255)):
        v = c[f"BVA.maxLength.{p}"]["value"]
        assert len(v) == n and v.count("@") == 1
        local, domain = v.split("@")
        assert len(local) <= 64 and all(1 <= len(lbl) <= 63 for lbl in domain.split("."))
        assert g.UID in v


@pytest.mark.parametrize("n", range(30, 330, 7))
def test_email_of_length_any_size(n):
    assert len(g.email_of_length(n)) == n


def test_business_rule_classes(ops):
    c = _cases(ops, "things_create", "mail")
    assert c["EP.missing_conditionally_required"]["omit"] is True
    assert c["EP.missing_conditionally_required"]["extra"] == {"state": "done"}
    assert c["EP.duplicate"]["value"] == "$dup_upper"
    p = _cases(ops, "things_patch", "mail")
    assert p["EP.blank_conditionally_required"]["value"] == "" and not p["EP.blank_conditionally_required"]["omit"]


def test_enum_and_date_and_boolean(ops):
    s = _cases(ops, "things_create", "state")
    assert {s["EP.valid.new"]["value"], s["EP.valid.done"]["value"]} == {"new", "done"}
    assert s["EP.wrong_case"]["value"] == "NEW" and s["EP.out_of_enum"]["expected"] == "reject"
    d = _cases(ops, "things_create", "when")
    assert d["BVA.day_maximum.above"]["value"] == "2027-02-29" and d["BVA.day_maximum.above"]["expected"] == "reject"
    assert d["EP.impossible_date"]["expected"] == "reject"
    b = _cases(ops, "things_create", "flag")
    assert {b["EP.valid.true"]["value"], b["EP.valid.false"]["value"]} == {True, False}


def test_query_params_out_of_range_effects(ops):
    c = _cases(ops, "things_list", "limit")
    assert c["BVA.minimum.below"]["value"] == 0 and c["BVA.minimum.below"]["expected"] == "accept"
    assert c["BVA.minimum.below"]["effect"] == "default"
    assert c["BVA.maximum.above"]["value"] == 51 and c["BVA.maximum.above"]["effect"] == "clamp"
    k = _cases(ops, "things_list", "kind")
    assert k["EP.out_of_enum"]["expected"] == "accept" and k["EP.out_of_enum"]["effect"] == "ignore"


def test_path_param_classes(ops):
    c = _cases(ops, "things_patch", "id")
    assert c["EP.malformed"]["expected_status"] == 404
    assert c["EP.valid"]["value"] == "$own_lead"


def test_ids_unique(ops):
    for op in ops.values():
        ids = [c["id"] for c in op["cases"]]
        assert len(ids) == len(set(ids))


def test_constraint_change_changes_output():
    import copy
    spec2 = copy.deepcopy(MINI)
    spec2["components"]["schemas"]["Thing"]["properties"]["score"]["maximum"] = 50
    c = _cases(g.generate(spec2), "things_create", "score")
    assert [c[f"BVA.maximum.{p}"]["value"] for p in ("below", "at", "above")] == [49, 50, 51]


def test_real_spec_generates_and_writes(tmp_path):
    spec = g.load_spec(g.DEFAULT_SPEC)
    ops = g.generate(spec)
    summary = g.write_out(ops, tmp_path, g.DEFAULT_SPEC)
    assert (tmp_path / "leads_create.json").exists()
    doc = json.loads((tmp_path / "leads_create.json").read_text(encoding="utf-8"))
    probs = {c["id"]: c["value"] for c in doc["cases"] if c["field"] == "probability" and c["technique"] == "BVA"}
    assert probs == {f"leads_create.probability.BVA.minimum.{p}": v for p, v in (("below", -1), ("at", 0), ("above", 1))} | \
        {f"leads_create.probability.BVA.maximum.{p}": v for p, v in (("below", 99), ("at", 100), ("above", 101))}
    assert summary["totals"]["all"] == sum(len(o["cases"]) for o in ops.values())


# ---- review fixes (G1b): boolean text / integer coding / encodings, object, x-wrong-types, x-ignored
FLAG = {"type": "boolean", "nullable": True, "x-blank": "accept", "x-boolean-text": True, "x-int-coded": True,
        "x-encodings": ["form", "multipart"], "x-effect-true": "converts", "x-effect-false": "no_conversion",
        "x-wrong-types": {"string_word": "abc", "array": [1]}}
OBJ = {"type": "object", "nullable": True, "x-blank": "accept", "x-unknown-keys": "drop", "x-string-encoded": True,
       "x-wrong-types": {"array": [1], "string_not_json": "not-an-object", "boolean_false": False}}


def _field_cases(schema):
    import copy
    spec2 = copy.deepcopy(MINI)
    spec2["components"]["schemas"]["Thing"]["properties"]["conv"] = schema
    return _cases(g.generate(spec2), "things_create", "conv")


def test_boolean_text_int_and_encodings():
    c = _field_cases(FLAG)
    assert c["EP.text_false.false"]["value"] == "false" and c["EP.text_false.false"]["expected"] == "accept"
    assert c["EP.text_false.false"]["effect"] == "no_conversion"
    assert c["EP.text_true.1"]["effect"] == "converts"
    assert c["EP.null"]["effect"] == "no_conversion" and c["EP.empty_string"]["effect"] == "no_conversion"
    assert [c[f"BVA.minimum.{p}"]["value"] for p in ("below", "at", "above")] == [-1, 0, 1]
    assert [c[f"BVA.maximum.{p}"]["value"] for p in ("below", "at", "above")] == [0, 1, 2]
    assert [c[f"BVA.maximum.{p}"]["expected"] for p in ("below", "at", "above")] == ["accept", "accept", "reject"]
    assert c["BVA.minimum.below"]["expected"] == "reject"
    assert c["EP.form_text_false.false"]["encoding"] == "form"
    assert c["EP.multipart_text_false.0"]["encoding"] == "multipart"
    assert c["EP.multipart_empty"]["effect"] == "no_conversion"
    assert "encoding" not in c["EP.valid.true"]  # JSON cases carry no encoding key
    assert c["EP.wrong_type_string_word"]["expected"] == "reject" and c["EP.wrong_type_array"]["value"] == [1]


def test_ignored_boolean_accepts_everything_without_effect():
    c = _field_cases(dict(FLAG, **{"x-ignored": "not read"}))
    assert all(x["expected"] == "accept" and x["effect"] == "no_conversion" for x in c.values())
    assert not any(x["technique"] == "BVA" for x in c.values())
    assert "EP.wrong_type_string_word" in c and "EP.form_text_true.true" in c


def test_object_classes_and_wrong_types():
    c = _field_cases(OBJ)
    assert c["EP.valid.empty"]["value"] == {} and c["EP.valid.empty"]["effect"] == "stored_empty"
    assert c["EP.valid.unknown_key"]["value"] == {"a2_unknown_key": "A2 " + g.UID}
    assert json.loads(c["EP.valid.json_text"]["value"]) == {"a2_unknown_key": "A2 " + g.UID}
    assert c["EP.null"]["expected"] == "accept" and c["EP.empty_string"]["effect"] == "stored_empty"
    assert {k: v["expected"] for k, v in c.items() if "wrong_type" in k} == {
        "EP.wrong_type_array": "reject", "EP.wrong_type_string_not_json": "reject",
        "EP.wrong_type_boolean_false": "reject"}
    assert not any(x["technique"] == "BVA" for x in c.values())  # no size limit -> no BVA


def test_real_spec_covers_is_converted_and_custom_fields():
    ops = g.generate(g.load_spec(g.DEFAULT_SPEC))
    patch = _cases(ops, "leads_partial_update", "is_converted")
    assert patch["EP.text_false.false"]["expected"] == "accept" and patch["EP.text_false.false"]["effect"] == "no_conversion"
    assert patch["EP.form_text_false.false"]["encoding"] == "form"
    put = _cases(ops, "leads_update", "is_converted")
    assert put and all(x["effect"] == "no_conversion" for x in put.values())
    assert not _cases(ops, "leads_create", "is_converted")  # POST body has no is_converted
    for op in ("leads_create", "leads_partial_update", "leads_update"):
        assert _cases(ops, op, "custom_fields")["EP.wrong_type_integer"]["expected"] == "reject"
