"""Unknown Task hints are refused with suggestions (FR-26; AD-5, AD-15; Story 9.2).

A Task hint that matches no keyword of the table (`match_task_hint` returns no keyword) is an input error:
`TASK_HINT_NO_MATCH` (run level, `ERROR`, exit 2 from the `kernel` enum). The error carries `suggestions`:
keywords of the same table, closest first to the hint after normalization, at most
`MAX_TASK_HINT_SUGGESTIONS`. A blank hint never reaches this module (no Task hint, no filter).
"""
from __future__ import annotations

from difflib import SequenceMatcher

from ..kernel import InvalidError
from .hint_text import HintWord, normalize_task_hint
from .task_hints import HintKeyword, TaskHintMatch, TaskHintTable, match_task_hint

TASK_HINT_NO_MATCH = "TASK_HINT_NO_MATCH"
# Envelope field (CLI error Envelope and MCP `isError` payload) listing the suggested keywords.
SUGGESTIONS_FIELD = "suggestions"
# Story 9.2 AC: at most ten suggestions, enough to show the nearby groups without listing the whole table.
MAX_TASK_HINT_SUGGESTIONS = 10
WORD_SEPARATOR = " "


def _folded(words: tuple[HintWord, ...]) -> str:
    """Normalized text without diacritics: an unaccented hint is as close to `bảng` as an accented one."""
    return WORD_SEPARATOR.join(w.folded for w in words)


def _closeness(hint: str, keyword: HintKeyword) -> tuple[float, str, str]:
    """Sort key: higher similarity ratio first, then normalized keyword text, then the keyword as written."""
    text = _folded(keyword.words)
    return (-SequenceMatcher(None, hint, text).ratio(), text, keyword.text)


def suggest_task_hints(task: str, table: TaskHintTable, limit: int = MAX_TASK_HINT_SUGGESTIONS) -> list[str]:
    """Keywords of `table` (as written), closest to `task` after normalization first, at most `limit`."""
    hint = _folded(normalize_task_hint(task))
    ranked = sorted((kw for kw in table.keywords if kw.words), key=lambda kw: _closeness(hint, kw))
    return list(dict.fromkeys(kw.text for kw in ranked))[:limit]


def require_task_hint_match(task: str, table: TaskHintTable) -> TaskHintMatch:
    """`match_task_hint(task, table)`; no keyword matched → `InvalidError` `TASK_HINT_NO_MATCH` with suggestions."""
    hit = match_task_hint(task, table)
    if hit.keywords:
        return hit
    suggestions = suggest_task_hints(task, table)
    raise InvalidError(
        f"Task hint {task!r} matches no keyword of the Task hint table; try one of: {', '.join(suggestions)}",
        reason_code=TASK_HINT_NO_MATCH,
        fields={SUGGESTIONS_FIELD: suggestions},
    )
