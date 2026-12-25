"""What one `border*` declaration says of each side of a box: its line and whether its color is the divider (pure).

A longhand is a pair (side, aspect); its value here is one bool: `width` is not zero, `style` draws a line, `color` is the
divider. Logical sides are read as in horizontal text: which of the two inline sides is meant never changes an answer.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from .facts import CssValueToken, DeclarationFact

COLOR, STYLE, WIDTH = "color", "style", "width"
Longhand = tuple[str, str]
_ALL = ("top", "right", "bottom", "left")
_GROUPS: Mapping[str, tuple[str, ...]] = {
    "border": _ALL, "border-block": ("top", "bottom"), "border-inline": ("left", "right"),
    **{f"border-{side}": (side,) for side in _ALL},
    "border-block-start": ("top",), "border-block-end": ("bottom",),
    "border-inline-start": ("left",), "border-inline-end": ("right",)}
# `all` takes a keyword only, which leaves neither a line nor the divider.
# Property -> (its sides, the one aspect it sets; None: a shorthand, which sets the three and resets what it leaves out).
_PROPERTIES: Mapping[str, tuple[tuple[str, ...], str | None]] = {
    "all": (_ALL, None), **{name: (sides, None) for name, sides in _GROUPS.items()},
    **{f"{name}-{aspect}": (sides, aspect) for name, sides in _GROUPS.items() for aspect in (WIDTH, STYLE, COLOR)}}
BORDER_PROPERTIES = frozenset(_PROPERTIES)
_NO_LINE = frozenset({"none", "hidden"})
_LINES = frozenset({"solid", "dashed", "dotted", "double", "groove", "ridge", "inset", "outset"})
# `initial` and `unset` draw no line; what `revert` or `inherit` brings back the file does not say.
_WIDE = frozenset({"initial", "unset", "revert", "revert-layer", "inherit"})
_SPACE = frozenset({"whitespace", "comment"})
IsDivider = Callable[[CssValueToken], bool]


def parts(tokens: Sequence[CssValueToken]) -> list[CssValueToken]:
    return [t for t in tokens if t.type not in _SPACE]


def _is_zero(t: CssValueToken) -> bool:
    return t.type in ("number", "dimension") and t.value == 0


def _word(t: CssValueToken) -> str:
    return str(t.value).lower() if t.type == "ident" else ""


def _one(aspect: str, t: CssValueToken, is_divider: IsDivider) -> bool:
    if aspect == COLOR:
        return is_divider(t)
    return not _is_zero(t) if aspect == WIDTH else _word(t) not in _NO_LINE | _WIDE


def _of_side(values: Sequence[CssValueToken], at: int) -> CssValueToken:
    """The value of side `at` when one to four are written: a side left out takes the one across, else the first."""
    return values[at] if at < len(values) else values[at - 2] if 2 <= at < len(values) + 2 else values[0]


def border_sides(f: DeclarationFact, is_divider: IsDivider) -> dict[Longhand, bool]:
    """The longhands a declaration sets (module text); none for another property or an empty value."""
    sides, aspect = _PROPERTIES.get(f.property, ((), None))
    values = parts(f.value_tokens)
    if not values:
        return {}
    if aspect is not None:
        return {(side, aspect): _one(aspect, _of_side(values, at), is_divider) for at, side in enumerate(sides)}
    colored = any(is_divider(t) for t in values)
    # A style behind a `var()` is not known: it is taken to draw a line.
    lined = any(_word(t) in _LINES or (t.type == "function" and not is_divider(t)) for t in values)
    said = {WIDTH: not any(_is_zero(t) for t in values), STYLE: lined, COLOR: colored}
    return {(side, name): value for side in sides for name, value in said.items()}
