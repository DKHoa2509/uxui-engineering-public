"""What is inside a JSX button or link that may name it (`control_names`; feedback on alpha.10, point 5). Pure.

Read with a stack, never by recursion, and only for the elements a name is asked of. A component's own text children
are text (`<VisuallyHidden>Đóng</VisuallyHidden>`); a component without any may render some: `unknown`.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..a11y_elements import Attributes, is_intrinsic
from ..control_names import CONTENT_NAMED, CONTENT_NONE, CONTENT_UNKNOWN, hidden_from_names, names_itself
from .jsx_parse import SourceText

ELEMENT, SELF_CLOSING = "jsx_element", "jsx_self_closing_element"
_OPENING = "jsx_opening_element"
_TEXT, _REFERENCE = "jsx_text", "html_character_reference"
_SPACE_REFERENCES = frozenset({"&nbsp;", "&#160;", "&#32;"})
_QUOTED = frozenset({"string", "template_string"})
# Expressions that render nothing.
_EMPTY = frozenset({"null", "undefined", "true", "false", "comment"})

# The attributes of an opening tag, as the adapter writes them.
AttributesOf = Callable[[Any], Attributes]


def _expression(node: Any, src: SourceText) -> str:
    parts = [c for c in node.named_children if c.type != "comment"]
    if not parts or parts[0].type in _EMPTY:
        return CONTENT_NONE
    if parts[0].type in _QUOTED and "${" not in src.text(parts[0]):
        return CONTENT_NAMED if src.inner(parts[0])[0].strip() else CONTENT_NONE
    return CONTENT_UNKNOWN


def _tag(element: Any) -> Any:
    return element.named_children[0] if element.type == ELEMENT else element


def content_state(element: Any, src: SourceText, attributes_of: AttributesOf) -> str:
    """`CONTENT_*` of the children of `element` (a `jsx_element`; a self-closing one has none)."""
    found = CONTENT_NONE
    stack = list(element.named_children[1:]) if element.type == ELEMENT else []
    while stack:
        node = stack.pop()
        state = CONTENT_NONE
        if node.type == _TEXT:
            state = CONTENT_NAMED if src.text(node).strip() else CONTENT_NONE
        elif node.type == _REFERENCE:
            state = CONTENT_NONE if src.text(node) in _SPACE_REFERENCES else CONTENT_NAMED
        elif node.type == "jsx_expression":
            state = _expression(node, src)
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
        found = state if state != CONTENT_NONE else found
    return found
