"""Story 9.1 (FR-26): Task hint selection masking for the pre-story vs this-checkout parity tests.

Story 9.1 replaced the alpha.1 substring matching with the keyword table of `rules`, so the Rules a `--task`
selects differ from every earlier commit on purpose. `mask_task_selection` checks the post side first (every
Rule it returns is selected by `rules.match_task_hint` for the Envelope's own `filters.task`, and it returns at
least one) and then puts `TASK_SELECTION_TOKEN` in place of the selection fields on both sides; every other field
is still compared. Envelopes without a Task hint keep their selection fields.
alpha.8 added two fields that say how the hint was read (`HINT_REPORT_KEYS`): checked, then taken off the post side.
"""
from __future__ import annotations

from typing import Any

from uxui_cli.frameworkdata import open_bundled_runtime
from uxui_cli.rules import load_task_hints, match_task_hint

TASK_SELECTION_TOKEN = "<TASK_HINT_SELECTION>"
# Fields of `uxui context` / `uxui rules` (CLI and MCP) whose value follows from the Rules the Task hint selected.
SELECTION_KEYS = frozenset({"rules", "applicableRulesSummary", "matchedCount", "excludedCount", "exclusionsSample",
                            "nextCursor"})
HINT_REPORT_KEYS = ("matchedKeywords", "taskRulesInOtherProfiles")


def without_hint_report(env: dict[str, Any], task: str | None) -> dict[str, Any]:
    """Post side without the alpha.8 fields: keywords exactly for a hint, IDs the profile filter left out."""
    keywords, others = (env.get(k) for k in HINT_REPORT_KEYS)
    assert bool(keywords) is bool(task), env
    assert not others or not set(others) & {r["id"] for r in env["rules"]}, env
    return {k: v for k, v in env.items() if k not in HINT_REPORT_KEYS}


def check_task_selection(env: dict[str, Any], task: str) -> None:
    """Post side: the Rules returned for `task` are non-empty and each is selected by the `rules` matcher."""
    hint = match_task_hint(task, load_task_hints(open_bundled_runtime()))
    ids = [r["id"] for r in env["rules"]]
    assert ids and all(hint.selects(i) for i in ids), (task, ids)


def mask_task_selection(env: dict[str, Any]) -> dict[str, Any]:
    """`env` with the Task hint selection fields replaced by one token (both sides)."""
    return {k: (TASK_SELECTION_TOKEN if k in SELECTION_KEYS else v) for k, v in env.items()}


def mask_context_env(env: Any, task: str | None, *, post: bool) -> Any:
    """Mask a `uxui context` / `uxui rules` Envelope run with `task` (`None`: unchanged)."""
    if not isinstance(env, dict):
        return env
    if post and "rules" in env:
        env = without_hint_report(env, task)
    if not task:
        return env
    if post:
        check_task_selection(env, task)
    return mask_task_selection(env)


def mask_session_tasks(before: dict[Any, Any], after: dict[Any, Any], calls: list[tuple[str, dict[str, Any]]],
                       first_id: int) -> None:
    """MCP replay: mask (in place) the result of every tool call with a `task` argument, call `i` having message id
    `first_id + i`; the post side is checked first (`tests/test_mcp_replay_parity.py`)."""
    for i, (_, args) in enumerate(calls):
        if args.get("task"):
            for side, post in ((before, False), (after, True)):
                content = side[first_id + i]["result"]["content"][0]["text"]
                content["parsedText"] = mask_context_env(content["parsedText"], args["task"], post=post)


__all__ = ["TASK_SELECTION_TOKEN", "check_task_selection", "mask_context_env", "mask_session_tasks",
           "mask_task_selection"]
