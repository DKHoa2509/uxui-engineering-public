"""Check `viewport-height` (RSP-003; feedback on alpha.10, point 3): a height of `100vh` that nothing corrects.

On a phone `100vh` is the height with the browser bars away: while they show, the bottom of the block is under them.
`100dvh` or `100svh` fits; `100vh` may stand right before one of them, as the fallback of an old browser. So an Issue is
a height declaration using `100vh` when the value that wins in its block does not use `dvh` or `svh`, unless the same
selector sets that property with them in an `@supports` block. A block that applies only with a mouse (`(hover: hover)`,
`(pointer: fine)`) or in print is left alone. A `style` object is one block per element. Tailwind: `h-screen`,
`min-h-screen`, `max-h-screen` are `100vh`; a class of the same element with `dvh` or `svh` corrects them.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from typing import Any

from ..facts import CLASS_TOKEN, DECLARATION, ELEMENT, ClassTokenFact, DeclarationFact, Diagnostic, ElementFact, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from .declaration import CheckContext, CheckDecl

VIEWPORT_HEIGHT_CHECK_ID = "viewport-height"
VIEWPORT_HEIGHT_RULE_ID = "RSP-003"
VIEWPORT_HEIGHT_MESSAGE = ("100vh is taller than the visible screen of a phone; use 100dvh or 100svh, "
                           "with 100vh only as the fallback right before it")
_HEIGHTS = frozenset({"height", "min-height", "max-height", "block-size", "min-block-size", "max-block-size"})
_FULL_VH = re.compile(r"(?<![\d.])100(?:\.0+)?vh\b", re.IGNORECASE)
_DYNAMIC = re.compile(r"\d(?:dvh|svh|dvb|svb)\b", re.IGNORECASE)
_NOT_TOUCH = re.compile(r"\((?:any-)?(?:hover\s*:\s*hover|pointer\s*:\s*fine)\)|\bprint\b", re.IGNORECASE)
_SUPPORTS = "@supports"
_CLASS_SIDES = {"h": "height", "min-h": "min-height", "max-h": "max-height"}
_SCREEN_CLASS = re.compile(r"^!?(?:h|min-h|max-h)-screen!?$")
_DYNAMIC_CLASS = re.compile(r"^!?(?:h|min-h|max-h)-(?:dvh|svh)!?$")

_Block = tuple[int, tuple[str, ...], str]  # element (0 for a CSS rule), context, property


def _issue(fact: Fact, prop: str, value: str) -> dict[str, Any]:
    return {"file": fact.file, "line": fact.line, "column": fact.column, "property": prop, "value": value,
            "ruleId": VIEWPORT_HEIGHT_RULE_ID, "message": VIEWPORT_HEIGHT_MESSAGE,
            CHECK_ID_FIELD: VIEWPORT_HEIGHT_CHECK_ID, SNIPPET_FIELD: fact.snippet}


def _winner(decls: Sequence[DeclarationFact]) -> DeclarationFact:
    return next((d for d in reversed(decls) if d.important), decls[-1])


def _declared(facts: Sequence[Fact]) -> Iterable[dict[str, Any]]:
    blocks: dict[_Block, list[DeclarationFact]] = {}
    corrected: set[tuple[str, str]] = set()  # (selector, property) set with `dvh`/`svh` under `@supports`
    element = 0
    for f in facts:
        if isinstance(f, ElementFact):
            element = f.element_id
        elif isinstance(f, DeclarationFact) and f.property in _HEIGHTS:
            blocks.setdefault((0 if f.context else element, f.context, f.property), []).append(f)
            if f.context and _DYNAMIC.search(f.value) and any(c.startswith(_SUPPORTS) for c in f.context):
                corrected.add((f.context[-1], f.property))
    for (_, context, prop), decls in blocks.items():
        shown = _winner(decls)
        if not _FULL_VH.search(shown.value) or _DYNAMIC.search(shown.value):
            continue
        if any(c.startswith("@") and _NOT_TOUCH.search(c) for c in context):
            continue
        if not (context and (context[-1], prop) in corrected):
            yield _issue(shown, prop, shown.value)


def _classes(facts: Sequence[Fact]) -> Iterable[dict[str, Any]]:
    elements: dict[int, list[ClassTokenFact]] = {}
    for f in facts:
        if isinstance(f, ClassTokenFact) and f.element_id is not None and not f.variants:
            elements.setdefault(f.element_id, []).append(f)
    for group in elements.values():
        for f in group:
            side = f.raw.lstrip("!").rpartition("-")[0]
            prop = _CLASS_SIDES.get(side)
            if prop is None or not (_SCREEN_CLASS.match(f.raw) or any(_FULL_VH.search(v) and not _DYNAMIC.search(v)
                                                                      for _, v in f.declarations or ())):
                continue
            if not any(_DYNAMIC.search(o.raw) or _DYNAMIC_CLASS.match(o.raw) for o in group
                       if o.raw.lstrip("!").startswith(side + "-")):
                yield _issue(f, prop, f.raw)


def viewport_height_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                           ctx: CheckContext) -> list[dict[str, Any]]:
    return [*_declared(facts), *_classes(facts)]


CHECK = CheckDecl(VIEWPORT_HEIGHT_CHECK_ID, (VIEWPORT_HEIGHT_RULE_ID,), frozenset({DECLARATION, ELEMENT, CLASS_TOKEN}),
                  viewport_height_issues, resolves_classes=False)
