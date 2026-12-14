"""Static values of a JS/TS module (Story 6.7; FR-23; AD-2, AD-11): a Tailwind or PostCSS config read, never run.

The module is parsed with the JSX/TSX adapter's `tree-sitter` grammars (`.ts`/`.mts`/`.cts`: `typescript`, else
`tsx`). A value is read only when it is a literal: strings, templates without substitution, numbers, booleans, `null`,
objects (static keys, shorthand, a spread of a readable object) and arrays, `+` of strings, a `const`/`let`/`var` of the
module, a member of a readable object, a TypeScript wrapper (`satisfies`, `as`, `!`) of one, and an import or
`require()` the caller resolves (`Resolve`). Anything else (a call, a function, a template with substitutions, a
computed key, an identifier not bound to a literal) is `Unread` with the reason: never guessed, never evaluated.
An object holding a spread it cannot read keeps it under `SPREAD_KEY` (one `Unread` per spread).
Each value node is evaluated once (cached by source range) within the run's `budget.Budget` (visits, value size, and
what `+` and spreads build): over it, `Unread`.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ..adapters import grammar_for
from ..adapters.jsx_parse import SourceText, parse_tree
from .budget import BUDGET_REASON, KEY_TOO_LONG_REASON, MAX_KEY_LENGTH, MAX_VALUE_SIZE, Budget

# Key of an object's spreads that could not be read (`{ ...makeColors() }`).
SPREAD_KEY = "\0spread"
DEFAULT_EXPORT = "default"
REQUIRE = "require"
# Nesting bound of bindings, imports and member reads (a cycle of `const`s or imports ends here as `Unread`).
MAX_DEPTH = 32
_WRAPPERS = frozenset({"parenthesized_expression", "satisfies_expression", "as_expression", "non_null_expression",
                       "type_assertion"})
_SNIPPET_MAX = 80


@dataclass(frozen=True)
class Unread:
    """A value the reader cannot give statically: the file it is in, why, and the source text."""

    file: str
    reason: str
    text: str = ""


# (importing file, specifier, export name or `default`) -> the value, or `Unread`.
Resolve = Callable[[str, str, str], Any]


class JsModule:
    """One parsed module: its top-level bindings, imports and exports."""

    def __init__(self, text: str, file: str, resolve: Resolve, budget: Budget | None = None) -> None:
        self.file, self.resolve = file, resolve
        self.budget = budget if budget is not None else Budget()
        self._values: dict[tuple[int, int, str], Any] = {}  # (start, end byte, type) -> value: evaluated once
        self.src = SourceText(text)
        self.root = parse_tree(self.src.bytes, grammar_for(file)).root_node
        self.bindings: dict[str, Any] = {}  # name -> value node
        self.imports: dict[str, tuple[str, str]] = {}  # local name -> (specifier, export name)
        self.exports: dict[str, Any] = {}  # export name -> value node
        for node in self.root.named_children:
            self._top_level(node)

    def _top_level(self, node: Any) -> None:
        if node.type == "import_statement":
            self._import(node)
        elif node.type in ("lexical_declaration", "variable_declaration"):
            self._declare(node)
        elif node.type == "export_statement":
            value, declaration = node.child_by_field_name("value"), node.child_by_field_name("declaration")
            if value is not None:
                self.exports[DEFAULT_EXPORT] = value
            elif declaration is not None and declaration.type in ("lexical_declaration", "variable_declaration"):
                for name in self._declare(declaration):
                    self.exports[name] = self.bindings[name]
        elif node.type == "expression_statement" and node.named_child_count:
            expr = node.named_children[0]
            left = expr.child_by_field_name("left") if expr.type == "assignment_expression" else None
            if left is not None and "".join(self.src.text(left).split()) == "module.exports":
                self.exports[DEFAULT_EXPORT] = expr.child_by_field_name("right")

    def _declare(self, node: Any) -> list[str]:
        names = []
        for decl in node.named_children:
            name, value = decl.child_by_field_name("name"), decl.child_by_field_name("value")
            if decl.type == "variable_declarator" and name is not None and name.type == "identifier" and value is not None:
                self.bindings[self.src.text(name)] = value
                names.append(self.src.text(name))
        return names

    def _import(self, node: Any) -> None:
        source = node.child_by_field_name("source")
        clause = next((c for c in node.named_children if c.type == "import_clause"), None)
        if source is None or clause is None or any(c.type == "type" for c in node.children):
            return  # `import type …` names no value
        spec = self.src.inner(source)[0]
        for part in clause.named_children:
            if part.type == "identifier":
                self.imports[self.src.text(part)] = (spec, DEFAULT_EXPORT)
            elif part.type == "named_imports":
                for item in part.named_children:
                    name, alias = item.child_by_field_name("name"), item.child_by_field_name("alias")
                    if item.type == "import_specifier" and name is not None:
                        self.imports[self.src.text(alias or name)] = (spec, self.src.text(name))

    def export(self, name: str = DEFAULT_EXPORT, depth: int = 0) -> Any:
        node = self.exports.get(name)
        if node is None:
            return Unread(self.file, f"no static export {name!r}")
        return self.value(node, depth)

    def unread(self, node: Any, reason: str) -> Unread:
        return Unread(self.file, reason, " ".join(self.src.text(node).split())[:_SNIPPET_MAX])

    def value(self, node: Any, depth: int = 0) -> Any:
        """The static value of an expression node, or `Unread` (once per node; within the run's budget)."""
        key = (node.start_byte, node.end_byte, node.type)
        if key not in self._values:
            if not self.budget.visit():
                return self.unread(node, BUDGET_REASON)
            found = self._evaluate(node, depth)
            self._values[key] = self.unread(node, BUDGET_REASON) if self.budget.too_big(found) else found
        return self._values[key]

    def _evaluate(self, node: Any, depth: int) -> Any:  # noqa: C901  (one branch per node kind)
        if depth > MAX_DEPTH:
            return self.unread(node, "nesting too deep")
        kind = node.type
        if kind in _WRAPPERS and node.named_child_count:
            return self.value(node.named_children[0], depth + 1)
        if kind == "string":
            return self.src.inner(node)[0]
        if kind == "template_string":
            if any(c.type == "template_substitution" for c in node.named_children):
                return self.unread(node, "template with substitution")
            return self.src.inner(node)[0]
        if kind == "number":
            return self.src.text(node)
        if kind in ("true", "false"):
            return kind == "true"
        if kind in ("null", "undefined"):
            return None
        if kind == "object":
            return self._object(node, depth)
        if kind == "array":
            return self._array(node, depth)
        if kind == "identifier":
            return self._identifier(node, depth)
        if kind in ("member_expression", "subscript_expression"):
            return self._member(node, depth)
        if kind == "call_expression":
            return self._call(node, depth)
        if kind == "binary_expression":
            return self._concat(node, depth)
        if kind in ("arrow_function", "function_expression", "function"):
            return self.unread(node, "function")
        return self.unread(node, f"not static ({kind})")

    def _key(self, node: Any) -> str | None:
        if node.type in ("property_identifier", "number"):
            return self.src.text(node)
        if node.type == "string":
            return self.src.inner(node)[0]
        return None  # computed key

    def _object(self, node: Any, depth: int) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for item in node.named_children:
            if item.type == "pair":
                key = self._key(item.child_by_field_name("key"))
                if key is None:
                    out.setdefault(SPREAD_KEY, []).append(self.unread(item, "computed key"))
                else:
                    out[key] = self.value(item.child_by_field_name("value"), depth + 1)
            elif item.type == "shorthand_property_identifier":
                out[self.src.text(item)] = self._identifier(item, depth + 1)
            elif item.type == "spread_element" and item.named_child_count:
                spread = self.value(item.named_children[0], depth + 1)
                if isinstance(spread, dict) and not self.budget.spend(len(spread)):
                    out.setdefault(SPREAD_KEY, []).append(self.unread(item, BUDGET_REASON))  # copy never made
                elif isinstance(spread, dict):
                    out.update(spread)
                else:
                    out.setdefault(SPREAD_KEY, []).append(
                        spread if isinstance(spread, Unread) else self.unread(item, "spread of a non-object"))
            elif item.type == "method_definition":
                name = item.child_by_field_name("name")
                out[self._key(name) or self.src.text(name)] = self.unread(item, "function")
        for key in [k for k in out if len(k) > MAX_KEY_LENGTH]:  # never kept: names and paths join keys
            del out[key]
            out.setdefault(SPREAD_KEY, []).append(Unread(self.file, KEY_TOO_LONG_REASON, key[:_SNIPPET_MAX]))
        return out

    def _array(self, node: Any, depth: int) -> list[Any]:
        out: list[Any] = []
        for item in node.named_children:
            if item.type == "spread_element" and item.named_child_count:
                spread = self.value(item.named_children[0], depth + 1)
                if isinstance(spread, list) and not self.budget.spend(len(spread)):
                    spread = [self.unread(item, BUDGET_REASON)]  # copy never made
                out.extend(spread if isinstance(spread, list) else [self.unread(item, "spread of a non-array")])
            elif item.type != "comment":
                out.append(self.value(item, depth + 1))
        return out

    def _identifier(self, node: Any, depth: int) -> Any:
        name = self.src.text(node)
        if name in self.bindings:
            return self.value(self.bindings[name], depth + 1)
        if name in self.imports:
            spec, export = self.imports[name]
            return self.resolve(self.file, spec, export)
        return self.unread(node, f"identifier {name} not bound to a static value")

    def _member(self, node: Any, depth: int) -> Any:
        target = self.value(node.child_by_field_name("object"), depth + 1)
        prop = node.child_by_field_name("property") or node.child_by_field_name("index")
        key = self._key(prop) if prop is not None else None
        if isinstance(target, dict) and key is not None and key in target:
            return target[key]
        return target if isinstance(target, Unread) else self.unread(node, "member not static")

    def _call(self, node: Any, depth: int) -> Any:
        function, arguments = node.child_by_field_name("function"), node.child_by_field_name("arguments")
        if function is not None and function.type == "identifier" and self.src.text(function) == REQUIRE \
                and arguments is not None:
            args = [a for a in arguments.named_children if a.type != "comment"]
            spec = self.value(args[0], depth + 1) if len(args) == 1 else None
            if isinstance(spec, str):
                return self.resolve(self.file, spec, DEFAULT_EXPORT)
        return self.unread(node, "call")

    def _concat(self, node: Any, depth: int) -> Any:
        operator = node.child_by_field_name("operator")
        if operator is not None and self.src.text(operator) == "+":
            left = self.value(node.child_by_field_name("left"), depth + 1)
            right = self.value(node.child_by_field_name("right"), depth + 1)
            for side in (left, right):
                if isinstance(side, Unread):
                    return side  # keep the operand's reason (budget, depth, call ...)
            if isinstance(left, str) and isinstance(right, str):
                if len(left) + len(right) > MAX_VALUE_SIZE or not self.budget.spend(len(left) + len(right)):
                    return self.unread(node, BUDGET_REASON)  # never build the oversized string, or one too many
                return left + right
        return self.unread(node, "expression")
