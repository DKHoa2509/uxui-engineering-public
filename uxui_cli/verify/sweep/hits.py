"""Hits of `raw-literal-sweep` and the CSS text rules shared by every lexer (Story 6.9b; AD-10, AD-11).

A hit is one literal with its file position (1-based line, code point column), the condition that matched first
(`css`, `d`, `c`, `b`, `a`), the CSS property it was written for (empty when none) and the fact `snippet`. CSS text
(a CSS family file, a `<style>` block, a CSS-in-JS template, a declaration list or stylesheet string) is read with
`tinycss2`: every declaration value is looked at; a named colour counts in a colour-carrying property or a custom
property; a declaration holding a template substitution (`PLACEHOLDER`) is dynamic and gives no hit.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

import tinycss2

from ...config import CSS_COLOR_PROPERTIES, CSS_PROPERTY_NAMES
from ..adapters import (COLUMN_BASE, CUSTOM_PROPERTY_PREFIX, LINE_BASE, PLACEHOLDER, THEME_AT, Position, declared_name,
                        theme_content, value_tokens)
from ..css_literals import LengthKey, font_floor
from ..snippet import snippet_text
from ..source_limits import blocks_contents, stylesheet
from .literals import Literal, value_literals
from .platform_values import INITIAL_VALUE

MATCH_CSS, MATCH_D, MATCH_C, MATCH_B, MATCH_A = "css", "d", "c", "b", "a"
MATCH_RULES = (MATCH_CSS, MATCH_D, MATCH_C, MATCH_B, MATCH_A)  # AD-11 order: the first condition that matches
_KEBAB_NAME = re.compile(r"^-?[a-z][a-z0-9-]*$")


@dataclass(frozen=True)
class SweepHit:
    line: int
    column: int
    literal: str
    kind: str
    prop: str
    match_rule: str
    snippet: str
    token_refs: tuple[str, ...] | None = None
    platform: bool = False  # a color the platform wants written out (`platform_values.py`)


def shifted(line: int, column: int, start: Position) -> Position:
    """A position inside text that begins at `start` in the file, as a file position."""
    if line == LINE_BASE:
        return Position(start.line, start.column + column - COLUMN_BASE)
    return Position(start.line + line - LINE_BASE, column)


def index_position(text: str, index: int, start: Position) -> Position:
    """File position of the code point `index` of `text`, which begins at `start`."""
    newline = text.rfind("\n", 0, index)
    line = text.count("\n", 0, index) + LINE_BASE
    return shifted(line, index - newline if newline >= 0 else index + COLUMN_BASE, start)


def hit(lit: Literal, start: Position, prop: str, rule: str, snippet: str) -> SweepHit:
    at = shifted(lit.line, lit.column, start)
    return SweepHit(at.line, at.column, lit.text, lit.kind, prop, rule, snippet_text(snippet), lit.token_refs,
                    prop == INITIAL_VALUE)


def named_ok(prop: str) -> bool:
    return prop.startswith(CUSTOM_PROPERTY_PREFIX) or prop in CSS_COLOR_PROPERTIES or any(
        part in prop for part in ("color", "background", "border", "shadow", "outline", "fill", "stroke"))


def declaration_hits(nodes: Iterable[object], start: Position, structural: frozenset[LengthKey], rule: str,
                     out: list[SweepHit]) -> int:
    """Hits of tinycss2 declarations and nested rules; returns the number of parse errors."""
    errors = 0
    for d in nodes:
        kind = getattr(d, "type", "")
        if kind == "declaration":
            name = declared_name(d)
            value = tinycss2.serialize(getattr(d, "value")).strip()
            if PLACEHOLDER in name or PLACEHOLDER in value:
                continue  # dynamic: counted once for its template
            tokens = value_tokens(getattr(d, "value"))
            for lit in value_literals(tokens, structural, named=named_ok(name), in_functions=True,
                                      floor=font_floor(name, tokens)):
                out.append(hit(lit, start, name, rule, f"{name}: {value}"))
        elif kind in ("qualified-rule", "at-rule") and getattr(d, "content", None) is not None:
            content = getattr(d, "content")
            if getattr(d, "lower_at_keyword", "") == THEME_AT:  # `--color-*: initial` is a name here (the CSS adapter's)
                content = theme_content(content)
            errors += declaration_hits(tinycss2.parse_blocks_contents(content, skip_whitespace=True,
                                                                      skip_comments=True), start, structural, rule, out)
        elif kind == "error":
            errors += 1
    return errors


def stylesheet_hits(text: str, start: Position, structural: frozenset[LengthKey], rule: str) -> tuple[list[SweepHit],
                                                                                                    int]:
    """(hits, parse errors) of a stylesheet (CSS family file, `<style>` block)."""
    out: list[SweepHit] = []
    errors = declaration_hits(stylesheet(text), start,
                              structural, rule, out)
    return out, errors


def block_hits(text: str, start: Position, structural: frozenset[LengthKey], rule: str) -> tuple[list[SweepHit], int]:
    """(hits, parse errors) of declarations with nested rules (a CSS-in-JS template, a `style` attribute)."""
    out: list[SweepHit] = []
    errors = declaration_hits(blocks_contents(text), start,
                              structural, rule, out)
    return out, errors


def css_text_hits(text: str, start: Position, structural: frozenset[LengthKey]) -> list[SweepHit] | None:
    """AD-11 condition (a) for CSS text in a string: a declaration list (`prop: value; …`, lower-case kebab names,
    at least one colour- or length-carrying property or custom property) or a stylesheet (`selector { … }`); None
    when the text is neither."""
    stripped = text.strip()
    if "{" in stripped:
        rules = stylesheet(stripped)
        if rules and all(r.type == "qualified-rule" for r in rules):
            hits, errors = stylesheet_hits(text, start, structural, MATCH_A)
            return hits if not errors else None
        return None
    if ":" not in stripped:
        return None
    items = blocks_contents(stripped)
    names = [str(getattr(d, "lower_name", "")) for d in items if getattr(d, "type", "") == "declaration"]
    if (not names or len(names) != len(items) or not all(_KEBAB_NAME.match(n) for n in names)
            or not any(n in CSS_PROPERTY_NAMES or n.startswith(CUSTOM_PROPERTY_PREFIX) for n in names)):
        return None
    hits, _ = block_hits(text, start, structural, MATCH_A)
    return hits
