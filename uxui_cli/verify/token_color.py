"""A color function that uses tokens, not a raw color (Story 7.1a; AD-11, AD-14).

`hsl(var(--primary))`, `rgb(var(--x) / 0.5)`, `oklch(var(--l) var(--c) var(--h))`: every color channel argument is a
`var()` and the alpha, when present, is a literal number or percentage or a `var()`. `color()` may start with its color
space; `color-mix()` needs its `in <space>` and at least one `var()` input, every other input being `var()` or
`transparent` (each with an optional percentage). Such a function is not a raw color literal: each `var()` in it is
still checked as a token use (a repo token the Token bridge does not map is an unknown token, `FND-001`).
Audit 2026-12-22 item 28: so is a relative color that keeps every channel of a `var()` and at most changes its alpha
(`rgb(from var(--x) r g b / 50%)`); a changed or computed channel (`calc(l - 0.1)`) makes a new color, which is raw.
Item 25: `color_walk` tells the value tokens inside a function that takes colors (`drop-shadow()`, a gradient), where a
color name is a color whatever the property. Shared by `css-design-values` and `raw-literal-sweep`.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator

from .facts import CssValueToken

_SLASH = "/"
_COMMA = ","
_COLOR_SPACE_FIRST = "color"
_MIX = "color-mix"
_TRANSPARENT = "transparent"
_ALPHA_LITERALS = ("number", "percentage")
_FROM = "from"
_ALPHA_KEYWORD = "alpha"
# CSS Color 5 section 4: the channel keywords of each relative color function, in the order that keeps the color.
_RGB, _HSL, _LAB, _LCH = ("r", "g", "b"), ("h", "s", "l"), ("l", "a", "b"), ("l", "c", "h")
_RELATIVE_CHANNELS = {"rgb": _RGB, "rgba": _RGB, "hsl": _HSL, "hsla": _HSL, "hwb": ("h", "w", "b"), "lab": _LAB,
                      "oklab": _LAB, "lch": _LCH, "oklch": _LCH, "color": _RGB}
# Functions that are no color themselves and take colors as arguments.
_COLOR_TAKERS = frozenset({"drop-shadow", "light-dark", _MIX})
_GRADIENT_SUFFIX = "-gradient"


def _is_var(t: CssValueToken) -> bool:
    return t.type == "function" and (t.name or "").lower() == "var"


def _literal(t: CssValueToken, text: str) -> bool:
    return t.type == "literal" and t.value == text


def takes_colors_name(name: str) -> bool:
    """Whether the function `name` (lower case) takes colors as arguments."""
    return name in _COLOR_TAKERS or name.endswith(_GRADIENT_SUFFIX)


def takes_colors(t: CssValueToken) -> bool:
    return t.type == "function" and takes_colors_name((t.name or "").lower())


def color_walk(values: Iterable[CssValueToken], inside: bool = False) -> Iterator[tuple[CssValueToken, bool]]:
    """Every value token (a function or block before its children) and whether it is inside a color taking function."""
    for t in values:
        yield t, inside
        yield from color_walk(t.children, inside or takes_colors(t))


def _word(t: CssValueToken) -> str:
    return str(t.value).lower() if t.type == "ident" else ""


def relative_token(t: CssValueToken) -> CssValueToken | None:
    """The `var()` whose color the relative color function `t` keeps (module text), None for any other function."""
    name = (t.name or "").lower()
    names = _RELATIVE_CHANNELS.get(name)
    if names is None or len(t.children) < 2 or _word(t.children[0]) != _FROM or not _is_var(t.children[1]):
        return None
    parts = _split(t.children[2:], _SLASH)
    channels = parts[0]
    if name == _COLOR_SPACE_FIRST:
        if not channels or not _word(channels[0]):
            return None
        channels = channels[1:]
    if tuple(_word(c) for c in channels) != names or len(parts) > 2:
        return None
    alpha = parts[1] if len(parts) == 2 else None
    kept = alpha is None or (len(alpha) == 1 and (alpha[0].type in _ALPHA_LITERALS or _is_var(alpha[0])
                                                  or _word(alpha[0]) == _ALPHA_KEYWORD))
    return t.children[1] if kept else None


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
    if relative_token(t) is not None:
        return True
    parts = _split(tuple(c for c in t.children if not _literal(c, _COMMA)), _SLASH)
    if len(parts) > 2:
        return False
    channels = parts[0]
    if name == _COLOR_SPACE_FIRST and channels and channels[0].type == "ident":
        channels = channels[1:]
    alpha = parts[1] if len(parts) == 2 else []
    return (bool(channels) and all(_is_var(c) for c in channels)
            and all(_is_var(a) or a.type in _ALPHA_LITERALS for a in alpha) and len(alpha) <= 1)
