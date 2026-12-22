"""The kind and the sRGB color of one resolved CSS value (Story 7.2; FR-51; AD-14).

A pure function of the value text (`tinycss2` parses it). Colors: `#rgb`, `#rgba`, `#rrggbb`, `#rrggbbaa`, `rgb()` /
`rgba()`, `hsl()` / `hsla()` (comma or space syntax, `/ alpha`), `oklch()`, `transparent`, `black`, `white`, and the
bare HSL channels shadcn/ui writes (`210 40% 98%`, optionally `/ 0.5`), which a Consumer repo wraps in `hsl()` where it
uses them. An `oklch()` color outside the sRGB gamut is clipped per channel. A length with a unit (`0.5rem`, `44px`) or
a unitless `0` is a `dimension`. Anything else has no kind: a type check never concludes on it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import tinycss2

COLOR, DIMENSION = "color", "dimension"
# CSS length units a `dimension` value may carry (CSS Values 4, absolute, font-relative and viewport units).
LENGTH_UNITS = frozenset({"px", "rem", "em", "ex", "ch", "lh", "rlh", "vw", "vh", "vmin", "vmax", "svh", "lvh",
                          "dvh", "cm", "mm", "q", "in", "pt", "pc"})
HEX_DIGITS_SHORT, HEX_DIGITS_SHORT_ALPHA, HEX_DIGITS, HEX_DIGITS_ALPHA = 3, 4, 6, 8
RGB_MAX = 255
HUE_TURN = 360
HSL_STEP_DEG, HSL_STEPS = 30, 12
PERCENT = 100
# CSS Color 4: 100% of an `oklch()` chroma is 0.4.
OKLCH_CHROMA_PERCENT_REF = 0.4
# Digits kept on each channel so a color is the same on every platform.
CHANNEL_DIGITS = 6
_KEYWORDS: dict[str, tuple[float, float, float, float]] = {
    "transparent": (0.0, 0.0, 0.0, 0.0), "black": (0.0, 0.0, 0.0, 1.0), "white": (1.0, 1.0, 1.0, 1.0)}
_HUE_UNITS = {"deg": 1.0, "grad": 0.9, "rad": 180 / math.pi, "turn": float(HUE_TURN)}
# OKLab -> LMS' and linear LMS -> linear sRGB matrices (Björn Ottosson, "A perceptual color space", CSS Color 4).
_OKLAB_TO_LMS = ((1.0, 0.3963377774, 0.2158037573), (1.0, -0.1055613458, -0.0638541728),
                 (1.0, -0.0894841775, -1.2914855480))
_LMS_TO_SRGB = ((4.0767416621, -3.3077115913, 0.2309699292), (-1.2684380046, 2.6097574011, -0.3413193965),
                (-0.0041960863, -0.7034186147, 1.7076147010))
# sRGB transfer function (IEC 61966-2-1): linear segment limit, slope, gamma.
_SRGB_LINEAR_LIMIT, _SRGB_SLOPE, _SRGB_GAMMA, _SRGB_SCALE, _SRGB_OFFSET = 0.0031308, 12.92, 2.4, 1.055, 0.055


@dataclass(frozen=True)
class Rgba:
    """An sRGB color: channels and alpha within 0-1."""

    r: float
    g: float
    b: float
    a: float = 1.0


def _clip(x: float) -> float:
    return round(min(1.0, max(0.0, x)), CHANNEL_DIGITS)


def _rgba(r: float, g: float, b: float, a: float) -> Rgba | None:
    """None when a channel is not a finite number (the numbers written are too large to compute with)."""
    if not all(math.isfinite(c) for c in (r, g, b, a)):
        return None
    return Rgba(_clip(r), _clip(g), _clip(b), _clip(a))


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
    s, light, h = s / PERCENT, light / PERCENT, h % HUE_TURN

    def channel(n: int) -> float:  # CSS Color 4 `hslToRgb`: 12 steps of 30 degrees
        k = (n + h / HSL_STEP_DEG) % HSL_STEPS
        return light - s * min(light, 1 - light) * max(-1, min(k - 3, 9 - k, 1))

    return _rgba(channel(0), channel(8), channel(4), a)


def _rgb(channels: list[Any], alpha: Any | None) -> Rgba | None:
    values = [_number(c, RGB_MAX) for c in channels]
    a = _alpha(alpha)
    if a is None or any(v is None for v in values):
        return None
    r, g, b = (float(v or 0) / RGB_MAX for v in values)
    return _rgba(r, g, b, a)


def _to_srgb(x: float) -> float:
    sign = -1.0 if x < 0 else 1.0
    x = abs(x)
    return sign * (x * _SRGB_SLOPE if x <= _SRGB_LINEAR_LIMIT else _SRGB_SCALE * x ** (1 / _SRGB_GAMMA) - _SRGB_OFFSET)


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
    lab = (light, chroma * math.cos(math.radians(h)), chroma * math.sin(math.radians(h)))
    lms = [v * v * v for v in (sum(m * c for m, c in zip(row, lab)) for row in _OKLAB_TO_LMS)]  # `**` raises when huge
    r, g, b = (_to_srgb(sum(m * v for m, v in zip(row, lms))) for row in _LMS_TO_SRGB)
    return _rgba(r, g, b, a)


def _hex(value: str) -> Rgba | None:
    if len(value) not in (HEX_DIGITS_SHORT, HEX_DIGITS_SHORT_ALPHA, HEX_DIGITS, HEX_DIGITS_ALPHA):
        return None
    if len(value) <= HEX_DIGITS_SHORT_ALPHA:
        value = "".join(c * 2 for c in value)
    try:
        channels = [int(value[i:i + 2], 16) / RGB_MAX for i in range(0, len(value), 2)]
    except ValueError:
        return None
    return _rgba(*channels[:3], channels[3] if len(channels) == 4 else 1.0)


_FUNCTIONS = {"rgb": _rgb, "rgba": _rgb, "hsl": _hsl, "hsla": _hsl, "oklch": _oklch}


def parse_color(text: str) -> Rgba | None:
    """The sRGB color of a CSS color value (module text), or None."""
    tokens = [t for t in tinycss2.parse_component_value_list(text) if t.type not in ("whitespace", "comment")]
    if len(tokens) == 1:
        t = tokens[0]
        if t.type == "hash":
            return _hex(t.value)
        if t.type == "ident" and t.lower_value in _KEYWORDS:
            return Rgba(*_KEYWORDS[t.lower_value])
        if t.type == "function" and t.lower_name in _FUNCTIONS:
            parts = _parts(t.arguments)
            return _FUNCTIONS[t.lower_name](*parts) if parts is not None else None
        return None
    parts = _parts(tinycss2.parse_component_value_list(text))  # bare HSL channels `210 40% 98%`
    if parts is None or parts[0][0].type not in ("number", "dimension") or parts[0][1].type != "percentage":
        return None
    return _hsl(*parts)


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
