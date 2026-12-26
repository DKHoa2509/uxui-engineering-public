"""Story 9.1 (FR-26): what a `uxui context` / `uxui rules` answer to a Task hint must hold."""
from __future__ import annotations

from typing import Any

from uxui_cli.frameworkdata import open_bundled_runtime
from uxui_cli.rules import load_task_hints, match_task_hint


def check_hint_report(env: dict[str, Any], task: str | None) -> None:
    """The alpha.8 fields: matched keywords exactly for a hint, and only IDs the profile filter left out."""
    assert bool(env.get("matchedKeywords")) is bool(task), env
    assert not set(env.get("taskRulesInOtherProfiles") or ()) & {r["id"] for r in env["rules"]}, env


def check_task_selection(env: dict[str, Any], task: str) -> None:
    """The Rules returned for `task` are non-empty and each is selected by the `rules` matcher."""
    hint = match_task_hint(task, load_task_hints(open_bundled_runtime()))
    ids = [r["id"] for r in env["rules"]]
    assert ids and all(hint.selects(i) for i in ids), (task, ids)
