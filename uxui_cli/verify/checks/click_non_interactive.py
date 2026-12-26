"""Check `click-non-interactive` (A11Y-005, Story 6.5): a click handler on an element a keyboard or an assistive
technology cannot operate, in HTML and in JSX/TSX.

It consumes the `element` facts of every Source adapter that emits them and never reads a file; the decision is
`a11y_elements.click_access`. No Issue on a native control (`<button>`, `<a href>`, ...) or on an element with an
interactive `role`, `tabIndex` of 0 or more and a key handler; none either where the file shows another way for the keyboard
to the same action (`ElementFact.keyboard`, `click_paths.py`). Not decided here: components (`<Card onClick>`; their
root element is checked where they are defined), elements with a spread prop, and elements whose `role`, `tabIndex` or
`input` `type` is an expression that decides it. The JSX adapter counts each spread and each such value as
unanalyzed, so their file is `CLASS_EXPRESSION_UNANALYZED` and the run is never `PASS`.

Rule A11Y-005 (semantics, WCAG 4.1.2 name, role, value): the element exposes no interactive role for the action it has.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..a11y_elements import Verdict, click_access
from ..facts import ELEMENT, Diagnostic, ElementFact, Fact
from .declaration import CheckContext, CheckDecl
from .element_issue import element_issue, jsx_file

CLICK_CHECK_ID = "click-non-interactive"
CLICK_RULE_ID = "A11Y-005"
CLICK_MESSAGE = ("Click handler on non-interactive element <{tag}>: use a native control (button, a href) or give it "
                 "an interactive role, tabIndex 0 and a key handler")


def click_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic], ctx: CheckContext) -> list[dict[str, Any]]:
    jsx = jsx_file(ctx)
    return [element_issue(el, CLICK_RULE_ID, CLICK_CHECK_ID, CLICK_MESSAGE.format(tag=el.tag)) for el in facts
            if isinstance(el, ElementFact) and el.keyboard is None and click_access(el.tag, el.attributes, jsx)[0] is Verdict.ISSUE]


CHECK = CheckDecl(CLICK_CHECK_ID, (CLICK_RULE_ID,), frozenset({ELEMENT}), click_issues)
