"""CSS-in-JS templates whose tag has type arguments (`` styled.div<Props>`…` ``), for the JSX/TSX adapter and the sweep.

The pinned `tree-sitter-typescript` grammar has no such tagged template. What it makes of one depends on the types and
the place: two comparisons (`styled.div < Props > template`), a shift (`P<Q>>`), an arrow function, a call of an
`instantiation_expression`, an `ERROR` before the template. So the tree only gives the places: a `<` right after a style
tag, and a template right after a `>`. The text from one to the next must parse as type arguments in the same grammar
(`proved`). If it does not, the template is still returned, not proved, for the caller to count as not analyzed, unless
the text holds what no type can (`&&`, `==`, an assignment, an unmatched bracket): that is a real comparison
(`css.length < 5 && name > …`). Pure; each template looks at one `<` at most, so the work is linear.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from .jsx_parse import SourceText, parse_tree

BINARY, INSTANTIATION, TEMPLATE = "binary_expression", "instantiation_expression", "template_string"
# Nodes that can hold the `<` of a style tag.
OPENING_NODES = frozenset({BINARY, INSTANTIATION})
_OPEN, _CLOSE = "<", b">"
# A file without this holds no such template (`/`: a comment in between).
_CANDIDATE = re.compile(rb">\s*[`/]")
_COMMENT_START, _COMMENT_END = b"/*", b"*/"
_ALIAS = b"type _ = _<%s;"  # the type arguments as the source of one type alias, closing `>` included
_STRING = rb"'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`"
_MARK = re.compile(_STRING + rb"|=>|&&|\|\||\?\?|[=!<>]=|[=;(){}\[\]]")
_BRACKETS = {b"(": 1, b"{": 1, b"[": 1, b")": -1, b"}": -1, b"]": -1}
_AT_TOP_ONLY = frozenset({b"=", b";"})  # an object type may hold them


@dataclass(frozen=True)
class TypedTemplate:
    template: Any
    proved: bool


def _tag_before_open(node: Any, src: SourceText) -> tuple[int, Any] | None:
    """(offset after `<`, the expression just before it) of a comparison or an instantiation expression."""
    if node.type == INSTANTIATION:
        types = node.child_by_field_name("type_arguments")
        return (types.start_byte + len(_OPEN), node.named_children[0]) if types is not None else None
    operator, tag = node.child_by_field_name("operator"), node.child_by_field_name("left")
    if operator is None or src.text(operator) != _OPEN:
        return None
    while tag is not None and tag.type == BINARY:
        tag = tag.child_by_field_name("right")
    return (operator.end_byte, tag) if tag is not None else None


def _is_comparison(text: bytes) -> bool:
    """The text holds what type arguments cannot."""
    depth = 0
    for m in _MARK.finditer(text):
        mark = m.group()
        if mark in _BRACKETS:
            depth += _BRACKETS[mark]
            if depth < 0:
                return True
        elif mark in _AT_TOP_ONLY:
            if depth == 0:
                return True
        elif mark != b"=>" and mark[:1] not in b"'\"`":
            return True
    return depth != 0


def _are_type_arguments(text: bytes, grammar: str) -> bool:
    root = parse_tree(_ALIAS % text, grammar).root_node
    return not root.has_error and [c.type for c in root.named_children] == ["type_alias_declaration"]


def typed_templates(opening: Iterable[Any], templates: Iterable[Any], src: SourceText, grammar: str,
                    is_style_tag: Callable[[Any], bool]) -> list[TypedTemplate]:
    """The templates after `tag<…>`, in source order (`opening`: the `OPENING_NODES` of the file, `templates`: its
    `template_string` nodes, `is_style_tag`: a tag expression whose template is CSS)."""
    if not _CANDIDATE.search(src.bytes):
        return []
    found = (_tag_before_open(node, src) for node in opening)
    opens = sorted({at for at, tag in (f for f in found if f is not None) if is_style_tag(tag)})
    out: list[TypedTemplate] = []
    used = 0  # opens before this index belong to an earlier template
    for template in sorted(templates, key=lambda t: t.start_byte) if opens else ():
        index = bisect_right(opens, template.start_byte)
        if index <= used:
            continue
        text = src.bytes[opens[index - 1]:template.start_byte].rstrip()
        while text.endswith(_COMMENT_END) and _COMMENT_START in text:
            text = text[:text.rindex(_COMMENT_START)].rstrip()
        if not text.endswith(_CLOSE):
            continue
        used = index
        if not _is_comparison(text):
            out.append(TypedTemplate(template, _are_type_arguments(text, grammar)))
    return out
