"""Literal text and length keys of CSS value tokens (Story 6.9; FR-25; AD-10; audit CT-20).

`literal_text`: the canonical text of one value token (`#ABC` -> `#abc`, `1.0px` -> `1px`), the `literal` of an Issue
on that token, and the form an exception register `value` is compared in (`canonical_literal`). `length_key`: the
identity of a length token for the structural values of `checks.raw-length-value.structuralValues` (`0`, `0px` and
`0rem` are one zero length; `1px`, `-1px`, `100%`, `100vh`, `100dvh`, `100svh` are themselves). `font_floor`: the
`16px` of `font-size: max(16px, var(--ds-…))`, no raw length (RSP-004). Pure; parses only the strings it is given.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

from ..config import CSS_LENGTH_UNITS, TOUCH_FONT_FLOORS
from .adapters import value_tokens
from .facts import CssValueToken
from .source_limits import component_values

LengthKey = tuple[str, float, str]
_ZERO: LengthKey = ("zero", 0.0, "")


def _number(value: object) -> str:
    n = float(str(value))
    return str(int(n)) if n.is_integer() else repr(n)


def literal_text(t: CssValueToken) -> str:
    """Canonical text of a value token: lower case, numbers without a trailing `.0`, function arguments spaced."""
    if t.type == "hash":
        return "#" + str(t.value).lower()
    if t.type == "dimension":
        return _number(t.value) + str(t.unit).lower()
    if t.type == "percentage":
        return _number(t.value) + "%"
    if t.type == "number":
        return _number(t.value)
    if t.type == "function":
        return f"{str(t.name).lower()}({' '.join(literal_text(c) for c in t.children)})"
    return str(t.value).lower() if t.value is not None else t.type


def canonical_literal(text: str) -> str:
    """`text` (an exception register `value`) in the form `literal_text` gives a token of the same value."""
    return " ".join(literal_text(t) for t in value_tokens(component_values(text)))


def length_key(t: CssValueToken) -> LengthKey | None:
    """Identity of a length token (a zero number or length, a length, a percentage); None for any other token."""
    unit = str(t.unit).lower() if t.unit is not None else ""
    if t.type == "number" or (t.type == "dimension" and unit in CSS_LENGTH_UNITS):
        value = float(str(t.value))
        if value == 0:
            return _ZERO
        return ("length", value, unit) if t.type == "dimension" else None
    if t.type == "percentage":
        return ("percentage", float(str(t.value)), "%")
    return None


def structural_keys(values: Iterable[str]) -> frozenset[LengthKey]:
    """Length keys of structural value strings (`"0"`, `"1px"` ...); a string that is no one length is skipped."""
    keys: set[LengthKey] = set()
    for text in values:
        tokens = value_tokens(component_values(text))
        key = length_key(tokens[0]) if len(tokens) == 1 else None
        if key is not None:
            keys.add(key)
    return frozenset(keys)


FONT_SIZE = "font-size"
_FONT_SIZE_NAMES = frozenset({FONT_SIZE, "fontSize"})
_FLOOR_KEYS = structural_keys(TOUCH_FONT_FLOORS)


def font_floor(prop: str, tokens: Sequence[CssValueToken]) -> CssValueToken | None:
    """The floor length of a `font-size` that is `max(16px, var(--x))` and nothing else, None for any other value."""
    if prop not in _FONT_SIZE_NAMES or len(tokens) != 1 or tokens[0].type != "function":
        return None
    if str(tokens[0].name).lower() != "max":
        return None
    arguments = [c for c in tokens[0].children if not (c.type == "literal" and c.value == ",")]
    floors = [a for a in arguments if length_key(a) in _FLOOR_KEYS]
    others = [a for a in arguments if a not in floors]
    uses = others and all(a.type == "function" and str(a.name).lower() == "var" for a in others)
    return floors[0] if len(floors) == 1 and uses else None
