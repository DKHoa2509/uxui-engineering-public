"""Width conditions of a media query (Story 6.6; FR-23, audit CT-10; AD-10, AD-11): one decision, two readers.

The CSS adapter counts a width condition it cannot read statically (`unanalyzed-expression`: the file is only partly
checked); the Check `css-design-values` compares every readable one with the Framework breakpoint tokens (`FND-001`).
Both read the at-rule's `preludeTokens` through `media_widths`, so they never disagree on what was read.

- A width feature is `width`, `min-width`, `max-width` (and the deprecated `device-width` forms). The plain form
  `(max-width: 47.99rem)` and the Media Queries Level 4 range form `(width < 48rem)`, `(40rem <= width < 64rem)` give
  their values the same way: a range bound is read like the value of `min-`/`max-`.
- A value is read when it is one length in an absolute unit or in `rem`/`em`: it is converted to `px`. A bare `0` is
  no breakpoint and is left alone, as the CSS Check leaves zero lengths. Anything else in a width condition (`calc()`,
  `var()`, `theme()`, `vw`, `ch`, a custom media `(--narrow)`, a block a missing `)` swallowed) is not read: `px`
  None, counted by the adapter, never guessed.
- Other features (`prefers-reduced-motion`, `orientation`, `height` ...) carry no breakpoint and are not read.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .facts import CssValueToken

# At-rules whose prelude holds a media query list (`@import "x.css" (width < 48rem)` too).
# `@custom-media --x (width < 48rem)` holds one too, read where it is declared.
MEDIA_AT_RULES = frozenset({"media", "import", "custom-media"})
WIDTH_FEATURES = frozenset({"width", "min-width", "max-width", "device-width", "min-device-width",
                            "max-device-width"})
# Media Queries Level 4 §1.3 (https://www.w3.org/TR/mediaqueries-4/#units): relative units in a media query are
# based on the initial value of `font-size` (`medium`), which is 16px in browsers (CSS Fonts 4 `font-size`
# keywords; CSS Values 4 §5.1.1 `rem`/`em`). A unit conversion from the specification, not a configurable threshold.
INITIAL_FONT_SIZE_PX = 16.0
# CSS Values 4 §5.2 absolute lengths: 1in = 96px = 2.54cm = 25.4mm = 101.6Q = 72pt = 6pc.
CSS_PX_PER_INCH = 96.0
PX_PER_UNIT: Mapping[str, float] = {
    "px": 1.0, "rem": INITIAL_FONT_SIZE_PX, "em": INITIAL_FONT_SIZE_PX, "in": CSS_PX_PER_INCH,
    "cm": CSS_PX_PER_INCH / 2.54, "mm": CSS_PX_PER_INCH / 25.4, "q": CSS_PX_PER_INCH / 101.6,
    "pt": CSS_PX_PER_INCH / 72, "pc": CSS_PX_PER_INCH / 6,
}
# Absolute tolerance of the px comparison: only the float rounding of a unit conversion (48rem -> 768.0), so a
# written value 0.01rem away (47.99rem = 767.84px) never matches.
PX_MATCH_TOLERANCE = 1e-6
# Breakpoint tokens of the Framework (`tokens/primitive.json` `primitive.breakpoint.640` ...).
BREAKPOINT_TOKEN_PREFIX = "primitive.breakpoint."
CUSTOM_MEDIA_PREFIX = "--"
_COMPARISONS = frozenset({"<", ">", "="})
_BLOCK = "() block"


@dataclass(frozen=True)
class MediaWidth:
    """One value of a width condition: position, the value as written (`raw`), and `px` (None: not read)."""

    line: int
    column: int
    raw: str
    px: float | None


def media_widths(prelude: Sequence[CssValueToken]) -> list[MediaWidth]:
    """Every width value of a media query list, in source order."""
    out: list[MediaWidth] = []
    for token in prelude:
        if token.type == _BLOCK:
            _condition(token, out)
    return out


CUSTOM_MEDIA_MESSAGE = ("Custom media {} is declared in no .css file of its App scope; declare it "
                        "(`@custom-media {} (min-width: …);`) to have it checked (partly checked)")


def custom_media_message(width: MediaWidth) -> str | None:
    """Why the custom media `width` names is not read; None when it names none."""
    return CUSTOM_MEDIA_MESSAGE.format(width.raw, width.raw) if width.raw.startswith(CUSTOM_MEDIA_PREFIX) else None


def matches_breakpoint(px: float, breakpoints: Iterable[float]) -> bool:
    return any(math.isclose(px, b, rel_tol=0.0, abs_tol=PX_MATCH_TOLERANCE) for b in breakpoints)


def breakpoint_px(base: Mapping[str, Any]) -> frozenset[float]:
    """The px values of the Framework breakpoint tokens of a flattened token base (`tokens.get_base(...)[1]`)."""
    out: set[float] = set()
    for name, token in base.items():
        value = token.get("$value") if name.startswith(BREAKPOINT_TOKEN_PREFIX) else None
        if isinstance(value, dict) and str(value.get("unit", "")).lower() in PX_PER_UNIT:
            out.add(float(value["value"]) * PX_PER_UNIT[str(value["unit"]).lower()])
    return frozenset(out)


def _is_feature(token: CssValueToken) -> bool:
    return token.type == "ident" and str(token.value).lower() in WIDTH_FEATURES


def _condition(block: CssValueToken, out: list[MediaWidth]) -> None:
    items = block.children
    if any(c.type == _BLOCK for c in items):  # `(not (width < 48rem))`, `((a) and (b))`
        for child in items:
            if child.type == _BLOCK:
                _condition(child, out)
            elif _is_feature(child):
                out.append(_unread(child))  # a feature beside a nested block: not a shape this reader knows
        return
    if items and items[0].type == "ident" and str(items[0].value).startswith(CUSTOM_MEDIA_PREFIX):
        out.append(_unread(items[0]))  # custom media `(--narrow)`: its value is defined elsewhere
        return
    if not any(_is_feature(c) for c in items):
        return
    if len(items) >= 2 and items[1].type == "literal" and items[1].value == ":":
        if _is_feature(items[0]):
            _value(items[2:], items[0], out)
        return
    groups: list[list[CssValueToken]] = [[]]
    for c in items:  # range form: operands between comparison operators (`<=` is two literals)
        if c.type == "literal" and c.value in _COMPARISONS:
            if groups[-1]:
                groups.append([])
        else:
            groups[-1].append(c)
    for group in groups:
        if not (len(group) == 1 and _is_feature(group[0])):
            _value(group, group[0] if group else items[0], out)


def _value(group: Sequence[CssValueToken], anchor: CssValueToken, out: list[MediaWidth]) -> None:
    if len(group) == 1:
        t = group[0]
        if t.type == "number" and t.value == 0:
            return
        unit = (t.unit or "").lower()
        if t.type == "dimension" and isinstance(t.value, (int, float)) and unit in PX_PER_UNIT:
            out.append(MediaWidth(t.line, t.column, f"{t.value:g}{t.unit}", float(t.value) * PX_PER_UNIT[unit]))
            return
    out.append(_unread(group[0] if group else anchor))


def _unread(token: CssValueToken) -> MediaWidth:
    raw = token.name if token.name else (str(token.value) if token.value is not None else token.type)
    return MediaWidth(token.line, token.column, raw, None)
