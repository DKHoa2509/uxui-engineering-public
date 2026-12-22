"""Statements of a CSS preprocessor file (`.scss`, `.less`, `.sass`, `.styl`, `.stylus`) for `lexer_css`. Pure.

One pass over the text, token by token, never backwards: comments are blanked (positions kept), strings and
interpolations (`#{…}`, `@{…}`) are skipped whole, and the rest is cut into statements at `;`, `{`, `}` (indented
syntaxes: also at a line end that no `,` or `:` continues). A statement keeps its `pieces`: the parts of its values
between `,`, `;`, `:` and the parentheses of maps, argument lists and functions, without map keys, argument names and
function names, so a key `red` or a function `red(…)` is never read as a colour. A colour function or `url(…)` is part
of its piece. Brackets, quotes or comments that do not close make the scan `recovered`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ...config import CSS_COLOR_FUNCTIONS
from ..token_color import takes_colors_name

BLOCK, END = "{", ";"  # how a statement ended: `{` opened its block, or anything else
_INDENTED = frozenset({".sass", ".styl", ".stylus"})
_URL = "url"
_TOKEN = re.compile(r"\\.|[\w-]+\(?|[#@$]\{|//|/\*|[\"'`\n;{}(),:]", re.DOTALL)
_IN_STRING = re.compile(r"\\.|[\"'`\n]|#\{", re.DOTALL)
_IN_LESS_STRING = re.compile(r"\\.|[\"'`\n]|[#@]\{", re.DOTALL)
_IN_INTERPOLATION = re.compile(r"\\.|[\"'`{}]", re.DOTALL)
_QUOTES = frozenset("\"'`")
_NOT_NEWLINE = re.compile(r"[^\n]")
# After `name:` at a line end of an indented syntax: what the next line must look like to be a statement of its own
# (nested properties, a selector) and not the value.
_NEXT_STATEMENT = re.compile(r"\s*(?:[$@.&#>+%=*]|[\w-]+\s*:|\Z)")


@dataclass(frozen=True)
class Piece:
    start: int
    end: int
    depth: int  # open parentheses around it
    key: tuple[int, int] | None  # span of the map key or argument name before its `:`
    dynamic: bool  # holds an interpolation
    colors: bool = False  # inside a function that takes colours (`drop-shadow()`, a gradient): a colour name is one


@dataclass(frozen=True)
class Statement:
    start: int
    colon: int | None  # the first `:` outside parentheses
    end: int
    terminator: str
    pieces: tuple[Piece, ...]
    tail: bool  # what follows a block that stood inside parentheses


@dataclass
class _Paren:
    opaque: bool  # a colour function or `url(…)`: read as part of its piece
    url: bool = False
    colors: bool = False  # in a function that takes colours


@dataclass
class Scan:
    text: str  # comments blanked, line ends as `\n`
    statements: list[Statement] = field(default_factory=list)
    recovered: bool = False


class _Scanner:
    def __init__(self, text: str, suffix: str) -> None:
        self.text = text
        self.indented = suffix in _INDENTED
        self.in_string = _IN_LESS_STRING if suffix == ".less" else _IN_STRING
        self.out = Scan("")
        self.nested: list[str] = []  # open quotes and interpolation braces
        self.parens: list[_Paren] = []
        self.blocks: list[list[_Paren]] = []  # the parentheses open around each open block
        self.comments: list[tuple[int, int]] = []
        self.start = self.piece_at = 0
        self.colon: int | None = None
        self.pieces: list[Piece] = []
        self.tail = self.dynamic = False
        self.key: tuple[int, int] | None = None
        self.joins = ""  # `,` or `:` when nothing follows it yet: the next line belongs to the statement
        self._statement(0)

    def _statement(self, at: int) -> None:
        self.start, self.colon, self.pieces, self.tail = at, None, [], bool(self.parens)
        self.joins = ""
        self._piece(at)

    def _piece(self, at: int) -> None:
        self.piece_at, self.key, self.dynamic = at, None, False

    def _cut(self, end: int, resume: int) -> None:
        """End the piece at `end`; the next one begins at `resume`."""
        if self.dynamic or not (self.piece_at >= end or self.text[self.piece_at:end].isspace()):
            self.pieces.append(Piece(self.piece_at, end, len(self.parens), self.key, self.dynamic,
                                     bool(self.parens) and self.parens[-1].colors))
        self._piece(resume)

    def _finish(self, end: int, terminator: str) -> None:
        self._cut(end, end)
        if self.pieces:  # else it holds no value
            self.out.statements.append(Statement(self.start, self.colon, end, terminator, tuple(self.pieces),
                                                 self.tail))

    # --- tokens -----------------------------------------------------------------------------------------------

    def run(self) -> Scan:
        text, at = self.text, 0
        while True:
            pattern = _TOKEN
            if self.nested:
                pattern = self.in_string if self.nested[-1] in _QUOTES else _IN_INTERPOLATION
            m = pattern.search(text, at)
            if m is None:
                break
            if self.joins and text[at:m.start()].strip():
                self.joins = ""
            at = self._inside(m) if self.nested else self._token(m)
        self._finish(len(text), END)
        self.out.recovered = self.out.recovered or bool(self.nested or self.parens or self.blocks)
        self.out.text = self._blanked()
        return self.out

    def _inside(self, m: re.Match[str]) -> int:
        """One token of a string or an interpolation."""
        token, top = m.group(), self.nested[-1]
        if top in _QUOTES:
            if token == top:
                self.nested.pop()
            elif token == "\n":  # a string never spans lines: the quote was not closed
                self.nested.pop()
                self.out.recovered = True
                return m.start()
            elif token.endswith(BLOCK) and not token.startswith("\\"):
                self.nested.append(BLOCK)
                self.dynamic = True
        elif token == "}":
            self.nested.pop()
        elif token == BLOCK or token in _QUOTES:
            self.nested.append(token)
        return m.end()

    def _token(self, m: re.Match[str]) -> int:
        token, start, end = m.group(), m.start(), m.end()
        paren = self.parens[-1] if self.parens else None
        if token in ("//", "/*"):
            return end if paren is not None and paren.url else self._comment(token, start)
        if token == "\n":
            self._newline(start, end, paren)
            return end
        self.joins = ""
        if token in _QUOTES:
            self.nested.append(token)
        elif len(token) == 2 and token.endswith(BLOCK) and not token.startswith("\\"):
            self.nested.append(BLOCK)
            self.dynamic = True
        elif token.endswith("(") and not token.startswith("\\"):
            self._open(token[:-1].lower(), start, end, paren)
        elif token == ")":
            self._close(start, end)
        elif paren is not None and paren.url:
            pass  # `data:image/png;base64,…`
        elif token == BLOCK:
            self._finish(start, END if self.parens else BLOCK)
            self.blocks.append(self.parens)
            self.parens = []
            self._statement(end)
        elif token == "}":
            self._finish(start, END)
            self.out.recovered = self.out.recovered or bool(self.parens) or not self.blocks
            self.parens = self.blocks.pop() if self.blocks else []
            self._statement(end)
        elif paren is not None and paren.opaque:
            pass
        elif token == ";" and paren is None:
            self._finish(start, END)
            self._statement(end)
        elif token in ",;":
            self._cut(start, end)
            self.joins = ","
        elif token == ":":
            self._colon(start, end, paren)
        return end

    def _comment(self, token: str, start: int) -> int:
        close = self.text.find("\n" if token == "//" else "*/", start + len(token))
        if close < 0:
            end = len(self.text)
            self.out.recovered = self.out.recovered or token == "/*"
        else:
            end = close if token == "//" else close + len("*/")
        self.comments.append((start, end))
        return end

    def _open(self, name: str, start: int, end: int, paren: _Paren | None) -> None:
        if paren is not None and paren.opaque:
            self.parens.append(_Paren(True, paren.url))
        elif name == _URL or name in CSS_COLOR_FUNCTIONS:
            self.parens.append(_Paren(True, name == _URL))
        else:
            self._cut(start, end)
            self.parens.append(_Paren(False, colors=takes_colors_name(name) or (paren is not None and paren.colors)))

    def _close(self, start: int, end: int) -> None:
        if not self.parens:
            self.out.recovered = True
        elif self.parens[-1].opaque:
            self.parens.pop()
        else:
            self._cut(start, end)
            self.parens.pop()

    def _colon(self, start: int, end: int, paren: _Paren | None) -> None:
        if paren is None and self.colon is None:
            self.colon, self.pieces, self.joins = start, [], ":"
            self._piece(end)
        elif paren is not None and self.key is None:
            key = (self.piece_at, start)
            self._piece(end)
            self.key = key

    def _newline(self, start: int, end: int, paren: _Paren | None) -> None:
        if paren is not None:
            paren.url = False  # an unquoted address never spans lines: braces count again
        elif self.indented:
            if self.joins == ":" and not _NEXT_STATEMENT.match(self.text, end):
                self.joins = ","
            if self.joins != ",":
                self._finish(start, END)
                self._statement(end)

    def _blanked(self) -> str:
        parts: list[str] = []
        at = 0
        for start, end in self.comments:
            parts += (self.text[at:start], _NOT_NEWLINE.sub(" ", self.text[start:end]))
            at = end
        return "".join((*parts, self.text[at:]))


def scan_statements(text: str, suffix: str) -> Scan:
    return _Scanner(text, suffix).run()
