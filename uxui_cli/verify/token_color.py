"""A color function that uses tokens, not a raw color (Story 7.1a; AD-11, AD-14).

`hsl(var(--primary))`, `rgb(var(--x) / 0.5)`, `oklch(var(--l) var(--c) var(--h))`: every color channel argument is a
`var()` and the alpha, when present, is a literal number or percentage or a `var()`. `color()` may start with its color
space; `color-mix()` needs its `in <space>` and at least one `var()` input, every other input being `var()` or
`transparent` (each with an optional percentage). Such a function is not a raw color literal: each `var()` in it is
still checked as a token use (a repo token the Token bridge does not map is an unknown token, `FND-001`).
"""
from __future__ import annotations

from .facts import CssValueToken

_SLASH = "/"
_COMMA = ","
_COLOR_SPACE_FIRST = "color"
_MIX = "color-mix"
_TRANSPARENT = "transparent"
_ALPHA_LITERALS = ("number", "percentage")


def _is_var(t: CssValueToken) -> bool:
    return t.type == "function" and (t.name or "").lower() == "var"


def _literal(t: CssValueToken, text: str) -> bool:
    return t.type == "literal" and t.value == text


def _split(tokens: tuple[CssValueToken, ...], sep: str) -> list[list[CssValueToken]]:
    groups: list[list[CssValueToken]] = [[]]
    for t in tokens:
        if _literal(t, sep):
            groups.append([])
        else:
            groups[-1].append(t)
    return groups


def _mix_uses_tokens(t: CssValueToken) -> bool:
    groups = _split(t.children, _COMMA)
    head, inputs = groups[0], groups[1:]
    if not head or head[0].type != "ident" or str(head[0].value).lower() != "in" or not inputs:
        return False
    colors = [[c for c in g if c.type != "percentage"] for g in inputs]
    if any(len(c) != 1 for c in colors):
        return False
    ok = all(_is_var(c[0]) or (c[0].type == "ident" and str(c[0].value).lower() == _TRANSPARENT) for c in colors)
    return ok and any(_is_var(c[0]) for c in colors)


def token_color_function(t: CssValueToken) -> bool:
    """Whether the color function `t` takes its color only from `var()` (see the module text)."""
    name = (t.name or "").lower()
    if name == _MIX:
        return _mix_uses_tokens(t)
    parts = _split(tuple(c for c in t.children if not _literal(c, _COMMA)), _SLASH)
    if len(parts) > 2:
        return False
    channels = parts[0]
    if name == _COLOR_SPACE_FIRST and channels and channels[0].type == "ident":
        channels = channels[1:]
    alpha = parts[1] if len(parts) == 2 else []
    return (bool(channels) and all(_is_var(c) for c in channels)
            and all(_is_var(a) or a.type in _ALPHA_LITERALS for a in alpha) and len(alpha) <= 1)
