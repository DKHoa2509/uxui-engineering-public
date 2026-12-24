"""Check `class-contrast` (A11Y-001, Story 7.3b; FR-57): the text color class and the background color class of one
element, opacity modifiers composited, on the token values of its App scope (`contrast_use`).

It reads the `class_token` facts of every Source adapter that emits them (and the elements and their `style`: the
background behind a text color, `contrast_ancestors`) and never a file; the colors come from
`CheckContext.contrast` (bridged repo tokens or Framework `--ds-*` roles), so it runs in every App scope.

Rule A11Y-001 (WCAG 1.4.3 contrast, minimum): text has enough contrast with the background it is drawn on.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..facts import CLASS_TOKEN, DECLARATION, ELEMENT, Diagnostic, Fact
from .contrast_ancestors import element_backgrounds
from .contrast_use import CONTRAST_RULE_ID, class_places, contrast_issues
from .declaration import CheckContext, CheckDecl

CLASS_CONTRAST_CHECK_ID = "class-contrast"


def class_contrast_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic], ctx: CheckContext
                          ) -> list[dict[str, Any]]:
    return contrast_issues(CLASS_CONTRAST_CHECK_ID, element_backgrounds(class_places(facts), facts, True),
                           ctx.contrast)


CHECK = CheckDecl(CLASS_CONTRAST_CHECK_ID, (CONTRAST_RULE_ID,), frozenset({CLASS_TOKEN, ELEMENT, DECLARATION}),
                  class_contrast_issues)
