"""Rule lookup by profile, Task hint, level or ID (alpha.1 `uxui_cli/context.py`, moved in Story 4.1a).

Story 9.1 (FR-26; AD-15): the Task hint is matched by `rules.match_task_hint` against the keyword table of the
same Runtime (`rules.load_task_hints`); this module holds no keyword table and no string matching of its own.
Story 9.2: `rules.require_task_hint_match` refuses a hint with no keyword match (`TASK_HINT_NO_MATCH`, exit 2), so
`uxui context`, `uxui rules` and their MCP tools all refuse it.
An unknown `profile` or `rule_id` is `INVALID_ARGUMENTS` (exit 2) with `suggestions`. `profiles` (the config's, checked
by its schema) is not: a Runtime older than the config's Profile list may not know one of them.
"""
from __future__ import annotations

from difflib import get_close_matches
from typing import Any

from ..frameworkdata import RULE_INDEX_FILE, OpenedRuntime, open_bundled_runtime
from ..kernel import InvalidError
from ..rules import TASK_HINT_NO_MATCH, load_task_hints, require_task_hint_match, SUGGESTIONS_FIELD

__all__ = ["TASK_HINT_NO_MATCH", "query_rules"]  # the code is re-exported for `mcp` (which never imports `rules`)


MATCHED_KEYWORDS_FIELD = "matchedKeywords"  # keywords of the Task hint table found in `task`, as the table writes them
# Profile -> IDs of the Rules the Task hint selects that apply to that Profile only, not to the ones asked for.
HINTED_OTHER_PROFILES_FIELD = "taskRulesInOtherProfiles"
PROFILE_ALL = "all"  # `profiles` value of a Rule that applies to every Profile
# At most this many close names in an error: a hint for a typo, not the whole Rule list.
MAX_NAME_SUGGESTIONS = 5


def _by_profile(rules: list[dict[str, Any]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for r in rules:
        for p in r.get("profiles", []):
            out.setdefault(str(p), []).append(r["id"])
    return dict(sorted(out.items()))


def _unknown(what: str, value: str, known: list[str]) -> InvalidError:
    """`INVALID_ARGUMENTS` for a filter naming nothing in the Rule index: an empty result would read as "no Rule"."""
    by_key = {k.casefold(): k for k in known}
    close = [by_key[k] for k in get_close_matches(value.casefold(), by_key, n=MAX_NAME_SUGGESTIONS)]
    tail = f"; did you mean {', '.join(close)}?" if close else ""
    return InvalidError(f"Unknown {what} {value!r}{tail}", reason_code="INVALID_ARGUMENTS", fields={SUGGESTIONS_FIELD: close})


def _check_names(rules: list[dict[str, Any]], profile: str | None, rule_id: str | None) -> None:
    """`--profile` and `--id` must name a Profile and a Rule of the Runtime's own Rule index."""
    if rule_id and not any(r["id"].upper() == rule_id.upper() for r in rules):
        raise _unknown("Rule ID", rule_id, sorted(r["id"] for r in rules))
    if profile:
        known = sorted({p for r in rules for p in r.get("profiles", [])} | {PROFILE_ALL})
        if profile not in known:
            raise _unknown("Profile", profile, known)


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

    _check_names(rules, profile, rule_id)
    target_profiles: set[str] = set()
    if profile:
        target_profiles.add(profile)
    if profiles:
        target_profiles.update(profiles)

    matched: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    hinted_elsewhere: list[dict[str, Any]] = []  # Rules the Task hint selects and the Profile filter leaves out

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
                if hint is not None and hint.selects(r["id"]):
                    hinted_elsewhere.append(r)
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
        MATCHED_KEYWORDS_FIELD: list(hint.keywords) if hint is not None else [],
        HINTED_OTHER_PROFILES_FIELD: _by_profile(hinted_elsewhere),
    }
