"""Which declaration of a Consumer token wins (Story 7.2; AD-14): selector and at-rule text compared in one form, and
the CSS cascade between the declarations that apply to one element.

- `canonical_selector`: a selector or at-rule header as compared. `[data-theme='dark']`, `[data-theme="dark"]` and
  `[data-theme=dark]` are one selector, `(pointer:coarse)` and `(pointer: coarse)` one condition. Both sides go through
  it: the facts of the CSS and the selectors of the Token bridge (whose digest stays on the text as written).
- `winner`: `!important` first; then `@layer`: a normal declaration outside every layer beats one inside, an
  `!important` one inside a layer beats one outside; then the later declaration. The order of two layers depends on
  statements in files this package does not get (`@layer a, b;`, `@import … layer()`), so values that differ between
  layers have no winner: the token is unresolved with a reason, never guessed. Selector specificity is not compared.
"""
from __future__ import annotations

import builtins
from collections.abc import Sequence
from functools import lru_cache
from typing import Any, Protocol

import tinycss2

CONDITION_AT_RULES = ("@media", "@supports", "@container")
LAYER_AT_RULE = "@layer"
# Values only the first frame of a transition has: never the value of a token.
STARTING_STYLE_AT_RULE = "@starting-style"
ROOT_SELECTOR = ":root"
# Selectors and headers of one run that are remembered (each is compared once per token and theme).
_CANONICAL_MEMO = 1 << 14
_COMBINATORS = frozenset(">+~,")


class CustomPropertyFact(Protocol):
    """What the resolver reads of a `custom_property` fact of `verify` (AD-10); `builtins.property`: a field is named
    `property`."""

    @builtins.property
    def property(self) -> str: ...
    @builtins.property
    def value(self) -> str: ...
    @builtins.property
    def important(self) -> bool: ...
    @builtins.property
    def file(self) -> str: ...
    @builtins.property
    def line(self) -> int: ...
    @builtins.property
    def column(self) -> int: ...
    @builtins.property
    def context(self) -> tuple[str, ...]: ...


def _is(node: Any, chars: frozenset[str]) -> bool:
    return bool(node.type == "literal" and node.value in chars)


def _write(nodes: Sequence[Any], tight: frozenset[str]) -> str:
    """Nodes as text, white space as one space and none at the ends or beside a literal of `tight`."""
    kept = [n for n in nodes if n.type != "comment"]
    out: list[str] = []
    for i, node in enumerate(kept):
        if node.type == "whitespace":
            if 0 < i < len(kept) - 1 and not _is(kept[i - 1], tight) and not _is(kept[i + 1], tight):
                out.append(" ")
        elif node.type == "function":
            out.append(f"{node.name}({_write(node.arguments, _COMBINATORS)})")
        elif node.type == "() block":
            out.append(f"({_write(node.content, _COMBINATORS | {':'})})")
        elif node.type == "[] block":
            out.append(f"[{_attribute(node.content)}]")
        elif node.type == "at-keyword":
            out.append(f"@{node.lower_value} ")
        else:
            out.append(node.serialize())
    return "".join(out).replace("  ", " ")


def _attribute(nodes: Sequence[Any]) -> str:
    """An attribute selector without white space, an unquoted value written as a string."""
    out: list[str] = []
    after_operator = False
    for node in nodes:
        if node.type in ("whitespace", "comment"):
            continue
        out.append(tinycss2.ast.StringToken(0, 0, node.value, f'"{node.value}"').serialize()
                   if after_operator and node.type == "ident" else node.serialize())
        after_operator = node.type == "literal" and str(node.value).endswith("=")
    return "".join(out)


@lru_cache(maxsize=_CANONICAL_MEMO)
def canonical_selector(text: str) -> str:
    """The form a selector or at-rule header is compared in (module text)."""
    return _write(tinycss2.parse_component_value_list(text), _COMBINATORS).strip()


def _split_list(selector: str) -> tuple[str, ...]:
    groups: list[list[Any]] = [[]]
    for node in tinycss2.parse_component_value_list(selector):
        if _is(node, frozenset(",")):
            groups.append([])
        else:
            groups[-1].append(node)
    return tuple(" ".join(tinycss2.serialize(g).split()) for g in groups)


@lru_cache(maxsize=_CANONICAL_MEMO)
def slots(context: tuple[str, ...]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(condition at-rules, selector parts) of a declaration, as written; no selector part means `:root`."""
    conditions = tuple(c for c in context if c.lower().startswith(CONDITION_AT_RULES))
    last = context[-1] if context else ""
    return conditions, (_split_list(last) if last and not last.startswith("@") else (ROOT_SELECTOR,))


def is_starting_style(fact: CustomPropertyFact) -> bool:
    return any(c.lower().startswith(STARTING_STYLE_AT_RULE) for c in fact.context)


def _layer(fact: CustomPropertyFact) -> tuple[str, ...]:
    """The names of the `@layer` blocks around a declaration (`""`: anonymous), `a.b` as `a` then `b`."""
    names = [c[len(LAYER_AT_RULE):].strip() for c in fact.context if c.lower().startswith(LAYER_AT_RULE)]
    return tuple(part for name in names for part in name.split("."))


def winner(facts: Sequence[CustomPropertyFact]) -> tuple[CustomPropertyFact, str | None]:
    """The declaration that wins among those of one token applying to one element, in source order (at least one), and
    why that is not known (None: known)."""
    important = [f for f in facts if f.important]
    pool = important or list(facts)
    layered = [f for f in pool if _layer(f)]
    unlayered = [f for f in pool if not _layer(f)]
    pool = (layered or unlayered) if important else (unlayered or layered)
    layers = {_layer(f) for f in pool}
    # Two anonymous layers read the same here: in source order the later wins, but the earlier one when `!important`.
    unordered = len(layers) > 1 or (bool(important) and any("" in layer for layer in layers))
    if unordered and len({f.value for f in pool}) > 1:
        names = ", ".join(sorted(".".join(p or "(anonymous)" for p in layer) for layer in layers))
        return pool[-1], f"{pool[-1].property} has different values in cascade layers whose order is not known: {names}"
    return pool[-1], None
