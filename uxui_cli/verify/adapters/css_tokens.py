"""Parsed CSS values as `CssValueToken` trees (Story 6.1, AD-10; split from `css.py` in Story 6.6).

Shared by the CSS adapter (declaration values, at-rule preludes), the JSX adapter's literal CSS and the Tailwind
resolver, so a Check never parses CSS again. Pure: tinycss2 component values in, facts tokens out.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from ..facts import CssValueToken

# Component values that carry no design value: left out of `valueTokens`.
_SKIPPED_TOKENS = ("whitespace", "comment")
# Token types whose `value` is kept (the others carry none, or only children).
_VALUE_TOKENS = ("hash", "ident", "string", "url", "number", "percentage", "dimension", "literal", "at-keyword")


def value_tokens(nodes: Iterable[Any]) -> tuple[CssValueToken, ...]:
    """The parsed value as `CssValueToken`s in source order, functions and blocks with their children."""
    out: list[CssValueToken] = []
    for t in nodes:
        if t.type in _SKIPPED_TOKENS:
            continue
        if t.type == "function":
            out.append(CssValueToken(t.type, t.source_line, t.source_column, name=t.name,
                                     children=value_tokens(t.arguments)))
        elif getattr(t, "content", None) is not None:
            out.append(CssValueToken(t.type, t.source_line, t.source_column, children=value_tokens(t.content)))
        else:
            out.append(CssValueToken(t.type, t.source_line, t.source_column,
                                     value=t.value if t.type in _VALUE_TOKENS else None,
                                     unit=t.unit if t.type == "dimension" else None))
    return tuple(out)
