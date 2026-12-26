"""Marks of a template language in an HTML file (`{{ x }}`, `{% if %}`, `<% %>`, `<?php ?>`; plan alpha.13, 1c), replaced
before the page is parsed. Pure.

Every replacement keeps its length and its line breaks, so lines and columns stay right, and takes the quotes inside a mark
away (`class="a {% if x == "b" %}c{% endif %}"` is one attribute).

- A control mark (a branch, a loop, their ends, a comment) is spaces: the text of every branch is read.
- Any other mark writes something nobody here knows (`{{ x }}`, `{% include %}`, `{% trans %}`, `{% block %}`): `HOLE`
  characters. So is a control mark inside a word (`text-{% if a %}red{% endif %}-500`).

A replacement never hides markup: a mark with a tag inside stays as written, and so does one that carries `class="…"` or
`style="…"`, which is counted as not read. `html.py` compares the tags of both readings and keeps the one with more.

One pass; the next closer and the next tag are remembered, never looked for twice, so the time grows with the text only
(a page can hold a million openers and no closer).
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

# U+FFFC OBJECT REPLACEMENT CHARACTER: stands for what a mark writes. No class, name or ID holds it by itself.
HOLE = "\ufffc"
_CLOSERS = {"{{{": "}}}", "{{": "}}", "{%": "%}", "{#": "#}", "<%": "%>", "<?php": "?>", "<?=": "?>"}
_OPENER = re.compile(r"\{\{|\{%|\{#|<%|<\?php\b|<\?=")
_TAG_START = re.compile(r"<[A-Za-z/!]")
_STYLED = re.compile(r"""\b(?:class|className|style)[ \t]*=[ \t]*["']""")
_NOT_BREAK = re.compile(r"[^\r\n]")
# The word a mark begins with: `{%- if`, `{{~#each`, `{{/if`, `{{^`, `{{!`, `<%- else`.
_WORD = re.compile(r"(?:\{\{\{?|\{%|<%|<\?php)[-+~]?\s*([#/^!>]?)\s*([\w-]*)")
_BRANCHES = frozenset({"if", "ifequal", "ifnotequal", "ifchanged", "unless", "case", "switch", "with"})
_SEPARATORS = frozenset({"else", "elif", "elsif", "elseif", "when", "empty"})
_LOOPS = frozenset({"for", "foreach", "range", "each", "let", "comment"})
_GO_OPENERS = frozenset({"if", "range", "with", "define", "block"})
_END = "end"
_CODE_BRANCH = re.compile(r"\b(?:if|else|elsif|elseif|unless|case|when|switch)\b")
_CODE_SEPARATOR = re.compile(r"\b(?:else|elsif|elseif|when)\b")
# What ends a word around a mark.
_EDGE = frozenset(" \t\r\n\f\"'<>=`")

_CONTROL, _SEPARATOR, _VALUE = "control", "separator", "value"


@dataclass
class _Mark:
    start: int
    end: int
    role: str
    branch: bool = False  # chooses between texts: an ID on both sides is not there twice


@dataclass(frozen=True)
class Marks:
    """`text` with its marks replaced; `unread`: offsets of marks whose own classes or styles were not read; `branches`:
    offsets of the marks that choose between texts."""

    text: str
    unread: tuple[int, ...] = ()
    branches: tuple[int, ...] = ()


class _Next:
    """The next place of something at or after a position; positions are asked for in rising order."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._at: dict[str, int] = {}

    def closer(self, closer: str, pos: int) -> int:
        if self._at.get(closer, -1) < pos:
            found = self._text.find(closer, pos)
            self._at[closer] = len(self._text) if found < 0 else found
        return self._at[closer]

    def tag(self, pos: int) -> int:
        if self._at.get("<", -1) < pos:
            m = _TAG_START.search(self._text, pos)
            self._at["<"] = len(self._text) if m is None else m.start()
        return self._at["<"]


class _Roles:
    """What each mark does; `{{ end }}` ends a Go block only where one is open (elsewhere it is a value called `end`)."""

    def __init__(self) -> None:
        self._go_open = 0

    def of(self, opener: str, mark: str) -> tuple[str, bool]:
        if opener == "{#":
            return _CONTROL, False
        if opener in ("<?php", "<?="):
            return _VALUE, opener == "<?php" and _CODE_BRANCH.search(mark) is not None
        if opener == "<%":
            return self._code(mark)
        m = _WORD.match(mark)
        sign, word = (m.group(1), m.group(2)) if m is not None else ("", "")
        return self._block(word) if opener == "{%" else self._braces(sign, word, mark)

    @staticmethod
    def _code(mark: str) -> tuple[str, bool]:
        """`<% … %>`; `<%= x %>` and `<%- x %>` write, but `<%- if x -%>` is ERB's branch without a space in front."""
        branch = _CODE_BRANCH.search(mark) is not None
        m = _WORD.match(mark)
        word = m.group(2) if m is not None else ""
        if mark[2:3] == "=" or (mark[2:3] == "-" and word not in _BRANCHES | _SEPARATORS | _LOOPS | {_END}):
            return _VALUE, False
        return (_SEPARATOR if _CODE_SEPARATOR.search(mark) else _CONTROL), branch

    @staticmethod
    def _block(word: str) -> tuple[str, bool]:
        if word in _SEPARATORS:
            return _SEPARATOR, True
        if word in _BRANCHES:
            return _CONTROL, True
        return (_CONTROL if word in _LOOPS or word.startswith(_END) else _VALUE), False

    def _braces(self, sign: str, word: str, mark: str) -> tuple[str, bool]:
        if sign == ">":
            return _VALUE, False
        if sign == "^":
            return _SEPARATOR, True
        if sign in ("/", "!"):
            return _CONTROL, False
        if sign == "#":  # `{{#if x}}`, `{{#items}}`; `{{#link-to "a"}}` is a helper that writes
            section = re.fullmatch(r"\{\{\{?[-~]?\s*#\s*[\w.-]+\s*[-~]?\}\}\}?", mark) is not None
            if word in _BRANCHES or section:
                return _CONTROL, True
            return (_CONTROL if word in _LOOPS else _VALUE), False
        if word == "else":
            return _SEPARATOR, True
        if word == _END and self._go_open:
            self._go_open -= 1
            return _CONTROL, False
        if word in _GO_OPENERS and mark.rstrip("}-~ \t\r\n") != mark[:mark.find(word) + len(word)]:  # not `{{ block }}`
            self._go_open += 1
            return (_CONTROL if word in _BRANCHES | _LOOPS else _VALUE), word in _BRANCHES
        return _VALUE, False


def _marks(text: str, unread: list[int]) -> Iterator[_Mark]:
    ahead, roles, pos = _Next(text), _Roles(), 0
    while (m := _OPENER.search(text, pos)) is not None:
        opener, start = m.group(), m.start()
        if opener == "{{" and text.startswith("{{{", start) and ahead.closer("}}}", start + 3) < len(text):
            opener = "{{{"
        inside, closer = start + len(opener), _CLOSERS[opener]
        found = ahead.closer(closer, inside)
        if found == len(text) or ahead.tag(inside) < found:
            pos = m.end()  # not closed, or markup inside: the text stays, a mark further on is still found
            continue
        end = pos = found + len(closer)
        mark = text[start:end]
        role, branch = roles.of(opener, mark)
        if _STYLED.search(mark):
            unread.append(start)
        else:
            yield _Mark(start, end, role, branch)


def _glued(text: str, run: list[_Mark]) -> bool:
    """Whether the marks of `run`, which touch each other, stand inside a word: the text on both sides is one word."""
    before, after = text[run[0].start - 1:run[0].start], text[run[-1].end:run[-1].end + 1]
    return bool(before and after) and before not in _EDGE and after not in _EDGE and all(
        m.role == _CONTROL for m in run)


def _write(text: str, run: list[_Mark], out: list[str]) -> None:
    word = _glued(text, run)
    for mark in run:
        out.append(_NOT_BREAK.sub(HOLE if word or mark.role == _VALUE else " ", text[mark.start:mark.end]))


def blank(text: str) -> Marks:
    """`text` with its marks replaced (module text)."""
    out: list[str] = []
    unread: list[int] = []
    branches: list[int] = []
    run: list[_Mark] = []
    done = 0
    for mark in _marks(text, unread):
        if mark.branch:
            branches.append(mark.start)
        if run and run[-1].end != mark.start:
            _write(text, run, out)
            done, run = run[-1].end, []
        if not run:
            out.append(text[done:mark.start])
        run.append(mark)
    if not run:
        return Marks(text, tuple(unread), tuple(branches))
    _write(text, run, out)
    out.append(text[run[-1].end:])
    return Marks("".join(out), tuple(unread), tuple(branches))
