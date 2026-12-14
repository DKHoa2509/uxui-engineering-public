"""Check `img-alt` (A11Y-005, Story 6.5): an intrinsic `<img>` without an `alt` prop, in HTML and in JSX/TSX.

It consumes the `element` facts of every Source adapter that emits them (HTML and JSX/TSX) and never reads a file; the
decision is `a11y_elements.img_alt`. `alt=""` (decorative image) is an `alt`. A component (`<Image />`) or an `<img>`
with a spread prop is not decided here: the component's root element is checked where it is defined, and the JSX
adapter counts the spread as unanalyzed, so its file is `CLASS_EXPRESSION_UNANALYZED` (the run is never `PASS`).
Story 6.5 moved the HTML finding `Missing image alt` here from `html-document`, message unchanged.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..a11y_elements import Verdict, img_alt
from ..facts import ELEMENT, Diagnostic, ElementFact, Fact
from .declaration import CheckContext, CheckDecl
from .element_issue import element_issue, jsx_file

IMG_ALT_CHECK_ID = "img-alt"
IMG_ALT_RULE_ID = "A11Y-005"
MISSING_ALT_MESSAGE = "Missing image alt"  # alpha.1 `html-document` message, kept verbatim (AD-25)


def img_alt_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                   ctx: CheckContext) -> list[dict[str, Any]]:
    jsx = jsx_file(ctx)
    return [element_issue(el, IMG_ALT_RULE_ID, IMG_ALT_CHECK_ID, MISSING_ALT_MESSAGE) for el in facts
            if isinstance(el, ElementFact) and img_alt(el.tag, el.attributes, jsx) is Verdict.ISSUE]


CHECK = CheckDecl(IMG_ALT_CHECK_ID, (IMG_ALT_RULE_ID,), frozenset({ELEMENT}), img_alt_issues)
