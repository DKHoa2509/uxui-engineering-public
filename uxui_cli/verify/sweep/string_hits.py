"""Hits of one static string value by AD-11 condition (Story 6.9b): (c) a value written for a CSS property or style
prop, (b) a class string with arbitrary values, (a) a whole value. Shared by the JS/TS and markup lexers. Pure."""
from __future__ import annotations

import re

from ...config import NOT_COLOR_ATTRIBUTES
from ..adapters import Position
from ..css_literals import FONT_SIZE, LengthKey, font_floor
from .hits import MATCH_A, MATCH_B, MATCH_C, SweepHit, css_text_hits, hit, index_position
from .literals import Literal, named_color_only, parse_value, value_literals, whole_value

# One class token with an arbitrary value or property: `bg-[#123456]`, `hover:w-[12px]`, `[color:#f00]`, `!p-[3px]`.
_ARBITRARY = re.compile(r"\[([^\[\]\s]+)\]")
_ARBITRARY_PROPERTY = re.compile(r"-?[a-z][a-z-]*")
# Condition (a) needs a hash, a function or a digit (a named colour never counts there): a cheap pre-filter.
_A_CANDIDATE = re.compile(r"[#(0-9]")
_SPACE_IN_CLASS = "_"  # Tailwind writes a space of an arbitrary value as `_`


def _at(lit: Literal, text: str, start: Position, prop: str, rule: str) -> SweepHit:
    """A literal `parse_value` found in `text.strip()`, placed in the file."""
    lead = len(text) - len(text.lstrip())
    base = hit(lit, start, prop, rule, f"{prop}: {text.strip()}" if prop else text.strip())
    if lit.line != 1:
        return base
    at = index_position(text, lead + lit.column - 1, start)
    return SweepHit(at.line, at.column, base.literal, base.kind, base.prop, rule, base.snippet, base.token_refs)


def c_hits(text: str, start: Position, prop: str, structural: frozenset[LengthKey]) -> list[SweepHit]:
    """(c): every colour and length of the value; a named colour only as the whole value."""
    tokens = parse_value(text.strip())
    return [_at(lit, text, start, prop, MATCH_C)
            for lit in value_literals(tokens, structural, named=named_color_only(tokens), floor=font_floor(prop, tokens))]


def b_hits(text: str, start: Position, structural: frozenset[LengthKey]) -> list[SweepHit]:
    """(b): literals inside the brackets of arbitrary class values and properties."""
    out: list[SweepHit] = []
    for m in _ARBITRARY.finditer(text) if "[" in text else ():
        inner = m.group(1).replace(_SPACE_IN_CLASS, " ")
        prop, sep, value = inner.partition(":")
        named_prop = bool(sep) and bool(_ARBITRARY_PROPERTY.fullmatch(prop))
        content = value if named_prop else inner
        offset = m.start(1) + (len(prop) + 1 if named_prop else 0)
        tokens = parse_value(content)
        # `text-[max(16px,var(--x))]` and `[font-size:…]` set the font size.
        floor = font_floor(prop if named_prop else FONT_SIZE, tokens)
        for lit in value_literals(tokens, structural, named=named_prop and named_color_only(tokens), floor=floor):
            at = index_position(text, offset + lit.column - 1, start)
            out.append(SweepHit(at.line, at.column, lit.text, lit.kind, prop if named_prop else "", MATCH_B,
                                m.group(0), lit.token_refs))
    return out


def a_hits(text: str, start: Position, structural: frozenset[LengthKey]) -> list[SweepHit]:
    """(a): a whole value of colours, lengths and CSS keywords, a declaration list or a stylesheet."""
    if not _A_CANDIDATE.search(text):
        return []
    tokens = parse_value(text.strip())
    if whole_value(tokens):
        return [_at(lit, text, start, "", MATCH_A) for lit in value_literals(tokens, structural, named=False)]
    return css_text_hits(text, start, structural) or []


def string_hits(text: str, start: Position, name: str | None, in_c: bool,
                structural: frozenset[LengthKey]) -> list[SweepHit]:
    """Hits of one static string at the first condition that matches (`in_c`: (c) applies; `name`: the key or
    attribute holding it; `href`/`id`/`for`/`htmlFor`/`to` values are never colours)."""
    if name in NOT_COLOR_ATTRIBUTES:
        return []
    found = c_hits(text, start, name or "", structural) if in_c else []
    return found or b_hits(text, start, structural) or a_hits(text, start, structural)
