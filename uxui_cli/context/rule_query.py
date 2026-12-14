"""Rule lookup by profile, Task hint, level or ID (alpha.1 `uxui_cli/context.py`, moved in Story 4.1a).

Story 9.1 (FR-26; AD-15): the Task hint is matched by `rules.match_task_hint` against the keyword table of the
same Runtime (`rules.load_task_hints`); this module holds no keyword table and no string matching of its own.
Story 9.2: `rules.require_task_hint_match` refuses a hint with no keyword match (`TASK_HINT_NO_MATCH`, exit 2), so
`uxui context`, `uxui rules` and their MCP tools all refuse it.
"""
from __future__ import annotations

from typing import Any

from ..frameworkdata import RULE_INDEX_FILE, OpenedRuntime, open_bundled_runtime
from ..kernel import InvalidError
from ..rules import TASK_HINT_NO_MATCH, load_task_hints, require_task_hint_match

__all__ = ["TASK_HINT_NO_MATCH", "query_rules"]  # the code is re-exported for `mcp` (which never imports `rules`)


def query_rules(
    *,
    runtime: OpenedRuntime | None = None,
    profile: str | None = None,
    profiles: list[str] | None = None,
    task: str | None = None,
    level: str | None = None,
    rule_id: str | None = None,
) -> dict[str, Any]:
    """Rules of `runtime` (verified bytes from `frameworkdata.open_runtime`; None: the CLI's own payload)."""
    if runtime is None:
        runtime = open_bundled_runtime()
    if not runtime.has(RULE_INDEX_FILE):
        raise InvalidError(f"Missing rule-index.json at {runtime.source / RULE_INDEX_FILE}", reason_code="MISSING_RULE_INDEX")
    idx = runtime.read_json(RULE_INDEX_FILE)
    rules = list(idx.get("rules", []))

    target_profiles: set[str] = set()
    if profile:
        target_profiles.add(profile)
    if profiles:
        target_profiles.update(profiles)

    matched: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []

    task_hint = (task or "").strip()
    # Story 9.2: a non-blank hint matching no keyword stops here (TASK_HINT_NO_MATCH + suggestions); blank: no filter.
    hint = require_task_hint_match(task_hint, load_task_hints(runtime)) if task_hint else None

    for r in rules:
        if rule_id and r["id"].upper() != rule_id.upper():
            continue
        if level and r["level"].upper() != level.upper():
            excluded.append({"id": r["id"], "reason": f"level!={level.upper()}"})
            continue
        if target_profiles:
            r_profs = set(r.get("profiles", []))
            if "all" not in r_profs and not (r_profs & target_profiles):
                excluded.append({"id": r["id"], "reason": f"profile not in {sorted(target_profiles)}"})
                continue
        if hint is not None and not hint.selects(r["id"]):
            excluded.append({"id": r["id"], "reason": f"task '{task_hint.lower()}' not matched"})
            continue
        matched.append(r)

    return {
        "version": idx.get("version"),
        "runtimeRoot": str(runtime.source),
        "filters": {
            "profiles": sorted(target_profiles),
            "task": task or None,
            "level": level.upper() if level else None,
            "ruleId": rule_id.upper() if rule_id else None,
        },
        "totalRules": len(rules),
        "matchedCount": len(matched),
        "excludedCount": len(excluded),
        "rules": matched,
        "exclusionsSample": excluded[:25],
    }
