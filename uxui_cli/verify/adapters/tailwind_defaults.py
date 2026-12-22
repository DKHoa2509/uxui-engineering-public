"""Default theme scales of Tailwind CSS by major (Story 6.7; FR-23; AD-11): data the class resolver reads, not code.

Owner decision (AD-11): a class whose value comes from these defaults (`p-4` -> `1rem`, `text-sm` -> `0.875rem`,
`rounded-lg`, bare `border` -> `1px`) does not go through a token: it is a raw value (`FND-001`), like a default-palette
color (`tailwind_palette.py`). Values are the ones Tailwind ships (`TAILWIND_DEFAULTS_SOURCE`); keys are theme keys of
the v3 config (`spacing`, `borderRadius` ...), the v4 namespaces are read into the same keys (`--radius-*` ->
`borderRadius`). Tailwind v4 spacing is `--spacing` times the number (`V4_SPACING_BASE`); v4 border, ring and outline
widths are the number in px.
"""
from __future__ import annotations

from collections.abc import Mapping

from .tailwind_palette import TAILWIND_KEYWORD_COLORS, TAILWIND_PALETTE, TAILWIND_SINGLE_COLORS

TAILWIND_DEFAULTS_SOURCE = "tailwindcss 3.4.19 stubs/config.full.js; tailwindcss 4.3.3 theme.css"
V3, V4 = 3, 4
# Tailwind v4 `--spacing` (theme.css): `p-4` is `calc(var(--spacing) * 4)`.
V4_SPACING_BASE = "0.25rem"
# The scale key of a bare utility (`rounded`, `border`, `shadow`): Tailwind's `DEFAULT`.
DEFAULT_KEY = "DEFAULT"

_V3_SPACING = {
    "px": "1px", "0.5": "0.125rem", "1": "0.25rem", "1.5": "0.375rem", "2": "0.5rem", "2.5": "0.625rem",
    "3": "0.75rem", "3.5": "0.875rem", "4": "1rem", "5": "1.25rem", "6": "1.5rem", "7": "1.75rem", "8": "2rem",
    "9": "2.25rem", "10": "2.5rem", "11": "2.75rem", "12": "3rem", "14": "3.5rem", "16": "4rem", "20": "5rem",
    "24": "6rem", "28": "7rem", "32": "8rem", "36": "9rem", "40": "10rem", "44": "11rem", "48": "12rem",
    "52": "13rem", "56": "14rem", "60": "15rem", "64": "16rem", "72": "18rem", "80": "20rem", "96": "24rem",
}
_FONT_SIZE = {
    "xs": "0.75rem", "sm": "0.875rem", "base": "1rem", "lg": "1.125rem", "xl": "1.25rem", "2xl": "1.5rem",
    "3xl": "1.875rem", "4xl": "2.25rem", "5xl": "3rem", "6xl": "3.75rem", "7xl": "4.5rem", "8xl": "6rem", "9xl": "8rem",
}
_LETTER_SPACING = {"tighter": "-0.05em", "tight": "-0.025em", "normal": "0em", "wide": "0.025em", "wider": "0.05em",
                   "widest": "0.1em"}
_LINE_HEIGHT_NAMES = {"tight": "1.25", "snug": "1.375", "normal": "1.5", "relaxed": "1.625", "loose": "2"}
_V3_LINE_HEIGHT = {**_LINE_HEIGHT_NAMES, "3": ".75rem", "4": "1rem", "5": "1.25rem", "6": "1.5rem", "7": "1.75rem",
                   "8": "2rem", "9": "2.25rem", "10": "2.5rem"}
_V3_RADIUS = {"sm": "0.125rem", DEFAULT_KEY: "0.25rem", "md": "0.375rem", "lg": "0.5rem", "xl": "0.75rem",
              "2xl": "1rem", "3xl": "1.5rem"}
_V4_RADIUS = {"xs": "0.125rem", "sm": "0.25rem", DEFAULT_KEY: "0.25rem", "md": "0.375rem", "lg": "0.5rem",
              "xl": "0.75rem", "2xl": "1rem", "3xl": "1.5rem", "4xl": "2rem"}
_WIDTHS = {DEFAULT_KEY: "1px", "2": "2px", "4": "4px", "8": "8px"}
# v4: bare `border`, `ring`, `outline` are 1px (any other integer is that many px, `tailwind_theme`).
_V4_WIDTHS = {DEFAULT_KEY: "1px"}
_OFFSETS = {"1": "1px", "2": "2px", "4": "4px", "8": "8px"}
_CONTAINERS = {"xs": "20rem", "sm": "24rem", "md": "28rem", "lg": "32rem", "xl": "36rem", "2xl": "42rem",
               "3xl": "48rem", "4xl": "56rem", "5xl": "64rem", "6xl": "72rem", "7xl": "80rem"}
# v3 `max-w-screen-md`.
_V3_SCREENS = {"sm": "640px", "md": "768px", "lg": "1024px", "xl": "1280px", "2xl": "1536px"}
_V3_SHADOW = {
    "sm": "0 1px 2px 0 rgb(0 0 0 / 0.05)", DEFAULT_KEY: "0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)",
    "md": "0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)",
    "lg": "0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)",
    "xl": "0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)",
    "2xl": "0 25px 50px -12px rgb(0 0 0 / 0.25)", "inner": "inset 0 2px 4px 0 rgb(0 0 0 / 0.05)",
}
_V4_SHADOW = {
    "2xs": "0 1px rgb(0 0 0 / 0.05)", "xs": "0 1px 2px 0 rgb(0 0 0 / 0.05)",
    "sm": "0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)", DEFAULT_KEY: "0 1px 3px 0 rgb(0 0 0 / 0.1)",
    "md": _V3_SHADOW["md"], "lg": _V3_SHADOW["lg"], "xl": _V3_SHADOW["xl"], "2xl": _V3_SHADOW["2xl"],
}


def default_colors() -> dict[str, str]:
    """The default palette flattened (`red-500`), the single colors and the keywords (`transparent`)."""
    out = {**TAILWIND_KEYWORD_COLORS, **TAILWIND_SINGLE_COLORS}
    for name, shades in TAILWIND_PALETTE.items():
        out.update({f"{name}-{shade}": value for shade, value in shades.items()})
    return out


def default_scales(major: int) -> dict[str, Mapping[str, str]]:
    """Theme key -> name -> value of the defaults of one major (a fresh dict: callers merge into it)."""
    v4 = major >= V4
    return {
        "colors": default_colors(),
        "spacing": {} if v4 else dict(_V3_SPACING),
        "borderRadius": dict(_V4_RADIUS if v4 else _V3_RADIUS),
        "fontSize": dict(_FONT_SIZE),
        "lineHeight": dict(_LINE_HEIGHT_NAMES if v4 else _V3_LINE_HEIGHT),
        "letterSpacing": dict(_LETTER_SPACING),
        "borderWidth": dict(_V4_WIDTHS if v4 else _WIDTHS),
        "ringWidth": dict(_V4_WIDTHS) if v4 else {**_WIDTHS, DEFAULT_KEY: "3px", "1": "1px"},
        "ringOffsetWidth": {} if v4 else dict(_OFFSETS),
        "outlineWidth": dict(_V4_WIDTHS if v4 else _OFFSETS),
        "outlineOffset": {} if v4 else dict(_OFFSETS),
        "textDecorationThickness": {} if v4 else dict(_OFFSETS),
        "textUnderlineOffset": {} if v4 else dict(_OFFSETS),
        "maxWidth": {**_CONTAINERS, **({"3xs": "16rem", "2xs": "18rem"} if v4 else {"prose": "65ch"})},
        "screens": {} if v4 else dict(_V3_SCREENS),
        "strokeWidth": {} if v4 else {"1": "1", "2": "2"},
        "boxShadow": dict(_V4_SHADOW if v4 else _V3_SHADOW),
    }
