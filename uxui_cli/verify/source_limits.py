"""How deeply nested a source file `verify` reads (audit 2026-12-22, items 26 and 30; AD-10, AD-11).

The readers of CSS values, nested blocks and class expressions call themselves once per nesting level, so a file nested
past the interpreter's recursion limit would stop the whole run. Every CSS text is therefore tokenized here
(`component_values`: `tinycss2`'s tokenizer is a loop) and its bracket depth measured before anything recursive reads
it; a reader of nested code checks its own depth (`check_code_depth`). Past the limit the file is refused
(`SourceRefused`): `NOT_RUN` / `SOURCE_FILE_REFUSED` by name (`workers.analyze`), never read as clean, and the other
files keep their results. Outside a file's analysis (a config string) it is an ordinary `INVALID_INPUT`.
"""
from __future__ import annotations

from typing import Any

import tinycss2

from ..kernel import InvalidError

INVALID_INPUT = "INVALID_INPUT"
# Brackets inside brackets that are read. Hand-written and generated CSS nests about ten; a reader spends up to three
# interpreter frames a level, so this stays well inside the limit of 1000 frames even deep in a call stack. More than
# `adapters.css_nesting.MAX_NESTING_DEPTH`, whose sheets are partly checked, not refused.
MAX_BRACKET_DEPTH = 100
TOO_DEEP_REASON = f"refused: brackets nested deeper than {MAX_BRACKET_DEPTH} levels"
BAD_NUMBER_REASON = "refused: a CSS number with too many digits"
_BLOCKS = frozenset({"{} block", "[] block", "() block"})


class SourceRefused(InvalidError):
    """A source text no reader may read; the message says why."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason, reason_code=INVALID_INPUT)


def _content(node: Any) -> list[Any] | None:
    if node.type == "function":
        return list(node.arguments)
    return list(node.content) if node.type in _BLOCKS else None


def component_values(text: str, *, skip_comments: bool = False) -> list[Any]:
    """The `tinycss2` component values of `text` (every `tinycss2` parser takes them in place of the text); raises
    `SourceRefused` when they nest deeper than `MAX_BRACKET_DEPTH`. Linear: each level is listed once."""
    try:
        nodes: list[Any] = tinycss2.parse_component_value_list(text, skip_comments=skip_comments)
    except ValueError as e:  # the interpreter's limit on the digits of an integer (`sys.get_int_max_str_digits`)
        raise SourceRefused(BAD_NUMBER_REASON) from e
    if text.count("(") + text.count("[") + text.count("{") <= MAX_BRACKET_DEPTH:
        return nodes
    level, depth = [nodes], 0
    while level:
        level = [inner for block in level for node in block if (inner := _content(node)) is not None]
        depth += 1 if level else 0
        if depth > MAX_BRACKET_DEPTH:
            raise SourceRefused(TOO_DEEP_REASON)
    return nodes


def stylesheet(text: str) -> list[Any]:
    """`tinycss2.parse_stylesheet` of a text within the limits, without comments and whitespace."""
    rules: list[Any] = tinycss2.parse_stylesheet(component_values(text, skip_comments=True), skip_comments=True,
                                                 skip_whitespace=True)
    return rules


def blocks_contents(text: str) -> list[Any]:
    """`tinycss2.parse_blocks_contents` likewise: the content of a `{}` block (declarations and nested rules)."""
    items: list[Any] = tinycss2.parse_blocks_contents(component_values(text, skip_comments=True), skip_comments=True,
                                                      skip_whitespace=True)
    return items


def declaration_list(text: str) -> list[Any]:
    """`tinycss2.parse_declaration_list` likewise: a `style` attribute."""
    items: list[Any] = tinycss2.parse_declaration_list(component_values(text, skip_comments=True), skip_comments=True,
                                                       skip_whitespace=True)
    return items


def check_code_depth(depth: int) -> None:
    """Refuse JS/TS code whose nested calls, objects or templates a reader follows deeper than `MAX_BRACKET_DEPTH`."""
    if depth > MAX_BRACKET_DEPTH:
        raise SourceRefused(TOO_DEEP_REASON)
