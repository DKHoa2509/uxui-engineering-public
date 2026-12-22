"""The operands of a JS/TS expression, in source order (audit 2026-12-22, item 30; FR-22; AD-10, AD-11).

A chain `a + b + c + ...`, `x ? a : y ? b : ...` or `a || b || ...` is a tree one level deeper per operand: `operands`
walks it with a stack, so its length is not limited. Only nesting that is written as nesting (parentheses, arrays, `as`)
counts towards the depth limit (`source_limits.check_code_depth`: the file is refused by name).
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from typing import Any

from ..source_limits import check_code_depth

# One level of the tree per operand, not per bracket.
_CHAINS = frozenset({"binary_expression", "ternary_expression"})


def operands(root: Any, parts: Callable[[Any], Sequence[Any] | None]) -> Iterator[Any]:
    """The nodes below `root` that `parts` does not open, in source order; `parts(node)` gives the nodes standing for
    `node`'s value (None: `node` is an operand itself). A missing node (a syntax error) is left out."""
    stack = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        if node is None:
            continue
        inner = parts(node)
        if inner is None:
            yield node
            continue
        depth += node.type not in _CHAINS
        check_code_depth(depth)
        stack.extend((n, depth) for n in reversed(inner))
