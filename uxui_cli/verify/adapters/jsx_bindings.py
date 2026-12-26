"""Local constants of a JS/TS file whose value is an object literal (feedback on alpha.10, point 14). Pure.

`const opens = { 'aria-expanded': open }` then `<button {...opens}>`: the props are read as if they were written on the
element. A name is followed only when every binding of that name in the file is a `const` with an object literal (or a
choice between object literals) of static keys (`entries`), or with a function (`function_text`): a parameter, a `let`, a destructured name or an import of the same name,
in whatever scope, makes it unknown, so a shadowed constant is never mistaken for the one used.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from .jsx_operands import operands
from .jsx_parse import SourceText, walk

_WRAPPERS = frozenset({"parenthesized_expression", "as_expression", "satisfies_expression"})
_IDENTIFIERS = frozenset({"identifier", "shorthand_property_identifier_pattern"})
# Nodes that bind the identifiers inside them. An identifier of a default value is taken for a binding too: safe.
_PATTERNS = frozenset({"object_pattern", "array_pattern", "required_parameter", "optional_parameter", "rest_pattern",
                       "import_clause", "catch_clause"})
_DECLARED = frozenset({"function_declaration", "class_declaration", "generator_function_declaration", "enum_declaration"})
_FUNCTIONS = frozenset({"arrow_function", "function_expression"})

Entry = tuple[str, Any]
Prop = tuple[str, str, Any]  # name, value as an expression, node
# A constant with more props or text than this is not followed: it is copied at every element that spreads it.
MAX_CONSTANT_PROPS = 64
MAX_CONSTANT_CHARS = 4096


def _choices(node: Any) -> list[Any] | None:
    if node is None:
        return None
    if node.type in _WRAPPERS:
        inner = next((c for c in node.named_children if c.type != "comment"), None)
        return [inner] if inner is not None else None
    if node.type == "ternary_expression":
        return [node.child_by_field_name("consequence"), node.child_by_field_name("alternative")]
    return None


class LocalObjects:
    """The entries (key, value node) of each followed constant, found once per file on first use."""

    def __init__(self, root: Any, src: SourceText) -> None:
        self._root, self._src = root, src
        self._bound: dict[str, list[Any]] | None = None  # name -> the value of each binding, None for no `const`
        self._entries: dict[str, list[Entry] | None] = {}
        self._props: dict[str, tuple[Prop, ...] | None] = {}

    def props(self, name: str) -> tuple[Prop, ...] | None:
        """`entries` as props, their texts made once per constant; None also past the limits above."""
        if name not in self._props:
            entries = self.entries(name)
            size = sum(v.end_byte - v.start_byte for _, v in entries or ())
            self._props[name] = None if entries is None or len(entries) > MAX_CONSTANT_PROPS or (
                size > MAX_CONSTANT_CHARS) else tuple((k, "{" + self._src.text(v) + "}", v) for k, v in entries)
        return self._props[name]

    def entries(self, name: str) -> list[Entry] | None:
        """Every entry the constant `name` may hold, None when it is not a followed constant (module text)."""
        if name not in self._entries:
            read = [self._object(value) if value is not None else None for value in self._values(name)]
            self._entries[name] = None if not read or None in read else [e for part in read for e in part or ()]
        return self._entries[name]

    def function_text(self, name: str) -> str | None:
        """The text of the function the one `const` called `name` holds; None for any other name (module text)."""
        values = self._values(name)
        value = values[0] if len(values) == 1 else None
        return self._src.text(value) if value is not None and value.type in _FUNCTIONS else None

    def _values(self, name: str) -> list[Any]:
        if self._bound is None:
            self._bound = {}
            for bound, value in self._bindings():
                self._bound.setdefault(bound, []).append(value)
        return self._bound.get(name, [])

    def _bindings(self) -> Iterator[tuple[str, Any]]:
        """(name, value node of a `const`; None for any other binding)."""
        for node in walk(self._root):
            if node.type in ("lexical_declaration", "variable_declaration"):
                const = bool(node.children) and node.children[0].type == "const"
                for declarator in node.named_children:
                    name = declarator.child_by_field_name("name")
                    if name is not None and name.type == "identifier":
                        yield self._src.text(name), declarator.child_by_field_name("value") if const else None
            elif node.type == "for_in_statement":
                name = node.child_by_field_name("left")
                if name is not None and name.type == "identifier":
                    yield self._src.text(name), None
            elif node.type in _DECLARED or node.type == "arrow_function":
                name = node.child_by_field_name("parameter" if node.type == "arrow_function" else "name")
                if name is not None:
                    yield self._src.text(name), None
            elif node.type in _PATTERNS:
                for inner in walk(node):
                    if inner.type in _IDENTIFIERS:
                        yield self._src.text(inner), None

    def _object(self, value: Any) -> list[Entry] | None:
        out: list[Entry] = []
        for part in operands(value, _choices):
            if part is None or part.type != "object":
                return None
            for entry in part.named_children:
                if entry.type == "comment":
                    continue
                key = entry.child_by_field_name("key") if entry.type == "pair" else entry
                if entry.type == "shorthand_property_identifier" or key.type == "property_identifier":
                    out.append((self._src.text(key), entry.child_by_field_name("value") or key))
                elif entry.type == "pair" and key.type == "string":
                    out.append((self._src.inner(key)[0], entry.child_by_field_name("value")))
                else:
                    return None  # a spread, a method or a computed key
        return out
