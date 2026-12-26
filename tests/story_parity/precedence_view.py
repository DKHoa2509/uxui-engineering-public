"""Story 5.5 (FR-54): the `uxui context` policy order, asserted then set aside.

`policyPrecedence` has 3 tiers (mandatory floor -> Project rules -> other Framework Rules), `rules` list the floor
first, `projectRules` and `mandatoryFloorRuleCount` are present, and Rule `EXC-001` names the Project rules tier.
"""
from __future__ import annotations

from typing import Any

from uxui_cli.rules import in_mandatory_floor

PRECEDENCE_KEY = "policyPrecedence"
PROJECT_RULES_KEY = "projectRules"
FLOOR_COUNT_KEY = "mandatoryFloorRuleCount"
TIER_COUNT = 3  # floor, Project rules, other Framework Rules
ORDER_RULE_ID = "EXC-001"
PROJECT_TIER_TEXT = "Luật dự án"


def _context(env: dict[str, Any]) -> dict[str, Any]:
    out = {k: (precedence_view(v) if k == "rules" else v) for k, v in env.items()}
    assert len(out.pop(PRECEDENCE_KEY)) == TIER_COUNT, env[PRECEDENCE_KEY]
    assert out.pop(PROJECT_RULES_KEY) == []  # the Reference consumers declare no Project rules
    count = out.pop(FLOOR_COUNT_KEY)
    rules = out.get("rules")
    if isinstance(rules, list) and rules and "wcag" in rules[0]:
        flags = [in_mandatory_floor(r) for r in rules]
        assert flags == [True] * count + [False] * (len(rules) - count), rules
    return out


def precedence_view(value: Any) -> Any:
    """Every `context` result inside `value` with the Story 5.5 fields asserted and dropped (see the module text)."""
    if isinstance(value, dict):
        if value.get("id") == ORDER_RULE_ID and "requirement" in value:
            assert PROJECT_TIER_TEXT in value["requirement"], value
        if PRECEDENCE_KEY in value:
            return _context(value)
        return {k: precedence_view(v) for k, v in value.items()}
    if isinstance(value, list):
        return [precedence_view(v) for v in value]
    return value
