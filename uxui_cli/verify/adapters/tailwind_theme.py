"""A Tailwind theme the class resolver reads (Story 6.7; FR-23; AD-11): scales by theme key, prefix, major.

Built by `verify.tailwind_config` from the defaults of the major (`tailwind_defaults`) overlaid with the config read
statically (v3 `tailwind.config.*` and presets, v4 `@theme`); names are flat (`chart-1`, `primary` for a nested
`DEFAULT`). The lookups give the CSS value of a theme utility, or None when the theme has no such name (the resolver
then reports the class unresolved, never guessed).

A color value written `fn(var(--x) / <alpha-value>)` (or `fn(var(--x))`, `fn(var(--x) / 0.5)`) for any CSS color
function is the token `var(--x)`; any other `<alpha-value>` is replaced by the class's alpha (1 without one), so a
literal stays a literal (`FND-001`).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from .tailwind_defaults import DEFAULT_KEY, V3, V4, V4_SPACING_BASE, default_scales

DEFAULT_THEME_SOURCE = "default"
ALPHA_PLACEHOLDER = "<alpha-value>"
OPAQUE = "1"
COLOR_KIND, LENGTH_KIND = "color", "length"
_COLOR_FUNCTION_OF_VAR = re.compile(
    r"\s*(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(\s*(var\(\s*--[A-Za-z0-9_-]+\s*\))\s*"
    r"(?:[/,]\s*(?:<alpha-value>|var\(\s*--[A-Za-z0-9_-]+\s*\)|\d*\.?\d+%?))?\s*\)\s*")
_NUMBER = re.compile(r"^\d+(\.\d+)?$")
_INTEGER = re.compile(r"^\d+$")

_BORDER_SIDES = ("border", "border-x", "border-y", "border-t", "border-r", "border-b", "border-l", "border-s",
                 "border-e")
# Color utility prefix -> its own theme key, looked up before `colors` (v3 `theme.backgroundColor` ...).
_COLOR_KEYS: dict[str, str] = {
    "bg": "backgroundColor", "text": "textColor", **{p: "borderColor" for p in _BORDER_SIDES},
    "divide": "divideColor", "outline": "outlineColor", "ring": "ringColor", "ring-offset": "ringOffsetColor",
    "shadow": "boxShadowColor", "fill": "fill", "stroke": "stroke", "accent": "accentColor", "caret": "caretColor",
    "decoration": "textDecorationColor", "placeholder": "placeholderColor", "from": "gradientColorStops",
    "via": "gradientColorStops", "to": "gradientColorStops",
}
_PADDING = ("p", "px", "py", "pt", "pr", "pb", "pl", "ps", "pe")
_MARGIN = ("m", "mx", "my", "mt", "mr", "mb", "ml", "ms", "me")
_INSET = ("inset", "inset-x", "inset-y", "top", "right", "bottom", "left", "start", "end")
_RADIUS = ("rounded", "rounded-t", "rounded-r", "rounded-b", "rounded-l", "rounded-tl", "rounded-tr", "rounded-br",
           "rounded-bl", "rounded-s", "rounded-e", "rounded-ss", "rounded-se", "rounded-es", "rounded-ee")
# Length utility prefix -> its theme keys in lookup order (v3 `padding` falls back to `spacing` ...).
_LENGTH_KEYS: dict[str, tuple[str, ...]] = {
    **{p: ("padding",) for p in _PADDING}, **{p: ("margin",) for p in _MARGIN}, **{p: ("inset",) for p in _INSET},
    **{p: ("borderRadius",) for p in _RADIUS}, **{p: ("borderWidth",) for p in _BORDER_SIDES},
    "gap": ("gap",), "gap-x": ("gap",), "gap-y": ("gap",), "space-x": ("space",), "space-y": ("space",),
    "w": ("width",), "h": ("height",), "size": ("size",), "min-w": ("minWidth",), "min-h": ("minHeight",),
    "max-w": ("maxWidth",), "max-h": ("maxHeight",), "translate-x": ("translate",), "translate-y": ("translate",),
    "scroll-m": ("scrollMargin",), "scroll-p": ("scrollPadding",), "basis": ("flexBasis",), "indent": ("textIndent",),
    "border-spacing": ("borderSpacing",), "text": ("fontSize",), "leading": ("lineHeight",),
    "tracking": ("letterSpacing",), "divide-x": ("divideWidth", "borderWidth"),
    "divide-y": ("divideWidth", "borderWidth"), "outline": ("outlineWidth",), "outline-offset": ("outlineOffset",),
    "ring": ("ringWidth",), "ring-offset": ("ringOffsetWidth",), "stroke": ("strokeWidth",),
    "decoration": ("textDecorationThickness",), "underline-offset": ("textUnderlineOffset",), "shadow": ("boxShadow",),
}
# Prefixes whose scale falls back to `spacing` (v4: `--spacing` times the number).
SPACING_PREFIXES = frozenset({*_PADDING, *_MARGIN, *_INSET, "gap", "gap-x", "gap-y", "space-x", "space-y", "w", "h",
                              "size", "min-w", "min-h", "max-w", "max-h", "translate-x", "translate-y", "scroll-m",
                              "scroll-p", "basis", "indent", "border-spacing"})
# Tailwind v4: any integer of these is that many px (`border-3`); `leading-N` is spacing times N.
_V4_PX_PREFIXES = frozenset({*_BORDER_SIDES, "divide-x", "divide-y", "outline", "outline-offset", "ring",
                             "ring-offset", "decoration", "underline-offset"})
# v4 prefixes that also take a container size (`w-md`), and those whose integers have no unit (`stroke-2`).
_V4_CONTAINER_PREFIXES = frozenset({"w", "min-w", "max-w", "basis"})
_V4_NUMBER_PREFIXES = frozenset({"stroke"})
_PX, _ONE_PIXEL = "px", "1px"
# v3 `max-w-screen-md`: a width of `theme.screens`.
SCREENS, _SCREEN_PREFIX, _SCREEN_NAME = "screens", "max-w", "screen-"
# `@theme` namespace (`--color-*`) -> theme key.
V4_NAMESPACES: Mapping[str, str] = {"color": "colors", "text": "fontSize", "radius": "borderRadius",
                                    "tracking": "letterSpacing", "leading": "lineHeight", "container": "maxWidth",
                                    "shadow": "boxShadow", "spacing": "spacing"}


@dataclass(frozen=True)
class TailwindTheme:
    """`scales`: theme key -> flat name -> CSS value; `prefix` (v3 `tw-`, v4 `tw` read as the first variant)."""

    scales: Mapping[str, Mapping[str, str]] = field(default_factory=lambda: default_scales(V3))
    major: int = V3
    prefix: str = ""
    spacing_base: str | None = None  # v4 `--spacing`
    source: str = DEFAULT_THEME_SOURCE
    important: bool = False


def default_theme(major: int = V3) -> TailwindTheme:
    return TailwindTheme(default_scales(major), major, spacing_base=V4_SPACING_BASE if major >= V4 else None)


def color_value(value: str, alpha: float | None) -> str:
    """A theme color as the resolver declares it (see the module text)."""
    token = _COLOR_FUNCTION_OF_VAR.fullmatch(value)
    if token is not None:
        return re.sub(r"\s+", "", token.group(1))
    return value.replace(ALPHA_PLACEHOLDER, OPAQUE if alpha is None else f"{alpha:g}")


def theme_color(theme: TailwindTheme, prefix: str, name: str, alpha: float | None) -> str | None:
    for key in (_COLOR_KEYS.get(prefix), "colors"):
        hit = theme.scales.get(key, {}).get(name) if key else None
        if hit is not None:
            return color_value(hit, alpha)
    return None


def spacing_length(theme: TailwindTheme, number: str) -> str | None:
    """v4: `number` times `--spacing`."""
    if theme.major < V4 or not theme.spacing_base or not _NUMBER.match(number):
        return None
    return f"calc({theme.spacing_base} * {number})"


def theme_length(theme: TailwindTheme, prefix: str, name: str) -> str | None:
    """The length a theme gives a length utility (`name` '' for a bare one: its `DEFAULT`)."""
    key = name or DEFAULT_KEY
    keys = (*_LENGTH_KEYS.get(prefix, ()), *(("spacing",) if prefix in SPACING_PREFIXES else ()),
            *(("maxWidth",) if theme.major >= V4 and prefix in _V4_CONTAINER_PREFIXES else ()))
    for scale in keys:
        hit = theme.scales.get(scale, {}).get(key)
        if hit is not None:
            return hit
    if theme.major < V4 and prefix == _SCREEN_PREFIX and name.startswith(_SCREEN_NAME):
        return theme.scales.get(SCREENS, {}).get(name[len(_SCREEN_NAME):])
    if theme.major < V4 or not name:
        return None
    if prefix in SPACING_PREFIXES or prefix == "leading":
        spacing = _ONE_PIXEL if name == _PX and prefix != "leading" else spacing_length(theme, name)
        if spacing is not None:
            return spacing
    if prefix in _V4_NUMBER_PREFIXES and _INTEGER.match(name):
        return name
    if prefix in _V4_PX_PREFIXES and _INTEGER.match(name):
        return f"{name}px"
    return None
