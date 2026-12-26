"""Classes of a Vue or Alpine class binding in an HTML page (`:class`, `v-bind:class`, `x-bind:class`; FR-22; AD-11).

The value is a JS expression: it is parsed with the JSX/TSX adapter's grammar and read like the argument of a
class-merge call (strings, both branches of `?:`, the keys of an object, array items). A part that is not static is
one `unanalyzed-expression`; a value that is no expression, or that holds a character reference (its positions would
not be those of the page), is one for the whole value. Raises `AdapterDependencyMissing` when the parser is missing.
"""
from __future__ import annotations

import html
from dataclasses import replace
from typing import TypeVar

from ...config import DEFAULT_CLASS_MERGE_FUNCTIONS
from ..facts import UNANALYZED_EXPRESSION, ClassTokenFact, Diagnostic, Fact
from ..snippet import snippet_text
from .class_tokens import DIAGNOSTIC_SNIPPET_MAX, UNANALYZED_MESSAGE
from .jsx_class import ClassReader
from .jsx_parse import COLUMN_BASE, LINE_BASE, TYPESCRIPT_GRAMMAR, Position, SourceText, parse_tree

CLASS_BINDINGS = frozenset({":class", "v-bind:class", "x-bind:class"})
# Parentheses make `{ 'p-4': on }` an object, not a block.
_OPEN, _CLOSE = "(", ")"
_Placed = TypeVar("_Placed", Fact, Diagnostic)


def _placed(item: _Placed, start: Position) -> _Placed:
    """`item`, read from `(value)`, at its place in a page where the value begins at `start`."""
    if item.line == LINE_BASE:
        return replace(item, line=start.line, column=start.column + item.column - COLUMN_BASE - len(_OPEN))
    return replace(item, line=start.line + item.line - LINE_BASE)


def binding_classes(value: str, file: str, start: Position, element_id: int) -> tuple[list[Fact], list[Diagnostic]]:
    """(`class_token` facts, diagnostics) of the value of one class binding, which begins at `start` in the page."""
    if not value.strip():
        return [], []
    whole = [Diagnostic(UNANALYZED_EXPRESSION, file, start.line, start.column,
                        snippet_text(value[:DIAGNOSTIC_SNIPPET_MAX]), UNANALYZED_MESSAGE)]
    if html.unescape(value) != value:
        return [], whole
    src = SourceText(_OPEN + value + _CLOSE)
    root = parse_tree(src.bytes, TYPESCRIPT_GRAMMAR).root_node
    if root.has_error or root.named_child_count != 1 or root.named_children[0].type != "expression_statement":
        return [], whole
    reader = ClassReader(src, file, DEFAULT_CLASS_MERGE_FUNCTIONS, root)
    reader.merge_arg("", 0, root.named_children[0].named_children[0], element_id)
    facts = [_placed(f, start) for f in reader.facts if isinstance(f, ClassTokenFact)]
    return list(facts), [_placed(d, start) for d in reader.diagnostics]
