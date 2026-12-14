"""Literal text and length keys of CSS value tokens (Story 6.9; FR-25; AD-10; audit CT-20).

`literal_text`: the canonical text of one value token (`#ABC` -> `#abc`, `1.0px` -> `1px`), the `literal` of an Issue
on that token, and the form an exception register `value` is compared in (`canonical_literal`). `length_key`: the
identity of a length token for the structural values of `checks.raw-length-value.structuralValues` (`0`, `0px` and
`0rem` are one zero length; `1px`, `-1px`, `100%` are themselves). Pure; parses only the strings it is given.
"""
from __future__ import annotations

from collections.abc import Iterable

import tinycss2

from .adapters import value_tokens
from .facts import CssValueToken

# Length units of a raw design length (alpha.1 list of `css-design-values`).
LENGTH_UNITS = ("px", "rem", "em", "pt", "cm", "mm", "in", "pc", "q")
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
    return " ".join(literal_text(t) for t in value_tokens(tinycss2.parse_component_value_list(text)))


def length_key(t: CssValueToken) -> LengthKey | None:
    """Identity of a length token (a zero number or length, a length, a percentage); None for any other token."""
    unit = str(t.unit).lower() if t.unit is not None else ""
    if t.type == "number" or (t.type == "dimension" and unit in LENGTH_UNITS):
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
        tokens = value_tokens(tinycss2.parse_component_value_list(text))
        key = length_key(tokens[0]) if len(tokens) == 1 else None
        if key is not None:
            keys.add(key)
    return frozenset(keys)
