"""Policy order of `uxui context`: mandatory floor -> Project rules -> other Framework Rules (Story 5.5; FR-54; AD-9).

`policyPrecedence` (alpha.1 field, same name and type) names the three tiers in order; Rule `EXC-001` of the rulebook
states the same order (`tests/test_context_project_rules.py` compares them). The `rules` of the result list the floor
first (`rules.floor_first`, the floor computed from the Runtime's Rule index), then every other Framework Rule;
`mandatoryFloorRuleCount` says how many leading entries are the floor. `projectRules` lists the config's Project rules
(tier 2) by `path`, `section` and `summary` only: no file content is read or copied. Project rules never change a
verify result (verify does not read them). Pure.
"""
from __future__ import annotations

from typing import Any, Mapping

from ..rules import floor_first, in_mandatory_floor

POLICY_PRECEDENCE_FIELD = "policyPrecedence"
PROJECT_RULES_FIELD = "projectRules"
FLOOR_COUNT_FIELD = "mandatoryFloorRuleCount"
PROJECT_RULE_KEYS = ("path", "section", "summary")
# The three tiers, in order (tier 1 keeps alpha.1's Host, OS, law and security items).
FLOOR_TIER = ("1. Mandatory floor (never waived): Host trust policy, OS permissions, law & security policy; Rules "
              "SEC-*, every A11Y-* Rule and every Rule with a WCAG mapping")
PROJECT_TIER = "2. Project rules (design.config.json projectRules, listed in projectRules)"
FRAMEWORK_TIER = ("3. Other Framework Rules: Core MUST, then Profile & Pattern MUST in scope, then SHOULD defaults "
                  "and MAY optional capabilities")
POLICY_PRECEDENCE: tuple[str, ...] = (FLOOR_TIER, PROJECT_TIER, FRAMEWORK_TIER)


def project_rules(loaded: Mapping[str, Any] | None) -> list[dict[str, str]]:
    """`projectRules` of a loaded config: `{path, section, summary}` per item, in config order ([] without any)."""
    items = (loaded or {}).get(PROJECT_RULES_FIELD) or []
    return [{k: str(item[k]) for k in PROJECT_RULE_KEYS} for item in items if isinstance(item, Mapping)]


def ranked_rules(rules: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """(`rules` floor first, number of floor Rules)."""
    ranked = [dict(r) for r in floor_first(rules)]
    return ranked, sum(1 for r in ranked if in_mandatory_floor(r))
