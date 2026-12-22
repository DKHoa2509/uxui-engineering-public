"""The CSS family lexer of `raw-literal-sweep` (Story 6.9b; AD-11; `matchRule` `css`). Pure.

`.css`, `.pcss`, `.postcss`: `tinycss2` (every declaration value, nested rules; a parse error makes the file
`PARSE_ERROR_RECOVERED`), plus the class strings of `@apply` (condition (b) positions, rule `css`). Preprocessor
files (`.scss`, `.sass`, `.less`, `.styl`, `.stylus`) are read statement by statement (`preprocessor.py`,
`preprocessor_scan.py`): each `name: value` (variables `$x:`/`@x:` count as custom properties; maps, values over several
lines, one-line rules) and each mixin call's arguments. An interpolation (`#{…}`, `@{…}`) is dynamic: the value is
`unanalyzed`. Brackets, quotes or comments that do not close make the file `PARSE_ERROR_RECOVERED`. These files are also `UNSUPPORTED` File UI (no Source adapter), so a run holding them in
scope is never `PASS` whatever this lexer reads.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import tinycss2

from ..adapters import Position
from ..css_literals import LengthKey
from .hits import MATCH_CSS, SweepHit, declaration_hits
from .preprocessor import preprocessor_hits
from .string_hits import b_hits

TINYCSS_SUFFIXES = frozenset({".css", ".pcss", ".postcss"})
_APPLY = "apply"


@dataclass
class CssSweep:
    hits: list[SweepHit] = field(default_factory=list)
    unanalyzed: list[Position] = field(default_factory=list)
    recovered: bool = False


def _apply_hits(rules: list[object], structural: frozenset[LengthKey], out: list[SweepHit]) -> None:
    for r in rules:
        if getattr(r, "type", "") == "at-rule" and getattr(r, "lower_at_keyword", "") == _APPLY:
            prelude = tinycss2.serialize(getattr(r, "prelude"))
            first = next((t for t in getattr(r, "prelude") if getattr(t, "type", "") != "whitespace"), None)
            if first is not None:
                start = Position(first.source_line, first.source_column)
                found = b_hits(prelude.strip(), start, structural)
                out.extend(SweepHit(h.line, h.column, h.literal, h.kind, h.prop, MATCH_CSS, h.snippet, h.token_refs)
                           for h in found)
        content = getattr(r, "content", None)
        if content is not None:
            _apply_hits(tinycss2.parse_blocks_contents(content, skip_whitespace=True, skip_comments=True),
                        structural, out)


def _tinycss(text: str, structural: frozenset[LengthKey]) -> CssSweep:
    out = CssSweep()
    rules = tinycss2.parse_stylesheet(text, skip_whitespace=True, skip_comments=True)
    errors = declaration_hits(rules, Position(1, 1), structural, MATCH_CSS, out.hits)
    _apply_hits(list(rules), structural, out.hits)
    out.recovered = errors > 0
    return out


def _preprocessor(text: str, suffix: str, structural: frozenset[LengthKey]) -> CssSweep:
    return CssSweep(*preprocessor_hits(text, suffix, structural))


def css_sweep(text: str, suffix: str, structural: frozenset[LengthKey]) -> CssSweep:
    return _tinycss(text, structural) if suffix in TINYCSS_SUFFIXES else _preprocessor(text, suffix, structural)
