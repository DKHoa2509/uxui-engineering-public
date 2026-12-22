"""Static values and contexts of JS/TS nodes for the `raw-literal-sweep` lexer (Story 6.9b; AD-11). Pure, read-only.

`static_value` proves a string value: a string, a template whose every substitution is itself a static string
(`` `#${''}ff0000` ``), a `+` chain of static strings; anything else that is not a plain literal is dynamic.
`Ranges` holds byte ranges found once per file with a `tree-sitter` query: arguments of style factory calls (condition
(c) at every depth), React `style` attribute values (a bare number there is px for every key) and the places the
JSX/TSX Source adapter already counts as unanalyzed (`style`, `css()`/`styled.*()` arguments).
"""
from __future__ import annotations

import functools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ...config import CSS_IN_JS_ROOTS, STYLE_FACTORY_FUNCTIONS, STYLE_TEMPLATE_TAGS
from ..adapters import TSX_GRAMMAR, Position, SourceText, language, operands
from ..source_limits import check_code_depth

DYNAMIC = "dynamic"
_WRAPPERS = frozenset({"parenthesized_expression", "as_expression", "satisfies_expression", "non_null_expression"})
# Values that hold no design value, so never count as unanalyzed (`color: undefined`).
_INERT = frozenset({"true", "false", "null", "undefined", "object", "array", "jsx_element", "jsx_self_closing_element",
                    "regex", "number"})
# Operators whose value is one of their operands (`color ?? '#fff'`), unlike `+` and the comparisons.
_VALUE_OPERATORS = frozenset({"||", "??", "&&"})
_ATTRS = "attrs"
_STYLE_ATTR = "style"
_CSS_CALL = "css"
_COMMON = ("(string) @str (template_string) @tpl (binary_expression) @bin (pair) @pair (call_expression) @call"
           " (instantiation_expression) @inst (ternary_expression) @link (parenthesized_expression) @link"
           " (as_expression) @link (satisfies_expression) @link (non_null_expression) @link"
           " (arguments) @link (array) @link (template_substitution) @link")
_JSX = " (jsx_attribute) @attr (jsx_element) @el (jsx_self_closing_element) @self"


@functools.cache
def _query(grammar: str) -> Any:
    import tree_sitter  # loaded: `language` succeeded
    return tree_sitter.Query(language(grammar), _COMMON + (_JSX if grammar == TSX_GRAMMAR else ""))


def captures(root: Any, grammar: str) -> dict[str, list[Any]]:
    import tree_sitter
    found: dict[str, list[Any]] = tree_sitter.QueryCursor(_query(grammar)).captures(root)
    return found


def unwrap(node: Any) -> Any:
    depth = 0
    while node is not None and node.type in _WRAPPERS:
        node = _content(node)
        depth += 1
        check_code_depth(depth)
    return node


def _content(wrapper: Any) -> Any:
    return next((c for c in wrapper.named_children if c.type != "comment"), None)


class Parents:
    """The parent of a node. `node.parent` is found from the root of the tree, one step per level, so asking it for
    every operand of a long chain is quadratic: the children of the nodes that hold values are listed once."""

    def __init__(self, found: Mapping[str, Sequence[Any]]) -> None:
        self._of = {child.id: node for key in ("bin", "link", "pair") for node in found.get(key, ())
                    for child in node.named_children}

    def of(self, node: Any) -> Any:
        return self._of.get(node.id) or node.parent

    def outer(self, node: Any) -> Any:
        """The node standing for `node`'s value in its parent: up through parentheses and `as`/`satisfies`."""
        parent = self.of(node)
        while parent is not None and parent.type in _WRAPPERS:
            node, parent = parent, self.of(parent)
        return node


def is_choice(node: Any, src: SourceText) -> bool:
    """`a || b`, `a ?? b`, `a && b`: each operand is a value of its own, like the branches of a ternary."""
    if node is None or node.type != "binary_expression":
        return False
    operator = node.child_by_field_name("operator")
    return operator is not None and src.text(operator) in _VALUE_OPERATORS


def _sum_parts(node: Any, src: SourceText) -> list[Any] | None:
    if node.type in _WRAPPERS:
        inner = _content(node)
        return [inner] if inner is not None else None
    if node.type == "binary_expression":
        operator = node.child_by_field_name("operator")
        left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
        if operator is not None and src.text(operator) == "+" and left is not None and right is not None:
            return [left, right]
    return None


def static_value(node: Any, src: SourceText, depth: int = 0) -> tuple[str, Position] | str | None:
    """(text, position of its first code point) of a static string value; `DYNAMIC` for an expression whose value is
    not proved; None for a value that is no string (number, object ...). `depth`: the templates it is inside."""
    check_code_depth(depth)
    node = unwrap(node)
    if node is None:
        return None
    if node.type == "string":
        return src.inner(node)
    if node.type == "template_string":
        parts: list[str] = []
        for c in node.named_children:
            if c.type == "template_substitution":
                inner = [x for x in c.named_children if x.type != "comment"]
                value = static_value(inner[0], src, depth + 1) if len(inner) == 1 else DYNAMIC
                if not isinstance(value, tuple):
                    return DYNAMIC
                parts.append(value[0])
            else:
                parts.append(src.text(c))
        return "".join(parts), src.inner(node)[1]
    if node.type == "binary_expression":
        if _sum_parts(node, src) is None:
            return DYNAMIC
        texts: list[tuple[str, Position]] = []
        for part in operands(node, lambda n: _sum_parts(n, src)):  # `+` chain: every operand a static string
            value = static_value(part, src, depth) if part.type != "binary_expression" else DYNAMIC
            if not isinstance(value, tuple):
                return DYNAMIC
            texts.append(value)
        return "".join(text for text, _ in texts), texts[0][1]
    if node.type in _INERT or node.type == "unary_expression":
        return None
    return DYNAMIC


def _branches(node: Any) -> list[Any] | None:
    if node.type == "ternary_expression":
        return [node.child_by_field_name(f) for f in ("consequence", "alternative")]
    return [_content(node)] if node.type in _WRAPPERS else None


def is_dynamic(node: Any, src: SourceText) -> bool:
    return any(static_value(part, src) == DYNAMIC for part in operands(node, _branches)
               if part.type != "identifier" or src.text(part) != "undefined")


def callee(function: Any, src: SourceText) -> tuple[str | None, list[str]]:
    """(root identifier, member names on the way, outermost first) of a call's function."""
    names: list[str] = []
    node = function
    while node is not None:
        if node.type == "identifier":
            return src.text(node), names
        if node.type == "member_expression":
            prop = node.child_by_field_name("property")
            if prop is not None:
                names.append(src.text(prop))
            node = node.child_by_field_name("object")
        elif node.type == "call_expression":
            node = node.child_by_field_name("function")
        else:
            return None, names
    return None, names


def style_template_tag(function: Any, src: SourceText) -> bool:
    """The tag of a tagged template of condition (d): `styled.x`, `styled(X)`, `css`, `keyframes`, `createGlobalStyle`, any
    `*.attrs(…)` tag."""
    root, names = callee(function, src)
    return root in STYLE_TEMPLATE_TAGS or root in CSS_IN_JS_ROOTS or _ATTRS in names


@dataclass
class Ranges:
    factory: list[tuple[int, int]] = field(default_factory=list)
    style_attr: list[tuple[int, int]] = field(default_factory=list)
    adapter: list[tuple[int, int]] = field(default_factory=list)

    @staticmethod
    def inside(spans: Sequence[tuple[int, int]], node: Any) -> bool:
        return any(a <= node.start_byte and node.end_byte <= b for a, b in spans)


def attr_name(attr: Any, src: SourceText) -> str:
    return src.text(attr.named_children[0]) if attr.named_children else ""


def file_ranges(found: dict[str, list[Any]], src: SourceText) -> Ranges:
    ranges = Ranges()
    for call in found.get("call", []):
        function, args = call.child_by_field_name("function"), call.child_by_field_name("arguments")
        if function is None or args is None or args.type == "template_string":
            continue
        root, names = callee(function, src)
        last = names[0] if names else root
        if last in STYLE_FACTORY_FUNCTIONS:
            ranges.factory.append((args.start_byte, args.end_byte))
        if (function.type == "identifier" and root == _CSS_CALL) or (
                function.type == "member_expression" and root in CSS_IN_JS_ROOTS and _ATTRS not in names):
            ranges.adapter.append((args.start_byte, args.end_byte))
    for attr in found.get("attr", []):
        if attr_name(attr, src) == _STYLE_ATTR and len(attr.named_children) > 1:
            value = attr.named_children[1]
            ranges.style_attr.append((value.start_byte, value.end_byte))
            ranges.adapter.append((value.start_byte, value.end_byte))
    return ranges
