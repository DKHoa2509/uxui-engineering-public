"""Colour and length literals of CSS values for `raw-literal-sweep` (Story 6.9b; AD-11). Pure: works on the value
tokens `adapters.value_tokens` gives (positions relative to the text parsed); never decides what is a valid token.

A colour function whose every colour channel is `var(--…)` (any literal alpha after `/`), or a `color-mix()` whose
every colour input is `var(--…)` or `transparent` with at least one `var()`, is kept as a literal with `token_refs`:
the custom properties it reads. So is a relative colour that keeps every channel of a `var(--…)` (`token_color.py`,
`rgb(from var(--x) r g b / 50%)`). The Check (`checks/raw_literal_sweep.py`) decides at its boundary whether those are
valid tokens (then it is token use, no Issue) or not (then a hit).
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from ...config import (CSS_COLOR_FUNCTIONS, CSS_LENGTH_UNITS, CSS_NAMED_COLORS, CSS_VALUE_KEYWORDS,
                       HEX_COLOR_LENGTHS, NOT_COLOR_KEYWORDS)
from ..adapters import value_tokens
from ..css_literals import LengthKey, length_key, literal_text
from ..facts import CssValueToken
from ..source_limits import component_values
from ..token_color import relative_token, takes_colors

COLOR = "color"
LENGTH = "length"
_VAR = "var"
_COLOR_MIX = "color-mix"
_COLOR_FN = "color"
_SLASH = "/"
_COMMA = ","
_HEX = frozenset("0123456789abcdefABCDEF")
# Tokens a value made only of lengths, colours, numbers and keywords may hold besides those (AD-11 condition (a)).
_PLAIN_TYPES = frozenset({"number", "percentage"})
_SEPARATORS = frozenset({_COMMA, _SLASH})


@dataclass(frozen=True)
class Literal:
    """One colour or length literal: position relative to the parsed text, canonical text, kind, and the custom
    properties of a token-shaped colour function (None: a plain literal)."""

    line: int
    column: int
    text: str
    kind: str
    token_refs: tuple[str, ...] | None = None


def parse_value(text: str) -> tuple[CssValueToken, ...]:
    return value_tokens(component_values(text))


def is_hex_color(t: CssValueToken) -> bool:
    value = str(t.value)
    return t.type == "hash" and len(value) in HEX_COLOR_LENGTHS and all(c in _HEX for c in value)


def _name(t: CssValueToken) -> str:
    return str(t.name or "").lower()


def _var_ref(t: CssValueToken) -> str | None:
    if t.type == "function" and _name(t) == _VAR and t.children and t.children[0].type == "ident":
        return str(t.children[0].value)
    return None


def _groups(children: Sequence[CssValueToken]) -> list[list[CssValueToken]]:
    out: list[list[CssValueToken]] = [[]]
    for c in children:
        if c.type == "literal" and c.value == _COMMA:
            out.append([])
        else:
            out[-1].append(c)
    return out


def token_refs(fn: CssValueToken) -> tuple[str, ...] | None:
    """Custom properties of a token-shaped colour function (see the module text), None when it is a plain literal."""
    name = _name(fn)
    if name == _COLOR_MIX:
        refs: list[str] = []
        for group in _groups(fn.children)[1:]:
            colors = [c for c in group if c.type != "percentage"]
            ref = _var_ref(colors[0]) if len(colors) == 1 else None
            if ref is not None:
                refs.append(ref)
            elif not (len(colors) == 1 and colors[0].type == "ident" and str(colors[0].value).lower() == "transparent"):
                return None
        return tuple(refs) or None
    kept = relative_token(fn)
    if kept is not None:
        ref = _var_ref(kept)
        return (ref,) if ref is not None else None
    channels: list[CssValueToken] = []
    for c in fn.children:
        if c.type == "literal" and c.value == _SLASH:
            break  # alpha: any literal, `<alpha-value>`
        if not (c.type == "literal" and c.value == _COMMA):
            channels.append(c)
    if name == _COLOR_FN and channels and channels[0].type == "ident":
        channels = channels[1:]  # colour space
    refs = [_var_ref(c) for c in channels]
    return tuple(r for r in refs if r is not None) if refs and all(r is not None for r in refs) else None


def _raw_length(t: CssValueToken, structural: frozenset[LengthKey]) -> bool:
    key = length_key(t)
    return (t.type == "dimension" and str(t.unit).lower() in CSS_LENGTH_UNITS and key is not None
            and key not in structural)


def value_literals(tokens: Sequence[CssValueToken], structural: frozenset[LengthKey], *, named: bool = True,
                   lengths: bool = True, in_functions: bool = False,
                   floor: CssValueToken | None = None) -> Iterator[Literal]:
    """Every colour literal (named keywords only when `named`; with `in_functions`, a CSS text, also inside a function
    that takes colours: `drop-shadow()`, a gradient) and raw length (when `lengths`, not `floor`: `css_literals.font_floor`) of a CSS value."""
    for t in tokens:
        if is_hex_color(t):
            yield Literal(t.line, t.column, literal_text(t), COLOR)
        elif t.type == "function" and _name(t) in CSS_COLOR_FUNCTIONS:
            yield Literal(t.line, t.column, literal_text(t), COLOR, token_refs(t))
        elif t.type == "ident" and named and str(t.value).lower() in CSS_NAMED_COLORS:
            yield Literal(t.line, t.column, str(t.value).lower(), COLOR)
        elif lengths and t is not floor and _raw_length(t, structural):
            yield Literal(t.line, t.column, literal_text(t), LENGTH)
        elif t.children:
            yield from value_literals(t.children, structural, lengths=lengths, in_functions=in_functions, floor=floor,
                                      named=named or (in_functions and takes_colors(t)))


def whole_value(tokens: Sequence[CssValueToken]) -> bool:
    """AD-11 condition (a) for a value: one colour, one length, or only lengths, colours, numbers and CSS keywords
    (`1px solid #ccc`), holding at least one colour or length."""
    seen = False
    for t in tokens:
        if is_hex_color(t) or (t.type == "function" and _name(t) in CSS_COLOR_FUNCTIONS):
            seen = True
        elif t.type == "dimension" and str(t.unit).lower() in CSS_LENGTH_UNITS:
            seen = True
        elif t.type in _PLAIN_TYPES or (t.type == "literal" and t.value in _SEPARATORS):
            continue
        elif t.type == "ident" and (str(t.value).lower() in CSS_VALUE_KEYWORDS
                                    or str(t.value).lower() in CSS_NAMED_COLORS
                                    or str(t.value).lower() in NOT_COLOR_KEYWORDS):
            continue
        else:
            return False
    return seen


def named_color_only(tokens: Sequence[CssValueToken]) -> bool:
    """The whole value is one named colour keyword (AD-11: condition (c) for a named colour)."""
    return len(tokens) == 1 and tokens[0].type == "ident" and str(tokens[0].value).lower() in CSS_NAMED_COLORS
