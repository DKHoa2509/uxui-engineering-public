"""What one `color` / `background` value paints, for the per-use contrast Checks (Story 7.3b; A6-T2; FR-57; AD-14).

`read_color` gives a `Paint` (token colors with weights and an alpha), a cause (a value that uses a token but cannot be
computed: the place is reported, never passed), or neither (a raw color, `FND-001`'s; `background: none`).
Computed: `var(--x)`, `fn(var(--x) / a)`, and `color-mix(in srgb, A, B)` where A and B are `var(--x)` or one is
`transparent`, each with an optional percentage before or after it. Percentages follow CSS Color 5: none = 50/50, one
= the rest to 100%, two = scaled to 100% and, when their sum is below 100%, the result's alpha is that sum. A sum of 0 or
a percentage above 100% is invalid CSS. Mixing is done on premultiplied channels. Anything else stays not evaluated:
another color space, a nested function, `calc()`, a `var()` fallback, relative colors, gradients and images.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from ..tokens import Rgba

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

# `var(--x)` alone or as the only channel argument of a color function, with an optional alpha (`/ 0.5`, `/ 50%`).
_TOKEN_COLOR = re.compile(r"^\s*(?:[a-z-]+\(\s*)?var\(\s*(--[A-Za-z0-9_-]+)\s*\)\s*"
                          r"(?:/\s*(\d+(?:\.\d+)?|\.\d+)(%?)\s*)?\)?\s*$", re.IGNORECASE)
_MIX_PREFIX = re.compile(r"^\s*color-mix\s*\(", re.IGNORECASE)
_PCT = r"(\d+(?:\.\d+)?|\.\d+)%"
# One input of the mix: `[p%] var(--x) | transparent [p%]`; a percentage on both sides is refused by `_input`.
_MIX_INPUT = rf"(?:{_PCT}\s+)?(?:var\(\s*(--[A-Za-z0-9_-]+)\s*\)|transparent)(?:\s+{_PCT})?"
_MIX_SRGB = re.compile(rf"^\s*color-mix\(\s*in\s+srgb\s*,\s*{_MIX_INPUT}\s*,\s*{_MIX_INPUT}\s*\)\s*$", re.IGNORECASE)
_NO_BACKGROUND = re.compile(r"^\s*(?:transparent|none)\s*$", re.IGNORECASE)
_IMAGE = re.compile(r"(?:gradient|url|image-set)\s*\(", re.IGNORECASE)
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
    """`paint`, or `cause` (uses a token, not evaluated), or `raw` (a color that is no token), or none of them."""

    paint: Paint | None = None
    cause: str | None = None
    raw: bool = False


def _input(before: str | None, token: str | None, after: str | None) -> tuple[str | None, float | None] | None:
    if before is not None and after is not None:
        return None
    given = before if before is not None else after
    return token, None if given is None else float(given)


def _weights(p: float | None, q: float | None) -> tuple[float, float, float] | None:
    """(weight of the first, weight of the second, alpha), None for percentages CSS refuses."""
    if any(x is not None and x > PERCENT for x in (p, q)):
        return None
    if p is None:
        p = PERCENT / 2 if q is None else PERCENT - q
    if q is None:
        q = PERCENT - p
    total = p + q
    if total <= 0:
        return None
    return p / total, q / total, min(total / PERCENT, OPAQUE)


def _read_mix(value: str) -> ColorRead:
    if not _VAR_REF.search(value):
        return ColorRead(raw=True)
    m = _MIX_SRGB.match(value)
    first, second = (_input(*m.groups()[:3]), _input(*m.groups()[3:])) if m else (None, None)
    if first is None or second is None:
        return ColorRead(cause=UNSUPPORTED_MIX)
    weights = _weights(first[1], second[1])
    if weights is None:
        return ColorRead(cause=INVALID_MIX)
    a, b, alpha = weights
    if first[0] is not None and second[0] is not None:
        return ColorRead(Paint(((first[0], a), (second[0], b)), alpha))
    token, weight = (first[0], a) if first[0] is not None else (second[0], b)
    # A mix with `transparent` keeps the token's color: premultiplied, only its alpha changes.
    return ColorRead(Paint(((token, OPAQUE),), weight * alpha)) if token is not None else ColorRead(raw=True)


def read_color(value: str, *, shorthand: bool = False) -> ColorRead:
    """Read one value (`shorthand`: of the property `background`)."""
    if len(value) > MAX_COLOR_VALUE_LENGTH:
        return ColorRead(cause=VALUE_TOO_LONG)
    if shorthand and _NO_BACKGROUND.match(value):
        return ColorRead()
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
    return ColorRead(raw=True)
