"""Compact `uxui context` result by default, full Rule text on request (FR-27; AD-5, AD-23; Story 9.4).

alpha.1 `uxui context` returned the full text of every matched Rule (audit E2E-06, MV-09: 20-26 KB with a Task hint,
and `evidence` held one value on every Rule). The default result now keeps every Envelope field of alpha.1 at its
place and only shortens each entry of `rules` to `SUMMARY_FIELDS` (ID, level, title: MV-09's fix); the free-text and
list fields stay out. A free-text value shared by every Rule of a result with at least two Rules goes once into
`rulesCommon` (and out of every entry, `title` included). `ContextRequest.full` (`uxui context --full`, MCP
`full`) returns the alpha.1 entries unchanged. The full text of one Rule comes from `uxui rules --id <ID>` / MCP `uxui_rules` `ruleId` (same `RulesRequest`).
"""
from __future__ import annotations

from typing import Any

RULES_FIELD = "rules"
# Free-text fields of a Rule entry of `rule-index.json` (the other fields are IDs, enums or lists of codes).
RULE_TEXT_FIELDS: tuple[str, ...] = ("title", "requirement", "verify", "passWhen", "evidence")
# Fields a summary entry keeps: the title names the Rule for the agent next to its ID and level. Every other field
# (free text, `file`, `method`, `profiles`, `platforms`, `wcag`) is left out: with them the largest result for a
# Skill default hint or a labeled question of Story 9.3 measured 9 955 bytes, over the 8 KB budget (AC 1).
SUMMARY_FIELDS: tuple[str, ...] = ("id", "level", "title")
# A value is "shared" only when at least this many Rules carry it (one Rule shares nothing).
MIN_RULES_TO_SHARE = 2
# Added result fields (AD-5: only added, no alpha.1 field moves).
RULE_DETAIL_FIELD = "ruleDetail"
RULES_COMMON_FIELD = "rulesCommon"
FULL_RULE_LOOKUP_FIELD = "fullRuleLookup"
DETAIL_SUMMARY, DETAIL_FULL = "summary", "full"
# Where an agent reads what the summary leaves out; names the CLI flags and MCP arguments of the request types.
FULL_RULE_LOOKUP: dict[str, str] = {
    "rule": "uxui rules --id <ID> --json | MCP uxui_rules {\"ruleId\": \"<ID>\"}",
    "allRules": "uxui context --full --json | MCP uxui_context {\"full\": true}",
}


def shared_text(rules: list[dict[str, Any]]) -> dict[str, Any]:
    """Free-text fields every Rule of `rules` carries with one same value (empty below `MIN_RULES_TO_SHARE`)."""
    if len(rules) < MIN_RULES_TO_SHARE:
        return {}
    shared: dict[str, Any] = {}
    for name in RULE_TEXT_FIELDS:
        if all(name in r for r in rules) and all(r[name] == rules[0][name] for r in rules):
            shared[name] = rules[0][name]
    return shared


def summary_entry(rule: dict[str, Any], shared: dict[str, Any]) -> dict[str, Any]:
    """`rule` cut to `SUMMARY_FIELDS`, without the fields `shared` carries."""
    return {k: rule[k] for k in SUMMARY_FIELDS if k in rule and k not in shared}


def shape_rules(result: dict[str, Any], *, full: bool) -> dict[str, Any]:
    """`result` of `resolve_context` as returned: full Rule entries (`full`) or the summary (default)."""
    if full:
        return {**result, RULE_DETAIL_FIELD: DETAIL_FULL}
    rules: list[dict[str, Any]] = result[RULES_FIELD]
    shared = shared_text(rules)
    return {**result, RULES_FIELD: [summary_entry(r, shared) for r in rules], RULE_DETAIL_FIELD: DETAIL_SUMMARY,
            RULES_COMMON_FIELD: shared, FULL_RULE_LOOKUP_FIELD: dict(FULL_RULE_LOOKUP)}
