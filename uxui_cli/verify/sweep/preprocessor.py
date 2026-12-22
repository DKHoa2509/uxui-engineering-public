"""Raw values of CSS preprocessor statements for `lexer_css` (Story 6.9b; AD-11): what each statement of
`preprocessor_scan` gives. Pure.

- `name: value` (variables `$x:`/`@x:` count as custom properties): every piece of the value, for `name`. Before a
  `{` it is a selector (`a:hover {`) unless a space and a value follow the `:` (nested properties).
- Mixin calls (`@include m(…)`, `+m(…)`, `.m(…)`): their arguments, for no property. With a block only colours count:
  a length there is a breakpoint (`@include up(768px) { … }`), which `@media` may hold too.
- Defaults and settings (`@mixin`, `@function`, `@use … with (…)`, `@forward … with (…)`, Less `.m(@c: …) { … }`): the
  value of each parameter, for that variable. `@each`/`@return`: only the values of map entries.
- Other at-rules and selectors hold no value. A value with an interpolated piece is `unanalyzed` once; its other
  pieces are read.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Iterator

from ..adapters import COLUMN_BASE, LINE_BASE, Position
from ..css_literals import LengthKey
from .hits import MATCH_CSS, SweepHit, named_ok, shifted
from .literals import parse_value, value_literals
from .preprocessor_scan import BLOCK, Piece, Scan, Statement, scan_statements

_VARIABLE_MARKS = ("$", "@", "--")
# Linear: no two parts of a pattern can match the same character in two ways that both go on.
_NAME = re.compile(r"[$@]?(?:[\w-]|[#@$]\{[^{}]*\})+(?:\+_?)?")
_INCLUDE = re.compile(r"@include\b")
_CALL = re.compile(r"\+\s*[\w-]|[.#][\w\s.#>-]*\(")
_DEFINITION = re.compile(r"@(?:mixin|function|use|forward)\b|=\s*[\w-]|[.#][\w\s.#>-]*\(")
_MAP_HOLDER = re.compile(r"@(?:each|return)\b")
# Brackets of one piece past which it is not parsed (the value parser recurses): hand-written values nest a few.
MAX_PIECE_BRACKETS = 64


def _read_pieces(s: Statement, text: str) -> Iterator[tuple[Piece, str, bool, bool]]:
    """(piece, property, named colours count, lengths count) of each piece of the statement that holds a value."""
    if s.colon is not None:
        name = text[s.start:s.colon].strip().rsplit("\n", 1)[-1].strip()  # an unended line before it is not its name
        value = text[s.colon + 1:s.end]
        if _NAME.fullmatch(name) and (s.terminator != BLOCK or (value[:1].isspace() and not value.isspace())):
            named = name.startswith(_VARIABLE_MARKS) or named_ok(name.lower())
            yield from ((p, name, named, True) for p in s.pieces)
        return
    head = text[s.start:s.end].lstrip()
    has_block = s.terminator == BLOCK
    if _INCLUDE.match(head) or (not has_block and _CALL.match(head)):
        yield from ((p, "", False, not has_block) for p in s.pieces if p.depth)
    elif _DEFINITION.match(head):
        for p in s.pieces:
            key = text[slice(*p.key)].strip() if p.key is not None else ""
            if key or p.depth > 1:
                yield p, key if key.startswith(_VARIABLE_MARKS) else "", True, True
    elif _MAP_HOLDER.match(head):
        yield from ((p, "", False, True) for p in s.pieces if p.key is not None)


class _Reader:
    def __init__(self, scan: Scan, original: str, structural: frozenset[LengthKey]) -> None:
        self.text, self.structural = scan.text, structural
        self.lines = original.split("\n")
        self.starts = [0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.hits: list[SweepHit] = []
        self.unanalyzed: list[Position] = []

    def position(self, offset: int) -> Position:
        row = bisect_right(self.starts, offset) - 1
        return Position(row + LINE_BASE, offset - self.starts[row] + COLUMN_BASE)

    def statement(self, s: Statement) -> None:
        if s.tail:  # the arguments after a block argument: which call they belong to is not known
            self._not_read(s.pieces[0].start, s.end)
            return
        read = list(_read_pieces(s, self.text))
        skipped = [p for p, *_ in read if not self._parsable(p)]
        if skipped:
            self._not_read(s.colon + 1 if s.colon is not None else skipped[0].start, s.end)
        for p, prop, named, lengths in read:
            if self._parsable(p):
                self._literals(p, prop, named, lengths)

    def _parsable(self, p: Piece) -> bool:
        return not p.dynamic and (self.text.count("(", p.start, p.end)
                                  + self.text.count("[", p.start, p.end)) <= MAX_PIECE_BRACKETS

    def _not_read(self, start: int, end: int) -> None:
        self.unanalyzed.append(self.position(self._value_start(start, end)))

    def _value_start(self, start: int, end: int) -> int:
        value = self.text[start:end]
        return start + len(value) - len(value.lstrip())

    def _literals(self, p: Piece, prop: str, named: bool, lengths: bool) -> None:
        start = self.position(self._value_start(p.start, p.end))
        tokens = parse_value(self.text[p.start:p.end].strip())
        for lit in value_literals(tokens, self.structural, named=named, lengths=lengths):
            at = shifted(lit.line, lit.column, start)
            self.hits.append(SweepHit(at.line, at.column, lit.text, lit.kind, prop, MATCH_CSS,
                                      self.lines[at.line - LINE_BASE].strip(), lit.token_refs))


def preprocessor_hits(text: str, suffix: str,
                      structural: frozenset[LengthKey]) -> tuple[list[SweepHit], list[Position], bool]:
    """(hits, unanalyzed values, whether brackets, quotes or comments do not close) of one file."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n")
    if text.startswith("\ufeff"):  # a byte order mark is no part of the first name; it keeps its column
        text = " " + text[1:]
    scan = scan_statements(text, suffix)
    reader = _Reader(scan, text, structural)
    for statement in scan.statements:
        reader.statement(statement)
    return reader.hits, reader.unanalyzed, scan.recovered
