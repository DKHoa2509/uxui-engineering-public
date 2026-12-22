"""The CSS color functions that give an sRGB color (CSS Color 4; Story 7.2, Audit 2026-12-22 item 27).

Each reader takes the `tinycss2` channel tokens of a function and its alpha token and gives an `Rgba`, or None when the
color is not certain. `rgb()`, `hsl()` and `oklch()` are clipped to sRGB per channel; the functions read since item 27
give None outside it. Pure; `color_value.py` holds the values around them (hex, names, `color-mix()`).
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .color_spaces import Triple, display_p3_to_srgb, lab_to_srgb, oklab_to_srgb, polar, srgb_linear_to_srgb

RGB_MAX = 255
HUE_TURN = 360
HSL_STEP_DEG, HSL_STEPS = 30, 12
PERCENT = 100
# CSS Color 4: 100% of an `oklch()` chroma is 0.4.
OKLCH_CHROMA_PERCENT_REF = 0.4
# Digits kept on each channel so a color is the same on every platform.
CHANNEL_DIGITS = 6
# CSS Color 4: 100% of `lab()` a and b, of an `lch()` chroma, of `oklab()` a and b.
LAB_PERCENT_REF, LCH_CHROMA_PERCENT_REF, OKLAB_PERCENT_REF = 125, 150, 0.4
LAB_LIGHT_MAX = 100.0
# Half a step of an 8-bit channel: a color written with a few digits may land this far outside sRGB and still be in it.
GAMUT_TOLERANCE = 1 / 512
_HUE_UNITS = {"deg": 1.0, "grad": 0.9, "rad": 180 / math.pi, "turn": float(HUE_TURN)}


@dataclass(frozen=True)
class Rgba:
    """An sRGB color: channels and alpha within 0-1."""

    r: float
    g: float
    b: float
    a: float = 1.0


_ColorFunction = Callable[[list[Any], Any], Rgba | None]


def _clip(x: float) -> float:
    return round(min(1.0, max(0.0, x)), CHANNEL_DIGITS)


def rgba(r: float, g: float, b: float, a: float) -> Rgba | None:
    """None when a channel is not a finite number (the numbers written are too large to compute with)."""
    if not all(math.isfinite(c) for c in (r, g, b, a)):
        return None
    return Rgba(_clip(r), _clip(g), _clip(b), _clip(a))


def _in_gamut(channels: Triple, a: float) -> Rgba | None:
    """The color when it is an sRGB one, else None (a channel that is no number included)."""
    if not all(-GAMUT_TOLERANCE <= c <= 1 + GAMUT_TOLERANCE for c in channels):
        return None
    return rgba(*channels, a)


def _parts(tokens: list[Any]) -> tuple[list[Any], Any | None] | None:
    """Channel tokens and the alpha token of a color function's arguments (comma or space syntax)."""
    items = [t for t in tokens if t.type not in ("whitespace", "comment")]
    commas = [t for t in items if t.type == "literal" and t.value == ","]
    if commas:
        values = [t for t in items if not (t.type == "literal" and t.value == ",")]
        if len(values) not in (3, 4) or len(commas) != len(values) - 1:
            return None
        return values[:3], (values[3] if len(values) == 4 else None)
    slash = [i for i, t in enumerate(items) if t.type == "literal" and t.value == "/"]
    if not slash:
        return (items, None) if len(items) == 3 else None
    i = slash[0]
    return (items[:i], items[i + 1]) if i == 3 and len(items) == 5 else None


def _number(t: Any, percent_of: float = 1.0) -> float | None:
    if t.type == "number":
        return float(t.value)
    if t.type == "percentage":
        return float(t.value) / PERCENT * percent_of
    if t.type == "ident" and t.lower_value == "none":
        return 0.0
    return None


def _alpha(t: Any | None) -> float | None:
    return 1.0 if t is None else _number(t)


def _hue(t: Any) -> float | None:
    if t.type == "dimension" and t.lower_unit in _HUE_UNITS:
        return float(t.value) * _HUE_UNITS[t.lower_unit]
    return _number(t) if t.type != "percentage" else None


def _hsl(channels: list[Any], alpha: Any | None) -> Rgba | None:
    h, s, light, a = _hue(channels[0]), _number(channels[1], PERCENT), _number(channels[2], PERCENT), _alpha(alpha)
    if h is None or s is None or light is None or a is None:
        return None
    return rgba(*_hsl_channels(h, s / PERCENT, light / PERCENT), a)


def _hsl_channels(h: float, s: float, light: float) -> Triple:
    h %= HUE_TURN

    def channel(n: int) -> float:  # CSS Color 4 `hslToRgb`: 12 steps of 30 degrees
        k = (n + h / HSL_STEP_DEG) % HSL_STEPS
        return light - s * min(light, 1 - light) * max(-1, min(k - 3, 9 - k, 1))

    return channel(0), channel(8), channel(4)


def _rgb(channels: list[Any], alpha: Any | None) -> Rgba | None:
    values = [_number(c, RGB_MAX) for c in channels]
    a = _alpha(alpha)
    if a is None or any(v is None for v in values):
        return None
    r, g, b = (float(v or 0) / RGB_MAX for v in values)
    return rgba(r, g, b, a)


def _oklch(channels: list[Any], alpha: Any | None) -> Rgba | None:
    light, chroma, h, a = (_number(channels[0]), _number(channels[1], OKLCH_CHROMA_PERCENT_REF * PERCENT),
                           _hue(channels[2]), _alpha(alpha))
    if light is None or chroma is None or h is None or a is None:
        return None
    if channels[1].type == "percentage":
        chroma /= PERCENT
    if not math.isfinite(h):
        return None
    light, chroma = min(1.0, max(0.0, light)), max(0.0, chroma)  # CSS Color 4: clamped when the value is parsed
    return rgba(*oklab_to_srgb((light, *polar(chroma, h))), a)


def _hwb(channels: list[Any], alpha: Any | None) -> Rgba | None:
    h, white, black, a = _hue(channels[0]), _number(channels[1], PERCENT), _number(channels[2], PERCENT), _alpha(alpha)
    if h is None or white is None or black is None or a is None or not math.isfinite(h):
        return None
    white, black = white / PERCENT, black / PERCENT
    if white + black >= 1:  # CSS Color 4: an achromatic color
        gray = white / (white + black)
        return _in_gamut((gray, gray, gray), a)
    r, g, b = (c * (1 - white - black) + white for c in _hsl_channels(h, 1.0, 0.5))  # the pure hue
    return _in_gamut((r, g, b), a)


def _rectangular(light_max: float, percent_ref: float, convert: Callable[[Triple], Triple]) -> _ColorFunction:
    """`lab()` / `oklab()`: a lightness and two axes."""
    def read(channels: list[Any], alpha: Any | None) -> Rgba | None:
        light, x, y, a = (_number(channels[0], light_max), _number(channels[1], percent_ref),
                          _number(channels[2], percent_ref), _alpha(alpha))
        if light is None or x is None or y is None or a is None:
            return None
        return _in_gamut(convert((min(light_max, max(0.0, light)), x, y)), a)
    return read


def _lch(channels: list[Any], alpha: Any | None) -> Rgba | None:
    light, chroma, h, a = (_number(channels[0], LAB_LIGHT_MAX), _number(channels[1], LCH_CHROMA_PERCENT_REF),
                           _hue(channels[2]), _alpha(alpha))
    if light is None or chroma is None or h is None or a is None or not math.isfinite(h):
        return None
    return _in_gamut(lab_to_srgb((min(LAB_LIGHT_MAX, max(0.0, light)), *polar(max(0.0, chroma), h))), a)


# The color spaces of `color()` that are read; any other one (`rec2020`, a custom profile) has no value.
_SPACES: dict[str, Callable[[Triple], Triple]] = {
    "srgb": lambda v: v, "srgb-linear": srgb_linear_to_srgb, "display-p3": display_p3_to_srgb}


def _color_function(arguments: list[Any]) -> Rgba | None:
    items = [t for t in arguments if t.type not in ("whitespace", "comment")]
    space = _SPACES.get(items[0].lower_value) if items and items[0].type == "ident" else None
    parts = _parts(items[1:]) if space is not None else None
    if space is None or parts is None:
        return None
    x, y, z, a = (*(_number(c) for c in parts[0]), _alpha(parts[1]))
    if x is None or y is None or z is None or a is None:
        return None
    return _in_gamut(space((x, y, z)), a)


_FUNCTIONS: dict[str, _ColorFunction] = {"rgb": _rgb, "rgba": _rgb, "hsl": _hsl, "hsla": _hsl, "oklch": _oklch}
# Color functions with the space syntax only: a comma makes them invalid CSS.
_SPACE_FUNCTIONS: dict[str, _ColorFunction] = {
    "hwb": _hwb, "lab": _rectangular(LAB_LIGHT_MAX, LAB_PERCENT_REF, lab_to_srgb), "lch": _lch,
    "oklab": _rectangular(1.0, OKLAB_PERCENT_REF, oklab_to_srgb)}
_COLOR = "color"


def is_comma(t: Any) -> bool:
    return bool(t.type == "literal" and t.value == ",")


def color_function(t: Any) -> Rgba | None:
    """The color of one function token (`color-mix()` is not read here), or None."""
    read = _FUNCTIONS.get(t.lower_name)
    if read is None and any(is_comma(a) for a in t.arguments):
        return None
    if t.lower_name == _COLOR:
        return _color_function(t.arguments)
    read = read or _SPACE_FUNCTIONS.get(t.lower_name)
    parts = _parts(t.arguments) if read is not None else None
    return read(*parts) if read is not None and parts is not None else None


def bare_hsl(tokens: list[Any]) -> Rgba | None:
    """The color of bare HSL channels (`210 40% 98%`)."""
    parts = _parts(tokens)
    if parts is None or parts[0][0].type not in ("number", "dimension") or parts[0][1].type != "percentage":
        return None
    return _hsl(*parts)
