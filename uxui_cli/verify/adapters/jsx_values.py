"""What the names of one JS/TS file stand for where a class or a color is written (plan alpha.13, 2a to 2d). Pure.

`LocalValues.held` answers for a name or a path into a table (`BASE`, `TONE.bad`, `TONE[kind]`): the values it may hold,
each with the choice it belongs to, or why there is nothing to read here:

- a `const` of the file, declared once; a table only while nothing changes it or gets hold of it (`jsx_tables.py`);
- the component's own `className` (a parameter of a function named like a component, never bound again): `()`, whoever
  passes a class writes it where it is read, and so does its default value (`jsx_class_keys.py`);
- the parameters of a function named like a class-merge function that gives back exactly one class-merge call: `()`;
- a class of a CSS module: `ModuleClass`, known when the project lists that file (`project_css.known_modules`).

Everything else is None, not known. Every binding of a name in the file counts, whatever its scope: a shadowed constant
is never taken for the one used. Not seen: another file that changes an exported table.
"""
from __future__ import annotations

from collections.abc import Collection, Iterator
from dataclasses import dataclass
from typing import Any

from .jsx_parse import SourceText, walk
from .jsx_tables import ACCESS, IDENTIFIER, Tables, property_name, unwrap

OTHER, CONST, MODULE, PROPS, CLASS_PROP, MERGED = "other", "const", "module", "props", "class-prop", "merged"
OWN_CLASS = "className"
_NAMES = frozenset({IDENTIFIER, "shorthand_property_identifier"})
_IDENTIFIERS = frozenset({IDENTIFIER, "shorthand_property_identifier_pattern"})
_WITH_DEFAULT = frozenset({"assignment_pattern", "object_assignment_pattern"})
_NO_BINDING = frozenset({"type_annotation", "computed_property_name", "property_identifier"})
_FUNCTIONS = frozenset({"function_declaration", "function_expression", "arrow_function", "generator_function_declaration",
                        "generator_function", "method_definition"})
_NAMED_BY_DECLARATION = frozenset({"class_declaration", "enum_declaration", "abstract_class_declaration"})
_COMPONENT_CALLS = frozenset({"forwardRef", "memo", "observer"})
_PARAMETERS = frozenset({"required_parameter", "optional_parameter"})
_CSS_MODULES = tuple(f".module.{suffix}" for suffix in ("css", "scss", "sass", "less", "pcss", "postcss", "styl", "stylus"))
# The text of a condition or an index longer than this names its choice by its place.
_MAX_CHOICE_TEXT = 120

Choice = tuple[str, str]  # what is chosen by (the text of a condition or an index), and which branch or entry


@dataclass(frozen=True)
class ModuleClass:
    spec: str  # the import specifier of the CSS module


@dataclass(frozen=True)
class Held:
    node: Any
    choice: Choice | None = None  # None: whatever is chosen


@dataclass(frozen=True)
class _Bound:
    kind: str
    value: Any = None  # the value of a `const`, the default of a parameter
    spec: str = ""


def is_css_module(spec: str) -> bool:
    """The import specifier names a CSS module (`./card.module.css`, a query after it or not)."""
    return spec.partition("?")[0].endswith(_CSS_MODULES)


def choice_text(node: Any, src: SourceText) -> str:
    text = " ".join(src.text(node).split()) if node is not None else ""
    return text if node is None or len(text) <= _MAX_CHOICE_TEXT else f"@{node.start_byte}"


class LocalValues:
    """The bindings of one file, found on first use."""

    def __init__(self, root: Any, src: SourceText, merge_functions: Collection[str]) -> None:
        self._root, self._src, self._merge = root, src, frozenset(merge_functions)
        self._bound: dict[str, list[_Bound]] | None = None
        self._late: list[tuple[Any, Any]] = []
        self._names: dict[int, str] = {}  # function node id -> the name a `const`, `export default` ... gives it
        self.tables = Tables(root, src, self._merge)

    # --- questions ----------------------------------------------------------------------------------------------

    def held(self, node: Any) -> tuple[Held, ...] | ModuleClass | None:
        """See the module text."""
        node = unwrap(node)
        if node is None or node.type not in (*_NAMES, *ACCESS):
            return None
        base, path = self._path(node)
        if base is None:
            return None
        name = self._src.text(base)
        kinds = {b.kind for b in self._of(name)}
        if len(kinds) != 1:
            return None
        kind = kinds.pop()
        if kind == MODULE:
            return ModuleClass(self._of(name)[0].spec) if len(path) == 1 else None
        if kind == PROPS:
            return () if len(path) == 1 and path[0][0] == OWN_CLASS else None
        if kind == CONST:
            return self._constant(name, path)
        if path or kind == OTHER:
            return None
        return tuple(Held(b.value) for b in self._of(name) if b.value is not None and kind == MERGED)

    def constant(self, node: Any) -> Any:
        """The value node of the one `const` a name stands for, None for anything else."""
        node = unwrap(node)
        found = self._of(self._src.text(node)) if node is not None and node.type in _NAMES else []
        return unwrap(found[0].value) if len(found) == 1 and found[0].kind == CONST else None

    def text(self, node: Any) -> Any:
        """The string literal the one `const` a name stands for holds, None for anything else."""
        value = self.constant(node)
        return value if value is not None and (value.type == "string" or (value.type == "template_string" and not any(
            c.type == "template_substitution" for c in value.named_children))) else None

    def _constant(self, name: str, path: list[tuple[str | None, str]]) -> tuple[Held, ...] | None:
        found = self._of(name)
        if len(found) != 1:
            return None
        value = unwrap(found[0].value)
        if value is None or (value.type in ("object", "array") and self.tables.escapes(name, value)):
            return None
        nodes = [Held(value)]
        for step, index in path:
            following: list[Held] = []
            for at in nodes:
                entries = self.tables.entries(at.node)
                if entries is None:
                    return None
                following.extend(Held(v, at.choice or (None if step is not None else (index, key)))
                                 for key, v in entries if step is None or step == key)
            nodes = following
        return tuple(nodes)

    def _path(self, node: Any) -> tuple[Any, list[tuple[str | None, str]]]:
        """The identifier a chain begins with, and (key, or None for an index not known; text of the index) of each step."""
        path: list[tuple[str | None, str]] = []
        while node is not None and node.type in ACCESS:
            index = node.child_by_field_name("index")
            path.append((property_name(node, self._src), choice_text(index, self._src)))
            node = unwrap(node.child_by_field_name("object"))
        return (node if node is not None and node.type in _NAMES else None), path[::-1]

    # --- bindings -----------------------------------------------------------------------------------------------

    def _of(self, name: str) -> list[_Bound]:
        if self._bound is None:
            self._bound = {}
            for node in walk(self._root):
                self._visit(node)
            for pattern, value in self._late:  # `const { className } = props`
                given = unwrap(value)
                known = self._bound.get(self._src.text(given), []) if given is not None and given.type == IDENTIFIER else []
                if known and all(b.kind == PROPS for b in known):
                    self._own_props(pattern)
                else:
                    self._others(pattern)
        return self._bound.get(name, [])

    def _add(self, name: str, kind: str, value: Any = None, spec: str = "") -> None:
        if self._bound is not None:
            self._bound.setdefault(name, []).append(_Bound(kind, value, spec))

    def _others(self, pattern: Any) -> None:
        """The names a pattern binds; a default value binds none."""
        stack = [pattern]
        while stack:
            node = stack.pop()
            if node is None or node.type in _NO_BINDING:
                continue
            if node.type in _IDENTIFIERS:
                self._add(self._src.text(node), OTHER)
            stack.extend([node.child_by_field_name("left")] if node.type in _WITH_DEFAULT else node.named_children)

    def _visit(self, node: Any) -> None:
        kind = node.type
        if kind == "import_statement":
            source = node.child_by_field_name("source")
            spec = self._src.inner(source)[0] if source is not None else ""
            for clause in node.named_children:
                if clause.type == "import_clause":
                    self._imported(clause, spec)
        elif kind in ("lexical_declaration", "variable_declaration"):
            const = bool(node.children) and node.children[0].type == "const"
            for declarator in node.named_children:
                if declarator.type == "variable_declarator":
                    self._declared(declarator, const)
        elif kind in _FUNCTIONS:
            self._function(node)
        elif kind in ("assignment_expression", "augmented_assignment_expression"):
            left = unwrap(node.child_by_field_name("left"))
            if left is not None and left.type not in ACCESS:  # a change inside a table: `jsx_tables`
                self._others(left)
        elif kind == "update_expression":
            argument = unwrap(node.child_by_field_name("argument"))
            if argument is not None and argument.type == IDENTIFIER:
                self._others(argument)
        elif kind == "for_in_statement":
            self._others(node.child_by_field_name("left"))
        elif kind == "catch_clause":
            self._others(node.child_by_field_name("parameter"))
        elif kind in _NAMED_BY_DECLARATION:
            self._others_name(node)
        elif kind == "export_statement":
            given = node.child_by_field_name("value") or node.child_by_field_name("declaration")
            self._names.setdefault(self._inner_function(given), "Default")

    def _others_name(self, node: Any) -> None:
        name = node.child_by_field_name("name")
        if name is not None:
            self._add(self._src.text(name), OTHER)

    def _imported(self, clause: Any, spec: str) -> None:
        module = is_css_module(spec)
        for inner in walk(clause):
            if inner.type == IDENTIFIER:
                whole = module and not any(n.type == "named_imports" for n in clause.named_children)
                self._add(self._src.text(inner), MODULE if whole else OTHER, spec=spec)

    def _declared(self, declarator: Any, const: bool) -> None:
        name, value = declarator.child_by_field_name("name"), declarator.child_by_field_name("value")
        if name is None:
            return
        if name.type == IDENTIFIER:
            self._add(self._src.text(name), CONST if const and value is not None else OTHER, value)
            self._names.setdefault(self._inner_function(value), self._src.text(name))
        elif name.type == "object_pattern" and value is not None and const:
            self._late.append((name, value))
        else:
            self._others(name)

    def _inner_function(self, value: Any) -> int:
        """The function a value is, also inside `forwardRef(…)`, `memo(…)`; -1 when it is none."""
        node = unwrap(value)
        while node is not None and node.type == "call_expression":
            called, arguments = node.child_by_field_name("function"), node.child_by_field_name("arguments")
            name = self._src.text(called).split("<", 1)[0].rsplit(".", 1)[-1] if called is not None else ""
            if name not in _COMPONENT_CALLS or arguments is None:
                return -1
            node = unwrap(next((a for a in arguments.named_children if a.type != "comment"), None))
        return node.id if node is not None and node.type in _FUNCTIONS else -1

    def _function(self, fn: Any) -> None:
        own = fn.child_by_field_name("name")
        name = self._src.text(own) if own is not None else self._names.get(fn.id, "")
        if own is not None and fn.type != "method_definition":
            self._add(name, OTHER)
        merges = name in self._merge and self._merges_only(fn)
        component = name[:1].isupper() and fn.type != "method_definition"
        for index, (pattern, default) in enumerate(self._parameters(fn)):
            if merges and pattern.type in (IDENTIFIER, "rest_pattern"):
                for inner in walk(pattern):
                    if inner.type == IDENTIFIER:
                        self._add(self._src.text(inner), MERGED, default)
            elif component and index == 0 and pattern.type == IDENTIFIER:
                self._add(self._src.text(pattern), PROPS)
            elif component and index == 0 and pattern.type == "object_pattern":
                self._own_props(pattern)
            else:
                self._others(pattern)

    def _parameters(self, fn: Any) -> Iterator[tuple[Any, Any]]:
        """(pattern, default value) of each parameter."""
        single = fn.child_by_field_name("parameter")
        listed = fn.child_by_field_name("parameters")
        for param in [single] if single is not None else listed.named_children if listed is not None else ():
            default = None
            if param.type in _PARAMETERS:
                default, param = param.child_by_field_name("value"), param.child_by_field_name("pattern")
            if param is not None and param.type == "assignment_pattern":
                param, default = param.child_by_field_name("left"), param.child_by_field_name("right")
            if param is not None and param.type != "comment":
                yield param, default

    def _merges_only(self, fn: Any) -> bool:
        """The function gives back exactly one class-merge call: `twMerge(clsx(inputs))`, nothing joined to it."""
        body = unwrap(fn.child_by_field_name("body"))
        if body is not None and body.type == "statement_block":
            inner = [c for c in body.named_children if c.type != "comment"]
            returned = [c for c in inner[0].named_children if c.type != "comment"] if len(inner) == 1 and (
                inner[0].type == "return_statement") else []
            body = unwrap(returned[0]) if len(returned) == 1 else None
        called = body.child_by_field_name("function") if body is not None and body.type == "call_expression" else None
        return called is not None and self._src.text(called) in self._merge

    def _own_props(self, pattern: Any) -> None:
        """The names a component takes out of its props: only `className` under its own name is followed."""
        for entry in pattern.named_children:
            left = entry.child_by_field_name("left") if entry.type == "object_assignment_pattern" else entry
            if left is not None and left.type == "shorthand_property_identifier_pattern" and (
                    self._src.text(left) == OWN_CLASS):
                self._add(OWN_CLASS, CLASS_PROP)
            elif entry.type == "pair_pattern":
                self._others(entry.child_by_field_name("value"))
            else:
                self._others(entry)
