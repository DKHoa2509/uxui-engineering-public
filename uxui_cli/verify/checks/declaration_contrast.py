"""Check `declaration-contrast` (A11Y-001, Story 7.3b; FR-57): the `color` and `background-color` declarations of one
CSS rule, their alpha composited, on the token values of its App scope (`contrast_use`).

It reads the `declaration` facts of the CSS and JSX adapters (and `element` facts: whose `style` a declaration is in)
and never a file; a declaration with a raw
value is not its (`FND-001` reports it). The colors come from `CheckContext.contrast`, so it runs in every App scope.

Audit 2026-12-22 item 24: a rule is checked only in the themes its selector applies in (`[data-theme="dark"] .a`: the dark
one); a rule of a disabled component (`:disabled`, `[disabled]`, `[aria-disabled="true"]`) is not checked, as WCAG 1.4.3
exempts inactive components. Item 23: text on a `background-image` is not evaluated, never passed.

Rule A11Y-001 (WCAG 1.4.3 contrast, minimum): text has enough contrast with the background it is drawn on.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..adapters import CSS_ADAPTER, JSX_ADAPTER
from ..facts import DECLARATION, ELEMENT, Diagnostic, Fact
from .contrast_ancestors import element_backgrounds, rule_backgrounds
from .contrast_use import CONTRAST_RULE_ID, contrast_issues, rule_places
from .declaration import CheckContext, CheckDecl

DECLARATION_CONTRAST_CHECK_ID = "declaration-contrast"


def declaration_contrast_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic], ctx: CheckContext
                                ) -> list[dict[str, Any]]:
    return contrast_issues(DECLARATION_CONTRAST_CHECK_ID, rule_backgrounds(element_backgrounds(
        rule_places(facts), facts, False), facts), ctx.contrast)


CHECK = CheckDecl(DECLARATION_CONTRAST_CHECK_ID, (CONTRAST_RULE_ID,), frozenset({DECLARATION, ELEMENT}),
                  declaration_contrast_issues, adapters=frozenset({CSS_ADAPTER, JSX_ADAPTER}))
