"""CSS declarations of JS/TS source for the JSX/TSX Source adapter (Story 6.3, AD-11).

The adapter hands this module literal values only: a `style` object entry, a `fill`/`stroke`/`color` prop, a `style`
string, a CSS-in-JS template. Each becomes a `declaration` (or `custom_property`) fact exactly like the CSS adapter's,
with `valueTokens` parsed by `tinycss2` and placed at their position in the JS file, so the CSS Checks read them
unchanged. A bare number in a `style` object is pixels, as React reads it, except for React's unitless properties.
"""
from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterable
from typing import Any

import tinycss2

from ..facts import CUSTOM_PROPERTY, DECLARATION, CssValueToken, DeclarationFact, Fact
from ..snippet import snippet_text
from .css import CUSTOM_PROPERTY_PREFIX, declared_name, value_tokens
from .css_nesting import Scope
from .jsx_parse import COLUMN_BASE, LINE_BASE, Position

# Stands for one code point of a `${…}` substitution in a CSS-in-JS template, so the template keeps its positions.
# A private-use code point: a CSS ident character that no authored stylesheet holds. A declaration containing it is
# dynamic: no fact.
PLACEHOLDER = ""
# A bare number in a React `style` object is `<n>px` except for these properties (React's unitless list).
REACT_UNITLESS = frozenset({
    "animationIterationCount", "aspectRatio", "borderImageOutset", "borderImageSlice", "borderImageWidth", "boxFlex",
    "boxFlexGroup", "boxOrdinalGroup", "columnCount", "columns", "flex", "flexGrow", "flexPositive", "flexShrink",
    "flexNegative", "flexOrder", "gridArea", "gridRow", "gridRowEnd", "gridRowSpan", "gridRowStart", "gridColumn",
    "gridColumnEnd", "gridColumnSpan", "gridColumnStart", "fontWeight", "lineClamp", "lineHeight", "opacity", "order",
    "orphans", "scale", "tabSize", "widows", "zIndex", "zoom", "fillOpacity", "floodOpacity", "stopOpacity",
    "strokeDasharray", "strokeDashoffset", "strokeMiterlimit", "strokeOpacity", "strokeWidth",
})
PIXEL_UNIT = "px"
# React leaves 0 as `0`, so does this module.
_ZERO = 0
# Vendor prefixes written capitalised in a style object (`WebkitTransition` -> `-webkit-transition`; `ms` is lower).
_VENDOR = re.compile(r"^(Webkit|Moz|O|ms)(?=[A-Z])")
_UPPER = re.compile(r"[A-Z]")


def css_property(key: str) -> str:
    """The CSS property of a style-object key: camelCase -> kebab-case; custom properties and kebab keys as written."""
    if key.startswith(CUSTOM_PROPERTY_PREFIX):
        return key
    key = _VENDOR.sub(lambda m: "-" + m.group(1).lower(), key)
    return _UPPER.sub(lambda m: "-" + m.group(0).lower(), key).lower()


def number_value(key: str, number: str) -> str:
    """CSS value of a bare number in a React `style` object."""
    try:
        is_zero = float(number) == _ZERO
    except ValueError:
        return number  # hex, binary, bigint literal: kept as written
    if is_zero or key in REACT_UNITLESS or key.startswith(CUSTOM_PROPERTY_PREFIX):
        return number
    return number + PIXEL_UNIT


def _shift(token: CssValueToken, start: Position) -> CssValueToken:
    """A token parsed from a string that begins at `start` in the file, at its file position."""
    line, column = _shifted(token.line, token.column, start)
    return dataclasses.replace(token, line=line, column=column, children=tuple(_shift(c, start) for c in token.children))


def _shifted(line: int, column: int, start: Position) -> tuple[int, int]:
    if line == LINE_BASE:
        return start.line, start.column + column - COLUMN_BASE
    return start.line + line - LINE_BASE, column


def declaration(file: str, prop: str, value: str, at: Position, value_at: Position) -> DeclarationFact:
    """One declaration at `at` (the key or prop), its value parsed from text that begins at `value_at`."""
    value = value.strip()
    kind = CUSTOM_PROPERTY if prop.startswith(CUSTOM_PROPERTY_PREFIX) else DECLARATION
    tokens = value_tokens(tinycss2.parse_component_value_list(value))
    return DeclarationFact(kind, file, at.line, at.column, snippet_text(f"{prop}: {value}"), prop, value, False,
                           tuple(_shift(t, value_at) for t in tokens))


def _declaration_facts(nodes: Iterable[Any], file: str, start: Position, facts: list[Fact],
                       scope: Scope = Scope()) -> int:
    """Facts of tinycss2 declarations parsed from text that begins at `start`; returns the parts not read (errors,
    rules of a declaration list). `scope`: the template, nested rules and at-rules around them (`context`): a
    declaration of `&:hover {…}` is not the template's own."""
    if scope.too_deep:
        return 1
    unread = 0
    for d in nodes:
        if d.type == "declaration":
            value = tinycss2.serialize(d.value).strip()
            name = declared_name(d)
            if PLACEHOLDER in name or PLACEHOLDER in value:
                continue  # holds a substitution: dynamic, counted once for its template
            line, column = _shifted(d.source_line, d.source_column, start)
            kind = CUSTOM_PROPERTY if name.startswith(CUSTOM_PROPERTY_PREFIX) else DECLARATION
            facts.append(DeclarationFact(kind, file, line, column, snippet_text(f"{name}: {value}"), name, value,
                                         d.important, tuple(_shift(t, start) for t in value_tokens(d.value)),
                                         scope.context))
        elif d.type in ("qualified-rule", "at-rule") and getattr(d, "content", None) is not None:
            inner = (scope.rule(d) if d.type == "qualified-rule" else
                     scope.at_rule(snippet_text(f"@{d.lower_at_keyword} {tinycss2.serialize(d.prelude)}")))
            unread += _declaration_facts(tinycss2.parse_blocks_contents(d.content, skip_whitespace=True,
                                                                        skip_comments=True), file, start, facts, inner)
        elif d.type == "error":
            unread += 1
    return unread


def declaration_list_facts(text: str, file: str, start: Position) -> tuple[list[Fact], int]:
    """Facts of a `style="…"` string; (facts, number of parse errors)."""
    facts: list[Fact] = []
    unread = _declaration_facts(tinycss2.parse_declaration_list(text, skip_whitespace=True, skip_comments=True),
                                file, start, facts)
    return facts, unread


def template_facts(text: str, file: str, start: Position) -> tuple[list[Fact], int]:
    """Facts of a CSS-in-JS template (declarations, nested rules, at-rules); `text` has every substitution replaced
    by `PLACEHOLDER` code points. (facts, number of parse errors). Their `context` begins with the template's position,
    so two templates of one file are two rules."""
    facts: list[Fact] = []
    unread = _declaration_facts(tinycss2.parse_blocks_contents(text, skip_whitespace=True, skip_comments=True),
                                file, start, facts, Scope((f"template {start.line}:{start.column}",)))
    return facts, unread
