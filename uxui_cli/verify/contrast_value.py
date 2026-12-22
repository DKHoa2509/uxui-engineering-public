"""What one `color` / `background` value paints, for the per-use contrast Checks (Story 7.3b; A6-T2; FR-57; AD-14).

`read_color` gives a `Paint` (token colors with weights and an alpha), a cause (a value that uses a token but cannot be
computed: the place is reported, never passed), or neither (a raw color, `FND-001`'s; a background that is not there).
Keywords `FND-001` does not report are read here: `transparent`, `initial`, `unset`, `revert` of a background are no
background; `inherit` and `currentColor` (another element's color; for text also `unset` and `revert`), a system color,
`revert-layer` and a transparent text color are causes (`contrast_use` drops an inherited text color on no background).
Computed: `var(--x)`, `fn(var(--x) / a)`, and `color-mix(in srgb, A, B)` where A and B are `var(--x)` or one is
`transparent`, each with an optional percentage before or after it. Percentages follow CSS Color 5: none = 50/50, one
= the rest to 100%, two = scaled to 100% and, when their sum is below 100%, the result's alpha is that sum. A sum of 0 or
a percentage above 100% is invalid CSS. Mixing is done on premultiplied channels. Anything else stays not evaluated:
another color space, a nested function, `calc()`, a `var()` fallback, relative colors, gradients and images.
`read_image` tells whether a `background-image`, or the one a `background` sets, covers the background color (Audit
2026-12-22 item 23).
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from ..config import CSS_COLOR_FUNCTIONS, CSS_NAMED_COLORS
from ..tokens import Rgba, mix_weights
from .adapters import value_tokens
from .facts import CssValueToken
from .source_limits import component_values

OPAQUE = 1.0
PERCENT = 100.0
# Longest color value matched (`hsl(var(--a-long-token-name) / 0.5)` is ~40 characters): a longer one is not matched
# (the pattern's whitespace runs make a long value slow) and its place is not evaluated, so never passed.
MAX_COLOR_VALUE_LENGTH = 256
# Why a place was not evaluated (Envelope `contrastDiagnostics`).
VALUE_TOO_LONG = "value-too-long"
IMAGE_OR_GRADIENT = "image-or-gradient"
INVALID_MIX = "invalid-color-mix"
UNSUPPORTED_MIX = "unsupported-color-mix"
UNSUPPORTED_EXPRESSION = "unsupported-expression"
INHERITED_COLOR = "inherited-color"
SYSTEM_COLOR = "system-color"
TRANSPARENT_TEXT = "transparent-text"

# `var(--x)` alone or as the only channel argument of a color function, with an optional alpha (`/ 0.5`, `/ 50%`).
_TOKEN_COLOR = re.compile(r"^\s*(?:[a-z-]+\(\s*)?var\(\s*(--[A-Za-z0-9_-]+)\s*\)\s*"
                          r"(?:/\s*(\d+(?:\.\d+)?|\.\d+)(%?)\s*)?\)?\s*$", re.IGNORECASE)
_MIX_PREFIX = re.compile(r"^\s*color-mix\s*\(", re.IGNORECASE)
_PCT = r"(\d+(?:\.\d+)?|\.\d+)%"
# One input of the mix: `[p%] var(--x) | transparent [p%]`; a percentage on both sides is refused by `_input`.
_MIX_INPUT = rf"(?:{_PCT}\s+)?(?:var\(\s*(--[A-Za-z0-9_-]+)\s*\)|transparent)(?:\s+{_PCT})?"
_MIX_SRGB = re.compile(rf"^\s*color-mix\(\s*in\s+srgb\s*,\s*{_MIX_INPUT}\s*,\s*{_MIX_INPUT}\s*\)\s*$", re.IGNORECASE)
# Values of a background that paint nothing (`background-color` is not inherited, so `unset` is `initial`).
_NO_BACKGROUND = frozenset({"transparent", "initial", "unset", "revert"})
# Text and background values taken from another element. `unset` of `color`, which is inherited, is `inherit`.
_INHERITED = frozenset({"inherit", "currentcolor"})
_RESET = frozenset({"unset", "revert", "revert-layer"})
# CSS Color 4 system colors: the user's, not known statically.
_SYSTEM_COLORS = frozenset({
    "accentcolor", "accentcolortext", "activetext", "buttonborder", "buttonface", "buttontext", "canvas", "canvastext",
    "field", "fieldtext", "graytext", "highlight", "highlighttext", "linktext", "mark", "marktext", "selecteditem",
    "selecteditemtext", "visitedtext",
})
_INITIAL = "initial"  # of `color`: the system color `CanvasText`
_RAW_FUNCTIONS = CSS_COLOR_FUNCTIONS | {"device-cmyk"}
_IMAGE = re.compile(r"(?:gradient|url|image-set)\s*\(", re.IGNORECASE)
# Values of `background-image` (not inherited) that are no image.
_NO_IMAGE = frozenset({"none", "initial", "unset", "revert"})
_VAR_REF = re.compile(r"var\(\s*--[A-Za-z0-9_-]+", re.IGNORECASE)


@dataclass(frozen=True)
class Paint:
    """Token colors mixed by weight (the weights sum to 1), then multiplied by `alpha`."""

    parts: tuple[tuple[str, float], ...]
    alpha: float = OPAQUE

    @property
    def tokens(self) -> tuple[str, ...]:
        return tuple(token for token, _ in self.parts)

    def color(self, value_of: Callable[[str], Rgba | None]) -> Rgba | None:
        """The painted color, None when one of its tokens has no color value."""
        found = [(value_of(token), weight) for token, weight in self.parts]
        colors = [(c, w) for c, w in found if c is not None]
        if len(colors) != len(found):
            return None
        if len(colors) == 1:
            c = colors[0][0]
            return Rgba(c.r, c.g, c.b, c.a * self.alpha)
        a = sum(w * c.a for c, w in colors)
        if a <= 0:
            return Rgba(0.0, 0.0, 0.0, 0.0)
        r, g, b = (sum(w * c.a * ch(c) for c, w in colors) / a
                   for ch in (lambda c: c.r, lambda c: c.g, lambda c: c.b))
        return Rgba(r, g, b, a * self.alpha)


@dataclass(frozen=True)
class ColorRead:
    """`paint`, or `cause` (not evaluated), or `raw` (a color literal, `FND-001`'s), or none of them (no background)."""

    paint: Paint | None = None
    cause: str | None = None
    raw: bool = False


def _input(before: str | None, token: str | None, after: str | None) -> tuple[str | None, float | None] | None:
    if before is not None and after is not None:
        return None
    given = before if before is not None else after
    return token, None if given is None else float(given)


def _read_mix(value: str) -> ColorRead:
    if not _VAR_REF.search(value):
        return ColorRead(raw=True)
    m = _MIX_SRGB.match(value)
    first, second = (_input(*m.groups()[:3]), _input(*m.groups()[3:])) if m else (None, None)
    if first is None or second is None:
        return ColorRead(cause=UNSUPPORTED_MIX)
    weights = mix_weights(first[1], second[1])
    if weights is None:
        return ColorRead(cause=INVALID_MIX)
    a, b, alpha = weights
    if first[0] is not None and second[0] is not None:
        return ColorRead(Paint(((first[0], a), (second[0], b)), alpha))
    token, weight = (first[0], a) if first[0] is not None else (second[0], b)
    # A mix with `transparent` keeps the token's color: premultiplied, only its alpha changes.
    return ColorRead(Paint(((token, OPAQUE),), weight * alpha)) if token is not None else ColorRead(raw=True)


def _is_raw(t: CssValueToken) -> bool:
    """A color literal `FND-001` reports."""
    return (t.type == "hash" or (t.type == "function" and (t.name or "").lower() in _RAW_FUNCTIONS)
            or (t.type == "ident" and str(t.value).lower() in CSS_NAMED_COLORS))


def _read_keywords(value: str, background: bool, shorthand: bool) -> ColorRead:
    """A value without `var()`: a raw color, no background, or the cause a keyword gives."""
    tokens = value_tokens(component_values(value))
    if any(_is_raw(t) for t in tokens):
        return ColorRead(raw=True)
    words = {str(t.value).lower() for t in tokens if t.type == "ident"}
    if words & _INHERITED:
        return ColorRead(cause=INHERITED_COLOR)
    if words & _SYSTEM_COLORS:
        return ColorRead(cause=SYSTEM_COLOR)
    if background:
        # The shorthand without a color (`none`, `no-repeat`) resets `background-color` to `transparent`.
        nothing = "revert-layer" not in words if shorthand else len(tokens) == 1 and bool(words & _NO_BACKGROUND)
        return ColorRead() if nothing else ColorRead(cause=UNSUPPORTED_EXPRESSION)
    if _INITIAL in words:
        return ColorRead(cause=SYSTEM_COLOR)
    if "transparent" in words:
        return ColorRead(cause=TRANSPARENT_TEXT)
    return ColorRead(cause=INHERITED_COLOR if words & _RESET else UNSUPPORTED_EXPRESSION)


def read_color(value: str, *, background: bool = False, shorthand: bool = False) -> ColorRead:
    """Read one value: of `color`, of `background-color` (`background`) or of `background` (both flags)."""
    if len(value) > MAX_COLOR_VALUE_LENGTH:
        return ColorRead(cause=VALUE_TOO_LONG)
    m = _TOKEN_COLOR.match(value)
    if m:
        alpha = float(m.group(2)) / (PERCENT if m.group(3) else OPAQUE) if m.group(2) else OPAQUE
        return ColorRead(Paint(((m.group(1), OPAQUE),), min(alpha, OPAQUE)))
    if _MIX_PREFIX.match(value):
        return _read_mix(value)
    if shorthand and _IMAGE.search(value):
        return ColorRead(cause=IMAGE_OR_GRADIENT)
    if _VAR_REF.search(value):
        return ColorRead(cause=UNSUPPORTED_EXPRESSION)
    return _read_keywords(value, background, shorthand)


def read_image(value: str, *, shorthand: bool = False) -> str | None:
    """Why the background of `background-image: value` (`shorthand`: of `background`) is not a color; None: no image."""
    if _IMAGE.search(value):
        return IMAGE_OR_GRADIENT
    if shorthand or all(layer.strip().lower() in _NO_IMAGE for layer in value.split(",")):
        return None
    return UNSUPPORTED_EXPRESSION
