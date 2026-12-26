"""Check `control-name` (A11Y-005; feedback on alpha.10, point 5): a `button` or `a[href]` that certainly has no name.

It reads the `element` facts of HTML and JSX/TSX: the element's own attributes and `content`, what its adapter found
inside (`../control_names.py`, the one decision). A component or an expression inside may render a name: no Issue, but a
button holding only components is listed for review (`consistencySignals.controlNamesToReview`), and so is an empty one that
is `hidden` or in a `<template>` as written. A `<label>` around the element, or one of the file naming its `id`, is a name.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..a11y_elements import Verdict
from ..control_names import control_name, not_shown
from ..facts import ELEMENT, Diagnostic, ElementFact, Fact
from .declaration import CheckContext, CheckDecl
from .element_issue import element_issue, jsx_file

CONTROL_NAME_CHECK_ID = "control-name"
CONTROL_NAME_RULE_ID = "A11Y-005"
CONTROL_NAME_MESSAGE = "Button or link without an accessible name (text, aria-label, or an image alt inside)"
_LABEL = "label"
_LABEL_FOR = frozenset({"for", "htmlFor"})


def _in_label(el: ElementFact, by_id: Mapping[int, ElementFact]) -> bool:
    parent = el.parent_id
    while parent is not None and parent in by_id:
        if by_id[parent].tag == _LABEL:
            return True
        parent = by_id[parent].parent_id
    return False


def control_name_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                        ctx: CheckContext) -> list[dict[str, Any]]:
    jsx = jsx_file(ctx)
    elements = [f for f in facts if isinstance(f, ElementFact)]
    unnamed = [el for el in elements if control_name(el.tag, el.attributes, el.content, jsx) is Verdict.ISSUE]
    if not unnamed:
        return []
    by_id = {el.element_id: el for el in elements}
    labelled = {v for el in elements if el.tag == _LABEL for k, v in el.attributes if k in _LABEL_FOR and v}
    return [element_issue(el, CONTROL_NAME_RULE_ID, CONTROL_NAME_CHECK_ID, CONTROL_NAME_MESSAGE) for el in unnamed
            if dict(el.attributes).get("id") not in labelled and not _in_label(el, by_id) and not not_shown(el, by_id, jsx)]


CHECK = CheckDecl(CONTROL_NAME_CHECK_ID, (CONTROL_NAME_RULE_ID,), frozenset({ELEMENT}), control_name_issues)
