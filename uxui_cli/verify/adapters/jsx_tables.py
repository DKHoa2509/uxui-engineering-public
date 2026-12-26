"""Whether a constant table of a JS/TS file (`const TONE = { bad: '…' }`) still holds what is written in it (plan
alpha.13, 2a). Pure.

Closed the other way round: a table is trusted only when every place that names it is one that cannot change it. A use is
followed up through `.a`, `[i]`, `as`, parentheses and choices to what is done with it. Reading a text out of it is always
fine; the table itself, or a list or table inside it, only as an argument of a class-merge function or of `Object.keys`,
`values`, `entries`, `freeze`, inside a class or template, in a comparison, in a type, in an `export`, or with a method
that only reads. An assignment, `delete`, `push`, another function, another name, `return`: the table may have changed.
"""
from __future__ import annotations

from collections.abc import Collection
from typing import Any

from .jsx_parse import SourceText

IDENTIFIER = "identifier"
ACCESS = frozenset({"member_expression", "subscript_expression"})
WRAPPERS = frozenset({"parenthesized_expression", "as_expression", "satisfies_expression", "non_null_expression"})
_TABLES = frozenset({"object", "array"})
_CHOICES = frozenset({"||", "??", "&&"})
_OBJECT_READS = frozenset({"Object.keys", "Object.values", "Object.entries", "Object.freeze"})
_READING_METHODS = frozenset({"map", "filter", "join", "includes", "indexOf", "find", "findIndex", "some", "every",
                              "slice", "concat", "at", "keys", "values", "entries", "flat", "flatMap", "reduce",
                              "hasOwnProperty", "toString"})
_HARMLESS = frozenset({"template_substitution", "export_specifier", "export_statement", "expression_statement",
                       "type_query", "index_type_query", "if_statement", "unary_expression", "computed_property_name"})
_CLASS_ATTRIBUTES = ("className", "class")
_CHANGED_BY = frozenset({"assignment_expression", "augmented_assignment_expression", "update_expression",
                         "for_in_statement"})
_DELETE = "delete"
# Entries of tables looked at in one file; past it no table is trusted (many uses of a large one).
MAX_LOOKED = 200_000


def unwrap(node: Any) -> Any:
    """The expression inside parentheses, `as`, `satisfies` and `!`."""
    while node is not None and node.type in WRAPPERS:
        node = next((c for c in node.named_children if c.type != "comment"), None)
    return node


def property_name(access: Any, src: SourceText) -> str | None:
    """The key of `T.a`, `T['a']`, `T[0]`; None for an index that is an expression."""
    if access.type == "member_expression":
        found = access.child_by_field_name("property")
        return src.text(found) if found is not None else None
    index = unwrap(access.child_by_field_name("index"))
    if index is None or index.type not in ("string", "number"):
        return None
    return src.inner(index)[0] if index.type == "string" else src.text(index)


class Tables:
    """The uses of every name of one file, listed on first use."""

    def __init__(self, root: Any, src: SourceText, merge_functions: Collection[str]) -> None:
        self._root, self._src, self._merge = root, src, frozenset(merge_functions)
        self._parents: dict[int, Any] = {}  # `node.parent` is searched from the root of the tree each time
        self._uses: dict[str, list[Any]] | None = None
        self._escapes: dict[str, bool] = {}
        self._looked = 0

    def entries(self, table: Any) -> list[tuple[str, Any]] | None:
        """(key, value) of an object or array literal; None with a spread, a method or a computed key."""
        if table is None or table.type not in _TABLES or self._looked > MAX_LOOKED:
            return None
        inner = [c for c in table.named_children if c.type != "comment"]
        self._looked += len(inner)
        if table.type == "array":
            return None if any(c.type == "spread_element" for c in inner) else [
                (str(i), unwrap(c)) for i, c in enumerate(inner)]
        out: list[tuple[str, Any]] = []
        for entry in inner:
            if entry.type == "shorthand_property_identifier":
                out.append((self._src.text(entry), entry))
                continue
            key = entry.child_by_field_name("key") if entry.type == "pair" else None
            if key is None or key.type not in ("property_identifier", "string", "number"):
                return None
            out.append((self._src.inner(key)[0] if key.type == "string" else self._src.text(key),
                        unwrap(entry.child_by_field_name("value"))))
        return out

    def escapes(self, name: str, table: Any) -> bool:
        if name not in self._escapes:
            self._escapes[name] = any(not self._reads(use, table) for use in self._named(name)) or self._looked > MAX_LOOKED
        return self._escapes[name] or self._looked > MAX_LOOKED

    def _named(self, name: str) -> list[Any]:
        if self._uses is None:
            self._uses = {}
            stack = [self._root]
            while stack:
                node = stack.pop()
                if node.type in (IDENTIFIER, "shorthand_property_identifier"):
                    self._uses.setdefault(self._src.text(node), []).append(node)
                for child in node.children:
                    self._parents[child.id] = node
                    stack.append(child)
        return self._uses.get(name, [])

    def _is(self, parent: Any, field: str, node: Any) -> bool:
        found = parent.child_by_field_name(field)
        return found is not None and found.id == node.id

    def _reads(self, node: Any, table: Any) -> bool:
        """The use `node` of `table` cannot change it."""
        if node.type != IDENTIFIER:
            return False  # `{ TONE }`: another object holds it
        held = [table]  # what the expression climbed to may be; no table left: a text, which nobody can change
        while True:
            parent = self._parents.get(node.id)
            if parent is None:
                return True
            if self._looked > MAX_LOOKED:
                return False
            kind = parent.type
            if kind in WRAPPERS:
                node = parent
            elif kind in ACCESS and self._is(parent, "object", node):
                call = self._parents.get(parent.id)
                name = property_name(parent, self._src)
                if call is not None and call.type == "call_expression" and self._is(call, "function", parent):
                    return name in _READING_METHODS or not any(t.type in _TABLES for t in held)
                held, node = self._inside(held, name), parent
            elif kind.endswith("_pattern") or (kind in _CHANGED_BY and not self._is(parent, "right", node)):
                return False
            elif kind == "unary_expression" and self._operator(parent) == _DELETE:
                return False
            elif not any(t.type in _TABLES for t in held):
                return True
            elif (kind == "ternary_expression" and not self._is(parent, "condition", node)) or (
                    kind == "binary_expression" and self._operator(parent) in _CHOICES):
                node = parent
            else:
                return self._kept(parent, node)

    def _inside(self, held: list[Any], name: str | None) -> list[Any]:
        found: list[Any] = []
        for table in held:
            entries = self.entries(table)
            for key, value in entries or ():
                if value is not None and (name is None or name == key):
                    found.append(value)
            if table.type in _TABLES and entries is None:
                found.append(table)  # not known what is inside: as careful as with the table
        return found

    def _operator(self, node: Any) -> str:
        operator = node.child_by_field_name("operator")
        return self._src.text(operator) if operator is not None else ""

    def _kept(self, parent: Any, node: Any) -> bool:
        """The table itself is given to `parent`, which only reads it."""
        while parent.type in ("array", "spread_element"):  # `cn([TONE, 'a'])`, `cn(...TONE)`
            above = self._parents.get(parent.id)
            if above is None:
                return False
            node, parent = parent, above
        kind = parent.type
        if kind in _HARMLESS or kind in ("binary_expression", "ternary_expression"):
            return True
        if kind == "variable_declarator":
            return self._is(parent, "name", node)
        if kind == "subscript_expression":
            return True  # an index
        if kind == "arguments":
            call = self._parents.get(parent.id)
            called = call.child_by_field_name("function") if call is not None else None
            name = self._src.text(called) if called is not None else ""
            return name in _OBJECT_READS or name in self._merge
        if kind == "jsx_expression":
            attribute = self._parents.get(parent.id)
            return attribute is not None and attribute.type == "jsx_attribute" and self._src.text(
                attribute.named_children[0]) in _CLASS_ATTRIBUTES
        return False
