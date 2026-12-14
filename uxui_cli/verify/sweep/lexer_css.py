"""The CSS family lexer of `raw-literal-sweep` (Story 6.9b; AD-11; `matchRule` `css`). Pure.

`.css`, `.pcss`, `.postcss`: `tinycss2` (every declaration value, nested rules; a parse error makes the file
`PARSE_ERROR_RECOVERED`), plus the class strings of `@apply` (condition (b) positions, rule `css`). Preprocessor
files (`.scss`, `.sass`, `.less`, `.styl`, `.stylus`) are read line by line: each `name: value` line (variables
`$x:`/`@x:` count as custom properties) and each mixin call's arguments. An interpolation (`#{…}`, `@{…}`) is dynamic:
the value is `unanalyzed`. These files are also `UNSUPPORTED` File UI (no Source adapter), so a run holding them in
scope is never `PASS` whatever this lexer reads.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import tinycss2

from ..adapters import Position
from ..css_literals import LengthKey
from .hits import MATCH_CSS, SweepHit, declaration_hits, named_ok
from .literals import parse_value, value_literals
from .string_hits import b_hits

TINYCSS_SUFFIXES = frozenset({".css", ".pcss", ".postcss"})
_APPLY = "apply"
# Every pattern runs in linear time on one line (security review): the value is the rest of the line, its trailing
# `;` and spaces are cut in Python (`_tail`), never by a regex group that could backtrack over a run of spaces.
_DECLARATION = re.compile(r"^(\s*)([$@]?-{0,2}[A-Za-z_][\w-]*)(\s*:\s*)(.*)$")
_MIXIN_CALL = re.compile(r"^\s*(?:@include\s+|\+|\.)[\w-]+\s*\((.*)\)$")
_INTERPOLATION = re.compile(r"[#@$]\{")
_LINE_COMMENT = re.compile(r"(^|\s)//.*$")
_OPEN_COMMENT, _CLOSE_COMMENT = "/*", "*/"
_END = ";"
_VARIABLE_MARKS = ("$", "@", "--")


def _tail(line: str) -> str:
    """The line without its trailing spaces and one trailing `;` (with the spaces before it)."""
    out = line.rstrip()
    return out[:-len(_END)].rstrip() if out.endswith(_END) else out


def _blank_comments(line: str) -> str:
    """Each closed `/* … */` of the line turned to spaces (a linear scan, not a lazy regex tried at every `/*`)."""
    start = line.find(_OPEN_COMMENT)
    while start >= 0:
        end = line.find(_CLOSE_COMMENT, start + len(_OPEN_COMMENT))
        if end < 0:
            break
        end += len(_CLOSE_COMMENT)
        line = line[:start] + " " * (end - start) + line[end:]
        start = line.find(_OPEN_COMMENT, end)
    return line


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


def _preprocessor(text: str, structural: frozenset[LengthKey]) -> CssSweep:
    out = CssSweep()
    in_comment = False
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw
        if in_comment:
            end = line.find("*/")
            if end < 0:
                continue
            line = " " * (end + 2) + line[end + 2:]
            in_comment = False
        line = _blank_comments(line)
        if "/*" in line:
            line, in_comment = line[:line.index("/*")], True
        line = _LINE_COMMENT.sub("", line)
        if line.rstrip().endswith(("{", ",")):
            continue  # a selector
        decl = _DECLARATION.match(line)
        if decl is not None and not _tail(decl.group(4)):
            continue  # `name:` with no value
        if decl is not None:
            name, value = decl.group(2).lower(), _tail(decl.group(4))
            at = len(decl.group(1)) + len(decl.group(2)) + len(decl.group(3))
            named = name.startswith(_VARIABLE_MARKS) or named_ok(name)
        else:
            call = _MIXIN_CALL.match(_tail(line))
            if call is None:
                continue
            value, at, named = call.group(1), call.start(1), False
        if _INTERPOLATION.search(value):
            out.unanalyzed.append(Position(number, at + 1))
            continue
        lead = len(value) - len(value.lstrip())
        for lit in value_literals(parse_value(value.strip()), structural, named=named):
            out.hits.append(SweepHit(number, at + lead + lit.column, lit.text, lit.kind,
                                     decl.group(2) if decl is not None else "", MATCH_CSS, raw.strip(),
                                     lit.token_refs))
    return out


def css_sweep(text: str, suffix: str, structural: frozenset[LengthKey]) -> CssSweep:
    return _tinycss(text, structural) if suffix in TINYCSS_SUFFIXES else _preprocessor(text, structural)
