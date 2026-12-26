"""What is inside a JSX button or link that may name it (`control_names`; feedback on alpha.10, point 5). Pure.

Read with a stack, and only for the elements a name is asked of; an element inside an expression inside an element is one
call deeper, `MAX_NESTED` at most. A component's own text children are text (`<VisuallyHidden>Đóng</VisuallyHidden>`); a
component without any may render some: `unknown`.

An expression is named when every branch has static text. A value (`{label}`, `{t("close")}`) is `data`, unless its name says
that it draws or repeats something (`{icon}`, `{children}`, `{renderLabel()}`, `{items.map(…)}`): `unknown`, like an empty
branch and `{on && <Dot />}`.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from ..a11y_elements import Attributes, is_intrinsic
from ..control_names import (CONTENT_DATA, CONTENT_NAMED, CONTENT_NONE, CONTENT_UNKNOWN, hidden_from_names, names_itself,
                             strongest)
from .jsx_operands import operands
from .jsx_parse import SourceText

ELEMENT, SELF_CLOSING = "jsx_element", "jsx_self_closing_element"
_OPENING = "jsx_opening_element"
_TEXT, _REFERENCE = "jsx_text", "html_character_reference"
_SPACE_REFERENCES = frozenset({"&nbsp;", "&#160;", "&#32;"})
_QUOTED = frozenset({"string", "template_string"})
# Expressions that render nothing.
_EMPTY = frozenset({"null", "undefined", "true", "false", "comment"})
_WRAPPERS = frozenset({"parenthesized_expression", "as_expression", "satisfies_expression", "non_null_expression",
                       "await_expression"})
_FALLBACKS = frozenset({"||", "??"})
# Node -> its field that names the value.
_NAMED_BY = {"member_expression": "property", "subscript_expression": "object", "call_expression": "function"}
_IDENTIFIER = "identifier"
_DRAWN = re.compile(r"icon|svg|avatar|logo|glyph|symbol|spinner|image|picture|thumbnail|emoji|badge|^img|^render|^children$"
                    r"|^map$", re.IGNORECASE)
MAX_NESTED = 20

# The attributes of an opening tag, as the adapter writes them.
AttributesOf = Callable[[Any], Attributes]


def _operator(node: Any, src: SourceText) -> str:
    found = node.child_by_field_name("operator") if node.type == "binary_expression" else None
    return src.text(found) if found is not None else ""


def _inside(node: Any) -> Any:
    return next((c for c in node.named_children if c.type != "comment"), None)


def _quoted(node: Any, src: SourceText) -> str:
    """A string or template: static text names, a template of substitutions only is data."""
    if node.type == "string":
        return CONTENT_NAMED if src.inner(node)[0].strip() else CONTENT_NONE
    at, static = node.start_byte + 1, b""
    for sub in (c for c in node.named_children if c.type == "template_substitution"):
        static, at = static + src.bytes[at:sub.start_byte], sub.end_byte
    if (static + src.bytes[at:node.end_byte - 1]).strip():
        return CONTENT_NAMED
    return CONTENT_DATA if at > node.start_byte + 1 else CONTENT_NONE


def _value_name(node: Any, src: SourceText) -> str | None:
    """`close` of `{t.close}`, `t` of `{t("close")}`, `ICONS` of `{ICONS[kind]}`; None for no such value."""
    while node is not None and node.type in _NAMED_BY:
        node = node.child_by_field_name(_NAMED_BY[node.type])
        if node is not None and node.type == "property_identifier":
            return src.text(node)
    return src.text(node) if node is not None and node.type == _IDENTIFIER else None


def _branch(node: Any, src: SourceText, attributes_of: AttributesOf, nested: int) -> str:
    """What one branch of an expression renders."""
    if node.type in _EMPTY:
        return CONTENT_NONE
    if node.type in _QUOTED:
        return _quoted(node, src)
    if node.type == "number":
        return CONTENT_NAMED
    if node.type in (ELEMENT, SELF_CLOSING):
        return _read([node], src, attributes_of, nested + 1) if nested < MAX_NESTED else CONTENT_UNKNOWN
    if _operator(node, src) == "+":
        parts = operands(node, lambda n: [n.child_by_field_name("left"), n.child_by_field_name("right")]
                         if _operator(n, src) == "+" else None)
        return strongest([CONTENT_DATA, *(_quoted(p, src) for p in parts if p.type in _QUOTED)])
    name = _value_name(node, src)
    return CONTENT_UNKNOWN if name is None or _DRAWN.search(name) else CONTENT_DATA


def _expression(node: Any, src: SourceText, attributes_of: AttributesOf, nested: int) -> str:
    def choices(n: Any) -> list[Any] | None:
        if n.type in _WRAPPERS:
            return [_inside(n)]
        if n.type == "ternary_expression":
            return [n.child_by_field_name("consequence"), n.child_by_field_name("alternative")]
        return [n.child_by_field_name("left"), n.child_by_field_name("right")] if _operator(n, src) in _FALLBACKS else None

    found = {_branch(b, src, attributes_of, nested) for b in operands(_inside(node), choices)}
    if len(found) > 1 and CONTENT_NONE in found:
        return CONTENT_UNKNOWN  # an empty branch: nothing names the element then
    return next((s for s in (CONTENT_UNKNOWN, CONTENT_DATA, CONTENT_NAMED) if s in found), CONTENT_NONE)


def _tag(element: Any) -> Any:
    return element.named_children[0] if element.type == ELEMENT else element


def content_state(element: Any, src: SourceText, attributes_of: AttributesOf) -> str:
    """`CONTENT_*` of the children of `element` (a `jsx_element`; a self-closing one has none)."""
    return _read(list(element.named_children[1:]) if element.type == ELEMENT else [], src, attributes_of, 0)


def _read(stack: list[Any], src: SourceText, attributes_of: AttributesOf, nested: int) -> str:
    found = CONTENT_NONE
    while stack:
        node = stack.pop()
        state = CONTENT_NONE
        if node.type == _TEXT:
            state = CONTENT_NAMED if src.text(node).strip() else CONTENT_NONE
        elif node.type == _REFERENCE:
            state = CONTENT_NONE if src.text(node) in _SPACE_REFERENCES else CONTENT_NAMED
        elif node.type == "jsx_expression":
            state = _expression(node, src, attributes_of, nested)
        elif node.type in (ELEMENT, SELF_CLOSING):
            tag = _tag(node)
            name = tag.child_by_field_name("name") if tag.type in (_OPENING, SELF_CLOSING) else None
            attributes = attributes_of(tag) if name is not None else ()
            if not hidden_from_names(attributes, jsx=True):
                if name is not None:
                    state = names_itself(src.text(name), attributes, jsx=True)
                    if state == CONTENT_NONE and not is_intrinsic(src.text(name)):
                        state = CONTENT_UNKNOWN
                stack.extend(node.named_children[1:] if node.type == ELEMENT else ())
        if state == CONTENT_NAMED:
            return CONTENT_NAMED
        found = strongest((state, found))
    return found
