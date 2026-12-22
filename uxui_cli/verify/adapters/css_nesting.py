"""CSS nesting of the CSS and CSS-in-JS adapters: the block around a declaration as if the sheet had no nesting.

`Scope` holds the at-rule headers (outermost first) and the selector a block applies to. A rule nested in another one
gets the selector it stands for (`.a { &:hover {…} }` -> `.a:hover`, `.b {…}` -> `.a .b`, `> i` -> `.a > i`; a list
on either side is multiplied out; `:is(…)` where the parent cannot be written in place), and a conditional at-rule
inside a rule keeps that rule's selector (`:root { @media (…) {…} }` -> `("@media (…)", ":root")`). So `context` reads
the same whether the author nested the rule or not, and declarations after a nested rule are the parent's own.
Pure: tinycss2 nodes in, text out.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

import tinycss2

from ...config import CSS_PROPERTY_NAMES
from ..snippet import snippet_text

# Blocks inside blocks that are read; hand-written CSS nests a few levels. Far below the interpreter's recursion limit
# (each level is a few calls), so a hostile sheet is partly checked instead of stopping the run.
MAX_NESTING_DEPTH = 32
# Longest multiplied-out selector kept: lists and repeated `&` grow exponentially with depth. Past it the rule is named
# by its own selector and the position of its parent (still one place per rule, never a declared theme selector).
MAX_NESTED_SELECTOR_LENGTH = 2048
NESTING_TOO_DEEP_MESSAGE = f"CSS nested deeper than {MAX_NESTING_DEPTH} blocks was not read (partly checked)"
INVALID_NESTED_RULE_MESSAGE = "Invalid nested rule: its text before {} is no selector (a missing ';' before it?)"

_PARENT, _LIST, _PSEUDO = "&", ",", ":"
_JOIN = ", "  # between the members of a written selector list
_COMBINATORS = frozenset(">+~")
_SKIPPED = ("whitespace", "comment")
_BLOCK = "{} block"
_COMPOUND_START = ".#[:"  # what a compound selector may start with to be written right after another one


@dataclass(frozen=True)
class Scope:
    """The blocks around a declaration. `parts`: the members of the selector list `selector` shows, `size`: their
    length as a list."""

    at_rules: tuple[str, ...] = ()
    selector: str | None = None
    parts: tuple[str, ...] = ()
    depth: int = 0
    size: int = 0

    @property
    def context(self) -> tuple[str, ...]:
        return self.at_rules if self.selector is None else (*self.at_rules, self.selector)

    @property
    def too_deep(self) -> bool:
        return self.depth > MAX_NESTING_DEPTH

    def at_rule(self, header: str, *, keep_selector: bool = True) -> Scope:
        inner = replace(self, at_rules=(*self.at_rules, header), depth=self.depth + 1)
        return inner if keep_selector else replace(inner, selector=None, parts=(), size=0)

    def rule(self, node: Any) -> Scope:
        """The scope of the block of the qualified rule `node`."""
        groups = _split(node.prelude)
        if self.selector is None:
            selector, parts = snippet_text(tinycss2.serialize(node.prelude)), tuple(_text(g) for g in groups)
        else:
            # Every nested member holds every parent once at least: refused here, not again for each of many rules.
            nested = _multiplied(self.parts, groups) if len(groups) * self.size <= MAX_NESTED_SELECTOR_LENGTH else None
            parts = nested if nested is not None else (
                f"(nested in {node.source_line}:{node.source_column}) {snippet_text(tinycss2.serialize(node.prelude))}",)
            selector = _JOIN.join(parts)
        return Scope(self.at_rules, selector, parts, self.depth + 1, sum(len(p) + len(_JOIN) for p in parts))


def block_nodes(content: Sequence[Any]) -> list[Any]:
    """Declarations, nested rules and at-rules of a block. Without a `{}` inside, the declaration list parser reads
    it: the same nodes, and the parse error texts (the `snippet` of those Issues, so of Baseline entries) stay."""
    parse = (tinycss2.parse_blocks_contents if any(t.type == _BLOCK for t in content)
             else tinycss2.parse_declaration_list)
    return list(parse(content, skip_whitespace=True, skip_comments=True))


def is_nested_selector(prelude: Sequence[Any]) -> bool:
    """Whether the text before a nested `{}` can be a selector; `color: red &:hover {` (a lost `;`) or `--x: a {` is
    none: a browser drops it, and it must not hide the declaration it swallowed."""
    tokens = [t for t in prelude if t.type != "comment"]
    significant = [t for t in tokens if t.type != "whitespace"]
    if not significant:
        return False
    first = significant[0]
    if (first.type == "ident" and len(significant) > 1 and significant[1] == _PSEUDO
            and (first.value.startswith("--") or first.lower_value in CSS_PROPERTY_NAMES)):
        return False
    return all(i + 1 < len(tokens) and (tokens[i + 1].type in ("ident", "function") or tokens[i + 1] == _PSEUDO)
               for i, t in enumerate(tokens) if t == _PSEUDO)


def _split(nodes: Sequence[Any]) -> list[list[Any]]:
    groups: list[list[Any]] = [[]]
    for node in nodes:
        if node == _LIST:
            groups.append([])
        elif node.type != "comment":
            groups[-1].append(node)
    return groups


def _text(nodes: Sequence[Any]) -> str:
    return snippet_text(tinycss2.serialize(nodes))


def _multiplied(parents: Sequence[str], groups: Sequence[Sequence[Any]]) -> tuple[str, ...] | None:
    """Every parent with every nested part, None past `MAX_NESTED_SELECTOR_LENGTH`."""
    out: list[str] = []
    size = 0
    for group in groups:
        named = _parent_count(group)
        for parent in parents:
            # Checked before the text is built: a long parent times many `&` is far more text than the sheet holds.
            if size + max(named, 1) * len(parent) > MAX_NESTED_SELECTOR_LENGTH:
                return None
            first = next((n for n in group if n.type not in _SKIPPED), None)
            relative = not named or (first is not None and first.type == "literal"
                                                    and first.value in _COMBINATORS)
            out.append(snippet_text((f"{parent} " if relative else "") + _written(group, parent, not relative)))
            size += len(out[-1]) + len(_JOIN)  # an empty member (`a,,b`) counts too
            if size > MAX_NESTED_SELECTOR_LENGTH:
                return None
    return tuple(out)


def _children(node: Any) -> Sequence[Any] | None:
    if node.type == "function":
        return list(node.arguments)
    return list(node.content) if node.type == "() block" else None


def _parent_count(nodes: Sequence[Any]) -> int:
    """How many `&` the nodes hold, at any depth."""
    return sum(1 if n == _PARENT else _parent_count(_children(n) or ()) for n in nodes)


def _written(nodes: Sequence[Any], parent: str, top: bool) -> str:
    """`nodes` with each `&` replaced by `parent`, as `:is(parent)` where writing it in place would change it."""
    compound = not any(c.isspace() or c in _COMBINATORS for c in parent)
    out: list[str] = []
    started = False  # something other than white space came before
    for i, node in enumerate(nodes):
        children = _children(node)
        if node == _PARENT:
            before, after = nodes[i - 1] if i else None, nodes[i + 1] if i + 1 < len(nodes) else None
            glued = (before is not None and before.type not in _SKIPPED
                     and not (before.type == "literal" and before.value in _COMBINATORS))
            in_place = ((compound or (top and not started)) and not (after is not None and after.type == "ident")
                        and not (glued and parent[:1] not in _COMPOUND_START))
            out.append(parent if in_place else f":is({parent})")
        elif children is not None:
            inner = _written(children, parent, False)
            out.append(f"{node.name}({inner})" if node.type == "function" else f"({inner})")
        else:
            out.append(node.serialize())
        started = started or node.type not in _SKIPPED
    return "".join(out)
