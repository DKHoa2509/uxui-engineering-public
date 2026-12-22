"""The kind and the sRGB color of one resolved CSS value (Story 7.2; FR-51; AD-14).

A pure function of the value text (`tinycss2` parses it). Colors: `#rgb`, `#rgba`, `#rrggbb`, `#rrggbbaa`, `rgb()` /
`rgba()`, `hsl()` / `hsla()` (comma or space syntax, `/ alpha`), `oklch()`, `transparent`, the CSS named colors, and the
bare HSL channels shadcn/ui writes (`210 40% 98%`, optionally `/ 0.5`), which a Consumer repo wraps in `hsl()` where it
uses them. An `oklch()` color outside the sRGB gamut is clipped per channel. Audit 2026-12-22 item 27: `hwb()`, `lab()`,
`lch()`, `oklab()`, `color()` in `srgb`, `srgb-linear` and `display-p3` (space syntax only, `color_functions.py`) and
`color-mix(in srgb, A, B)` of two of these colors; one of them outside the sRGB gamut has no value (how a screen maps
it is not known). A length with a unit (`0.5rem`, `44px`) or a unitless `0` is a `dimension`. Anything else has no kind:
a type check never concludes on it.
"""
from __future__ import annotations

from typing import Any

import tinycss2

from .color_functions import RGB_MAX, Rgba, bare_hsl, color_function, is_comma, rgba
from .color_mix import mix_weights
from .color_names import NAMED_COLOR_HEX

COLOR, DIMENSION = "color", "dimension"
# CSS length units a `dimension` value may carry (CSS Values 4, absolute, font-relative and viewport units).
LENGTH_UNITS = frozenset({"px", "rem", "em", "ex", "ch", "lh", "rlh", "vw", "vh", "vmin", "vmax", "svh", "lvh",
                          "dvh", "cm", "mm", "q", "in", "pt", "pc"})
HEX_DIGITS_SHORT, HEX_DIGITS_SHORT_ALPHA, HEX_DIGITS, HEX_DIGITS_ALPHA = 3, 4, 6, 8
TRANSPARENT = "transparent"
_MIX, _MIX_SPACE = "color-mix", ["in", "srgb"]


def _hex(value: str) -> Rgba | None:
    if len(value) not in (HEX_DIGITS_SHORT, HEX_DIGITS_SHORT_ALPHA, HEX_DIGITS, HEX_DIGITS_ALPHA):
        return None
    if len(value) <= HEX_DIGITS_SHORT_ALPHA:
        value = "".join(c * 2 for c in value)
    try:
        channels = [int(value[i:i + 2], 16) / RGB_MAX for i in range(0, len(value), 2)]
    except ValueError:
        return None
    return rgba(*channels[:3], channels[3] if len(channels) == 4 else 1.0)


def _color_token(t: Any) -> Rgba | None:
    """The color of one value token, but a `color-mix()`."""
    if t.type == "hash":
        return _hex(t.value)
    if t.type == "ident":
        if t.lower_value == TRANSPARENT:
            return Rgba(0.0, 0.0, 0.0, 0.0)
        named = NAMED_COLOR_HEX.get(t.lower_value)
        return _hex(named) if named is not None else None
    return color_function(t) if t.type == "function" else None


def _mix_input(tokens: list[Any]) -> tuple[Rgba, float | None] | None:
    """One color of a mix and its percentage, written before or after it."""
    colors = [t for t in tokens if t.type != "percentage"]
    percents = [float(t.value) for t in tokens if t.type == "percentage"]
    color = _color_token(colors[0]) if len(colors) == 1 and len(percents) <= 1 else None
    return None if color is None else (color, percents[0] if percents else None)


def _mix(arguments: list[Any]) -> Rgba | None:
    """`color-mix(in srgb, A, B)`, on premultiplied channels; no value in another space or for a nested mix."""
    groups: list[list[Any]] = [[]]
    for t in arguments:
        if is_comma(t):
            groups.append([])
        elif t.type not in ("whitespace", "comment"):
            groups[-1].append(t)
    if len(groups) != 3 or [t.lower_value if t.type == "ident" else None for t in groups[0]] != _MIX_SPACE:
        return None
    first, second = _mix_input(groups[1]), _mix_input(groups[2])
    weights = mix_weights(first[1], second[1]) if first is not None and second is not None else None
    if first is None or second is None or weights is None:
        return None
    (one, _), (two, _), (p, q, alpha) = first, second, weights
    p, q = p * one.a, q * two.a
    a = p + q
    if a <= 0:
        return Rgba(0.0, 0.0, 0.0, 0.0)
    r, g, b = ((p * x + q * y) / a for x, y in ((one.r, two.r), (one.g, two.g), (one.b, two.b)))
    return rgba(r, g, b, a * alpha)


def parse_color(text: str) -> Rgba | None:
    """The sRGB color of a CSS color value (module text), or None."""
    tokens = [t for t in tinycss2.parse_component_value_list(text) if t.type not in ("whitespace", "comment")]
    if len(tokens) == 1:
        t = tokens[0]
        return _mix(t.arguments) if t.type == "function" and t.lower_name == _MIX else _color_token(t)
    return bare_hsl(tokens)


def value_kind(text: str) -> str | None:
    """`color`, `dimension` or None (module text)."""
    if parse_color(text) is not None:
        return COLOR
    tokens = [t for t in tinycss2.parse_component_value_list(text) if t.type not in ("whitespace", "comment")]
    if len(tokens) != 1:
        return None
    t = tokens[0]
    if t.type == "dimension" and t.lower_unit in LENGTH_UNITS:
        return DIMENSION
    return DIMENSION if t.type == "number" and t.value == 0 else None


def is_bare_hsl(text: str) -> bool:
    """Whether `text` is bare HSL channels (`210 40% 98%`), which the repo wraps in `hsl()` where it uses them."""
    t = [x for x in tinycss2.parse_component_value_list(text) if x.type not in ("whitespace", "comment")]
    return len(t) > 1 and parse_color(text) is not None
