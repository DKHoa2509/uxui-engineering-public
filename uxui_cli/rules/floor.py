"""The mandatory floor of the Rule index (Story 5.5; FR-54; AD-15, AD-22).

Policy order of `uxui context` and of Rule `EXC-001`: the mandatory floor (law and Host policy, then the Rules below)
-> Project rules (`projectRules` of the config) -> every other Framework Rule. The Rules of the floor are computed from
the Rule index of the opened Runtime, never from a written list of Rule IDs: every security Rule (`SEC-*`), every
accessibility Rule (`A11Y-*`, even one with an empty `wcag` such as `A11Y-010`) and every Rule with a non-empty `wcag`
mapping (such as `AUT-001`, `MED-002`, `RSP-001`). Pure.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

# Rule ID group prefixes of the floor (Rule groups of `core/security.md` and `core/accessibility.md`).
SECURITY_RULE_PREFIX = "SEC-"
ACCESSIBILITY_RULE_PREFIX = "A11Y-"
_FLOOR_PREFIXES = (SECURITY_RULE_PREFIX, ACCESSIBILITY_RULE_PREFIX)


def in_mandatory_floor(rule: Mapping[str, Any]) -> bool:
    """Whether one Rule entry of the Rule index belongs to the mandatory floor."""
    return str(rule.get("id", "")).upper().startswith(_FLOOR_PREFIXES) or bool(rule.get("wcag"))


def mandatory_floor(rule_index: Mapping[str, Any]) -> frozenset[str]:
    """IDs of the Rules of the mandatory floor in a Rule index (`rule-index.json` content)."""
    return frozenset(str(r["id"]) for r in rule_index.get("rules", []) if in_mandatory_floor(r))


def floor_first(rules: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """`rules` with the floor first, then the other Rules; each part keeps its order (stable)."""
    items = list(rules)
    return [r for r in items if in_mandatory_floor(r)] + [r for r in items if not in_mandatory_floor(r)]
