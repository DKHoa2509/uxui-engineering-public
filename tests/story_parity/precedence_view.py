"""Story 5.5 (FR-54): the `uxui context` policy order changes the parity tests set aside.

`policyPrecedence` went from alpha.1's 5 items to 3 tiers (mandatory floor -> Project rules -> other Framework
Rules); `rules` and the `applicableRulesSummary` ID lists list the floor first; `projectRules` and
`mandatoryFloorRuleCount` are added. `precedence_view` asserts the new values on the post side and drops the added
fields; on the pre side it reorders the Rules floor first (`rules.floor_first` on the pre side's full entries) and
rebuilds the summary ID lists from that order. `policyPrecedence` becomes one token on both sides; every other value
is still compared (the Rules and their count included). Rule `EXC-001` states the new order: its `requirement`
becomes one token on both sides (the post side must name the Project rules tier).
"""
from __future__ import annotations

from typing import Any

from uxui_cli.rules import floor_first, in_mandatory_floor

PRECEDENCE_KEY = "policyPrecedence"
PRECEDENCE_TOKEN = "<POLICY_PRECEDENCE>"
PROJECT_RULES_KEY = "projectRules"
FLOOR_COUNT_KEY = "mandatoryFloorRuleCount"
SUMMARY_KEY = "applicableRulesSummary"
LEVEL_LISTS = (("MUST", "mustIds"), ("SHOULD", "shouldIds"), ("MAY", "mayIds"))
TIER_COUNT = 3  # floor, Project rules, other Framework Rules
ORDER_RULE_ID = "EXC-001"
ORDER_RULE_TOKEN = "<EXC-001_REQUIREMENT>"
PROJECT_TIER_TEXT = "Luật dự án"


def _context_post(env: dict[str, Any]) -> dict[str, Any]:
    out = {k: (precedence_view(v, after=True) if k == "rules" else v) for k, v in env.items()}
    assert len(out[PRECEDENCE_KEY]) == TIER_COUNT, out[PRECEDENCE_KEY]
    assert out.pop(PROJECT_RULES_KEY) == []  # the Reference consumers declare no Project rules
    count = out.pop(FLOOR_COUNT_KEY)
    rules = out.get("rules")
    if isinstance(rules, list) and rules and "wcag" in rules[0]:
        flags = [in_mandatory_floor(r) for r in rules]
        assert flags == [True] * count + [False] * (len(rules) - count), rules
    out[PRECEDENCE_KEY] = PRECEDENCE_TOKEN
    return out


def _context_pre(env: dict[str, Any]) -> dict[str, Any]:
    out = {k: (precedence_view(v, after=False) if k == "rules" else v) for k, v in env.items()}
    out[PRECEDENCE_KEY] = PRECEDENCE_TOKEN
    rules = out.get("rules")
    if isinstance(rules, list) and all(isinstance(r, dict) and "id" in r for r in rules):
        ranked = [dict(r) for r in floor_first(rules)]
        out["rules"] = ranked
        if isinstance(out.get(SUMMARY_KEY), dict):
            summary = dict(out[SUMMARY_KEY])
            for level, key in LEVEL_LISTS:
                summary[key] = [r["id"] for r in ranked if r.get("level") == level]
            out[SUMMARY_KEY] = summary
    return out


def precedence_view(value: Any, *, after: bool) -> Any:
    """Every `context` result inside `value` with the Story 5.5 changes set aside (see the module text)."""
    if isinstance(value, dict):
        if value.get("id") == ORDER_RULE_ID and "requirement" in value:
            assert not after or PROJECT_TIER_TEXT in value["requirement"], value
            return {**value, "requirement": ORDER_RULE_TOKEN}
        if PRECEDENCE_KEY in value:
            return _context_post(value) if after else _context_pre(value)
        return {k: precedence_view(v, after=after) for k, v in value.items()}
    if isinstance(value, list):
        return [precedence_view(v, after=after) for v in value]
    return value
