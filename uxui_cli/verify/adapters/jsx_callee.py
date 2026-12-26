"""What a JS/TS call calls, for the JSX/TSX adapter and the sweep (Stories 6.3, 6.9b; AD-11). Pure.

A chain `z.object(…).object(…)…` is one call inside the callee of the next, so reading each callee from its own start
is quadratic: `callee` keeps what it found for every part of a chain (`SourceText.callees`), and `dotted_name` stops
after as many parts as the name looked for can have.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .jsx_parse import SourceText

IDENTIFIER, MEMBER, CALL = "identifier", "member_expression", "call_expression"
# The `styled-components` method whose arguments are props, not styles.
ATTRS_METHOD = "attrs"
_OPTIONAL_CHAIN = "optional_chain"
_STYLED = "styled"  # its members are tags: `styled.filter`, `styled.map`
# Methods of `String` and `Array`: `css.includes(s)` asks a text or a list, no CSS-in-JS library (feedback on alpha.12).
_TEXT_METHODS = frozenset({
    "at", "charAt", "charCodeAt", "codePointAt", "concat", "endsWith", "every", "filter", "find", "findIndex", "flat",
    "flatMap", "forEach", "includes", "indexOf", "join", "lastIndexOf", "localeCompare", "map", "match", "matchAll",
    "normalize", "padEnd", "padStart", "pop", "push", "reduce", "repeat", "replace", "replaceAll", "reverse", "search",
    "shift", "slice", "some", "sort", "splice", "split", "startsWith", "substr", "substring", "toLowerCase", "toString",
    "toUpperCase", "trim", "trimEnd", "trimStart", "unshift"})


@dataclass(frozen=True)
class Callee:
    """`styled.div.attrs(…)`: `root` `styled`, `last` `attrs` (the member called; None for a bare `css(…)`), `attrs`:
    `ATTRS_METHOD` is one of the members on the way."""

    root: str | None = None
    last: str | None = None
    attrs: bool = False


_UNKNOWN = Callee()


def callee(function: Any, src: SourceText) -> Callee:
    """The callee of a call: its members and calls down to the first identifier (`root` None: another expression)."""
    path: list[Any] = []
    node, found = function, None
    while node is not None:
        found = src.callees.get(node.id)
        if found is not None:
            break
        path.append(node)
        node = node.child_by_field_name("object" if node.type == MEMBER else "function") \
            if node.type in (MEMBER, CALL) else None
    found = found or _UNKNOWN
    for node in reversed(path):
        if node.type == IDENTIFIER:
            found = Callee(src.text(node))
        elif node.type == MEMBER:
            name = member_name(node, src)
            found = Callee(found.root, name or found.last, found.attrs or name == ATTRS_METHOD)
        src.callees[node.id] = found
    return found


def is_text_method(function: Any, found: Callee) -> bool:
    return function.type == MEMBER and found.last in _TEXT_METHODS and found.root != _STYLED


def member_name(member: Any, src: SourceText) -> str | None:
    prop = member.child_by_field_name("property")
    return src.text(prop) if prop is not None else None


def dotted_name(node: Any, src: SourceText, max_parts: int) -> str | None:
    """`tw.merge` of an identifier or of members without `?.`, whitespace left out; None for another expression or one
    of more than `max_parts` names."""
    names: list[str] = []
    while node is not None and node.type == MEMBER and len(names) < max_parts:
        if any(c.type == _OPTIONAL_CHAIN for c in node.children):
            return None
        names.append(member_name(node, src) or "")
        node = node.child_by_field_name("object")
    if node is None or node.type != IDENTIFIER or len(names) >= max_parts:
        return None
    return ".".join((src.text(node), *reversed(names)))
