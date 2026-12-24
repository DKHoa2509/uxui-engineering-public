"""Check `hover-action` (A11Y-002; feedback on alpha.10, point 6): an action shown only under the mouse pointer.

A finger has no hover and a keyboard has no pointer: such a button is not there for them. The decision is
`../hover_reveal.py`; this Check reports the parts that are or hold a control, `consistencySignals.hoverOnlyParts` the
others.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..facts import CLASS_TOKEN, DECLARATION, ELEMENT, Diagnostic, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..hover_reveal import reveals
from .declaration import CheckContext, CheckDecl

HOVER_ACTION_CHECK_ID = "hover-action"
HOVER_ACTION_RULE_ID = "A11Y-002"
_NEITHER = "Action shown only on hover: show it on :focus-within too, and always where there is no hover"
_NO_FOCUS = "Action shown only on hover: show it on :focus-within or :focus-visible too"
_NO_TOUCH = "Action hidden on touch screens: hide it only in @media (hover: hover)"


def hover_action_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                        ctx: CheckContext) -> list[dict[str, Any]]:
    return [{"file": r.fact.file, "line": r.fact.line, "column": r.fact.column, "ruleId": HOVER_ACTION_RULE_ID,
             "message": _NO_TOUCH if r.focus else (_NO_FOCUS if r.touch else _NEITHER),
             CHECK_ID_FIELD: HOVER_ACTION_CHECK_ID, SNIPPET_FIELD: r.fact.snippet}
            for r in reveals(facts) if r.action]


CHECK = CheckDecl(HOVER_ACTION_CHECK_ID, (HOVER_ACTION_RULE_ID,), frozenset({DECLARATION, ELEMENT, CLASS_TOKEN}),
                  hover_action_issues, resolves_classes=False)
