"""rules barrel: Rule parsing, the deterministic Rule index (AD-1, AD-15, AD-22; Story 1.2b), and the Task hint
keyword table with its one matcher `match_task_hint` (FR-26; Story 9.1); Story 9.2: `require_task_hint_match` refuses
a hint with no keyword match (`TASK_HINT_NO_MATCH`, `suggestions` from `suggest_task_hints`).

Import only from here (`from uxui_cli.rules import ...`). Functions take the Framework root (or the opened
Runtime) as a parameter; none locates it or reads `tools/common.py`.
"""
from __future__ import annotations

from .hint_suggest import MAX_TASK_HINT_SUGGESTIONS, SUGGESTIONS_FIELD, TASK_HINT_NO_MATCH, require_task_hint_match, suggest_task_hints
from .floor import (ACCESSIBILITY_RULE_PREFIX, SECURITY_RULE_PREFIX, floor_first, in_mandatory_floor,  # Story 5.5
                    mandatory_floor)
from .hint_text import HintWord, fold_diacritics, normalize_task_hint
from .indexer import FOLDERS, index, parse_rules
from .task_hints import (
    TASK_HINTS_FILE,
    TASK_HINTS_SCHEMA_VERSION,
    TaskHintMatch,
    TaskHintTable,
    load_task_hints,
    match_task_hint,
    parse_task_hints,
    task_hints_errors,
)

__all__ = [
    "ACCESSIBILITY_RULE_PREFIX",
    "SECURITY_RULE_PREFIX",
    "floor_first",
    "in_mandatory_floor",
    "mandatory_floor",
    "FOLDERS",
    "MAX_TASK_HINT_SUGGESTIONS",
    "SUGGESTIONS_FIELD",
    "HintWord",
    "TASK_HINTS_FILE",
    "TASK_HINTS_SCHEMA_VERSION",
    "TASK_HINT_NO_MATCH",
    "TaskHintMatch",
    "TaskHintTable",
    "fold_diacritics",
    "index",
    "load_task_hints",
    "match_task_hint",
    "normalize_task_hint",
    "parse_rules",
    "parse_task_hints",
    "require_task_hint_match",
    "suggest_task_hints",
    "task_hints_errors",
]
