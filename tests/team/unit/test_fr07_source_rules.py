"""FR-07: ``leads.source_rules.check_source`` (source_rules.py:45-64).

Conditions (in evaluation order):
  L  legacy_phone
  AL value is a legacy alias (only evaluated when L)
  K  stored truthy AND stored not in picker_keys AND value in (None, "", "other")
     (only evaluated when L)
  B  value in (None, "")
  S  value == stored
  O  org is None
  V  value not in source_keys(org)

Decision table (one row per test, ``Sxx`` ids):
  row  L  AL K  B  S  O  V   result
  S01  F  -  -  T  -  -  -   value (None)
  S02  F  -  -  T  -  -  -   value ("")
  S03  F  -  -  F  T  -  -   value (stored, even if retired / not a key)
  S04  F  -  -  F  F  T  -   ValueError (no org to check against)
  S05  F  -  -  F  F  F  T   ValueError (unknown key)
  S06  F  -  -  F  F  F  F   value (active key)
  S07  T  T  F  F  F  F  F   alias mapped ("CALL" -> "call")
  S08  T  T  F  T  -  -  -   alias "NONE" -> ""  (blank)
  S09  T  F  T  -  -  -  -   stored kept (old build sends "other" for a newer key)
  S10  T  F  T  -  -  -  -   stored kept (old build sends blank)
  S11  T  F  F  -  -  -  -   stored IS a picker key: "other" really means other
  S12  T  F  F  -  -  -  -   no stored value: blank passes as blank
  S13  T  T  F  F  F  F  T   alias "compaign" -> "campaign" (+K false: no stored)
  S14  T  F  F  F  F  F  T   legacy build sends an unknown key -> ValueError
  S15  F  -  -  F  F  F  F   retired key on create is refused (active only)
"""

import pytest

from leads.models import LeadSource
from leads.source_rules import (
    DEAL_PICKER_KEYS,
    LEAD_PICKER_KEYS,
    LEGACY_PHONE_ALIASES,
    NOT_A_SOURCE,
    check_source,
)
from leads.sources import org_sources

pytestmark = [pytest.mark.django_db, pytest.mark.unit, pytest.mark.req("FR-07")]


@pytest.fixture
def sourced_org(org):
    org_sources(org)  # save the 15 defaults
    LeadSource.objects.filter(org=org, key="walk-in").update(is_active=False)
    return org


OK_ROWS = [
    ("S01", None, None, False, None),
    ("S02", "", None, False, ""),
    ("S03", "retired-or-unknown", "retired-or-unknown", False, "retired-or-unknown"),
    ("S06", "referral", None, False, "referral"),
    ("S07", "CALL", None, True, "call"),
    ("S08", "NONE", None, True, ""),
    ("S09", "other", "referral", True, "referral"),
    ("S10", "", "referral", True, "referral"),
    ("S11", "other", "call", True, "other"),
    ("S12", "", None, True, ""),
    ("S13", "compaign", None, True, "campaign"),
]


@pytest.mark.technique("DT")
@pytest.mark.parametrize("row,value,stored,legacy,expected", OK_ROWS, ids=[r[0] for r in OK_ROWS])
def test_check_source_accepts(row, value, stored, legacy, expected, sourced_org):
    assert check_source(value, sourced_org, stored, legacy) == expected


ERR_ROWS = [
    ("S04", "call", None, False, True),
    ("S05", "nonsense", None, False, False),
    ("S14", "made-up", None, True, False),
    ("S15", "walk-in", None, False, False),
]


@pytest.mark.technique("DT")
@pytest.mark.parametrize("row,value,stored,legacy,org_none", ERR_ROWS, ids=[r[0] for r in ERR_ROWS])
def test_check_source_refuses(row, value, stored, legacy, org_none, sourced_org):
    with pytest.raises(ValueError) as exc:
        check_source(value, None if org_none else sourced_org, stored, legacy)
    assert str(exc.value) == NOT_A_SOURCE == "Choose one of your lead sources."


@pytest.mark.technique("EP")
def test_deal_picker_keys_extend_lead_keys(sourced_org):
    """``campaign`` is a picker key for deals, so an old deal build sending
    "other" over a stored "campaign" really means other (no keep)."""
    assert DEAL_PICKER_KEYS == LEAD_PICKER_KEYS | {"campaign"}
    assert check_source("other", sourced_org, "campaign", True, DEAL_PICKER_KEYS) == "other"
    assert check_source("other", sourced_org, "campaign", True, LEAD_PICKER_KEYS) == "campaign"


@pytest.mark.technique("EP")
@pytest.mark.parametrize("alias", sorted(LEGACY_PHONE_ALIASES), ids=lambda a: f"alias-{a}")
def test_every_legacy_alias_maps_to_an_active_key_or_blank(alias, sourced_org):
    assert check_source(alias, sourced_org, None, True) == LEGACY_PHONE_ALIASES[alias]
