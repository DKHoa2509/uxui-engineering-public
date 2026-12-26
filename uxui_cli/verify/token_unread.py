"""The parts of a token source the CSS adapter did not read and a token may stand in (Audit 2026-12-22 item 22; FR-51;
AD-5, AD-14).

A `tokenSources` file of no App scope is seen by no Check, so nothing else says that a part of it was skipped: its App
scopes then have token values nobody read, and `token-contrast` is not decided (`TokenSourceFacts.unread`). Such a part
is a parse error, a block nested too deep, an `@import` that is not read, or an at-rule the adapter does not know
whose block declares a custom property, or a `@variant` or `@plugin` that does: which theme such a value belongs to is not
known here. An at-rule without one (`@custom-variant`, `@plugin "x";`) hides nothing.
Pure.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..tokens import UnreadPart
from .adapters import CUSTOM_PROPERTY_PREFIX, NESTING_TOO_DEEP_MESSAGE
from .facts import PARSE_ERROR, AtRuleFact, SourceFacts
from .source_limits import component_values

_IMPORT_AT = "import"
_OTHER_THEME_AT = frozenset({"variant", "plugin"})  # read by the adapter, but not as a value of a known theme
_BLOCK = "{} block"
_SKIPPED = ("whitespace", "comment")
_Place = tuple[int, int]


def _declares_token(nodes: Sequence[Any]) -> bool:
    """Whether a block holds a custom property declaration (`--name :`), at any depth."""
    name = False  # the token before was a custom property name
    for t in nodes:
        if t.type in _SKIPPED:
            continue
        if name and t == ":":
            return True
        name = t.type == "ident" and t.value.startswith(CUSTOM_PROPERTY_PREFIX)
        if t.type == _BLOCK and _declares_token(t.content):
            return True
    return False


def _with_tokens(nodes: Sequence[Any], unknown: frozenset[_Place]) -> list[_Place]:
    """Places of the at-rules of `unknown` whose block declares a custom property."""
    out: list[_Place] = []
    open_at: _Place | None = None  # the unknown at-rule whose block comes next
    for t in nodes:
        if t.type == "at-keyword":
            here = (t.source_line, t.source_column)
            open_at = here if here in unknown else None
        elif t == ";":
            open_at = None
        elif t.type == _BLOCK:
            if open_at is None:
                out.extend(_with_tokens(t.content, unknown))
            elif _declares_token(t.content):
                out.append(open_at)
            open_at = None
    return out


def unread_parts(text: str, source: SourceFacts) -> tuple[UnreadPart, ...]:
    """The unread parts (module text) of one token source, in source order; `source`: its facts."""
    places = {(d.line, d.column) for d in source.diagnostics
              if d.kind == PARSE_ERROR or d.message == NESTING_TOO_DEEP_MESSAGE}
    skipped = [f for f in source.facts if isinstance(f, AtRuleFact) and (not f.supported or f.name in _OTHER_THEME_AT)]
    places.update((f.line, f.column) for f in skipped if f.name == _IMPORT_AT)
    unknown = frozenset((f.line, f.column) for f in skipped if f.name != _IMPORT_AT)
    if unknown:
        places.update(_with_tokens(component_values(text), unknown))
    return tuple(UnreadPart(source.file, line, column) for line, column in sorted(places))
