"""A CSS selector as compounds: what `rule_selector` (themes) and the Checks that match rules of one file read. Pure.

`split`, `compounds`, `atoms`, `alternatives` read tinycss2 nodes. `members(selector)` gives each selector of a list as
`Compound`s from the outermost to the subject, the lists of `:is()` / `:where()` written out; what cannot be read (nested
too deeply, more than `MAX_MEMBERS` written out) gives no member, so a Check that finds none says nothing.
"""
from __future__ import annotations

import functools
import itertools
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import tinycss2

from ..tokens import canonical_selector
from .source_limits import SourceRefused, component_values

COMBINATORS = frozenset(">+~")
SIBLINGS = frozenset("+~")
DESCENDANT = " "
_ANY_OF = frozenset({"is", "where", "matches", "-webkit-any", "-moz-any"})
# `:is()` lists multiply: a selector written out to more members than this is not read.
MAX_MEMBERS = 64
_UNIVERSAL = "*"
# Specificity as one number: nobody writes a selector with 1,000 classes or types.
_ID, _CLASS, _TYPE = 1_000_000, 1_000, 1
_NO_WEIGHT = "where"
_MOST_SPECIFIC = (_ANY_OF - {_NO_WEIGHT}) | {"not", "has"}
_NOT = "not"
_OLD_PSEUDO_ELEMENTS = frozenset({"before", "after", "first-line", "first-letter"})


def split(nodes: Sequence[Any], sep: str) -> list[list[Any]]:
    groups: list[list[Any]] = [[]]
    for n in nodes:
        if n == sep:
            groups.append([])
        elif n.type != "comment":
            groups[-1].append(n)
    return groups


def compounds(member: Sequence[Any]) -> list[tuple[list[Any], str]]:
    """The compounds of one selector, each with the combinator after it (empty for the subject)."""
    out: list[tuple[list[Any], str]] = []
    current: list[Any] = []
    combinator = ""
    for n in member:
        if n.type == "whitespace" or (n.type == "literal" and n.value in COMBINATORS):
            combinator = DESCENDANT if n.type == "whitespace" and combinator not in COMBINATORS else (
                combinator if n.type == "whitespace" else n.value)
            continue
        if combinator and current:
            out.append((current, combinator))
            current = []
        combinator = ""
        current.append(n)
    return [*out, (current, "")] if current else out


def atoms(compound: Sequence[Any]) -> list[str]:
    """The classes, ids and attributes of a compound, each as canonical text."""
    out = []
    for before, n in zip([None, *compound], compound):
        if n.type == "ident" and before == ".":
            out.append(f".{n.value}")
        elif n.type == "hash":
            out.append(f"#{n.value}")
        elif n.type == "[] block":
            out.append(canonical_selector(n.serialize()))
    return out


def alternatives(compound: Sequence[Any]) -> list[list[list[Any]]]:
    """The selector lists of the `:is()` / `:where()` of a compound."""
    return [split(n.arguments, ",") for before, n in zip([None, *compound], compound)
            if n.type == "function" and before == ":" and n.lower_name in _ANY_OF]


def _pseudo_weight(n: Any, element: bool) -> int:
    name = n.lower_value if n.type == "ident" else n.lower_name
    if element or name in _OLD_PSEUDO_ELEMENTS:
        return _TYPE
    if n.type == "function" and name == _NO_WEIGHT:
        return 0
    if n.type == "function" and name in _MOST_SPECIFIC:
        return max(specificity(argument) for argument in split(n.arguments, ","))
    return _CLASS


def specificity(nodes: Sequence[Any]) -> int:
    """The specificity of a selector without a comma: `:where()` has none, `:is()`, `:not()` and `:has()` that of their most
    specific argument."""
    total = 0
    for earlier, before, n in zip([None, None, *nodes], [None, *nodes], nodes):
        if n.type == "hash":
            total += _ID
        elif n.type == "[] block" or (n.type == "ident" and before == "."):
            total += _CLASS
        elif n.type in ("ident", "function") and before == ":":
            total += _pseudo_weight(n, earlier == ":")
        elif n.type == "ident":
            total += _TYPE
    return total


def _functions(nodes: Sequence[Any]) -> frozenset[str]:
    """The pseudo-classes of a compound with their argument, as canonical text; `:not(a, b)` is `:not(a)` and `:not(b)`."""
    out: set[str] = set()
    for before, n in zip([None, *nodes], nodes):
        if n.type == "function" and before == ":" and n.lower_name not in _ANY_OF:
            arguments = split(n.arguments, ",") if n.lower_name == _NOT else [n.arguments]
            out.update(f":{n.lower_name}({canonical_selector(tinycss2.serialize(a))})" for a in arguments)
    return frozenset(out)


@dataclass(frozen=True)
class Compound:
    """`tag` (lower case, None: any), `atoms` (classes, ids, attributes), `states` (pseudo-class names), `pseudo`: it is a
    pseudo-element; `after`: the combinator behind it (empty for the subject).

    Not compared: `weight`, its specificity; `functions`, its pseudo-classes with an argument; `outside`, the compounds in
    front of the last one in the `:is()` it was written out from (`:is(fieldset:disabled input)`)."""

    tag: str | None = None
    atoms: frozenset[str] = frozenset()
    states: frozenset[str] = frozenset()
    pseudo: bool = False
    after: str = ""
    weight: int = field(default=0, compare=False)
    functions: frozenset[str] = field(default=frozenset(), compare=False)
    outside: tuple[Compound, ...] = field(default=(), compare=False)

    def covers(self, other: Compound) -> bool:
        """Whether every element `other` matches is matched by this one, states left out."""
        return (self.tag is None or self.tag == other.tag) and self.atoms <= other.atoms and self.pseudo == other.pseudo


Member = tuple[Compound, ...]


def reaches(rule: Member, member: Member) -> bool:
    """Whether the rule `rule` applies to what `member` matches: its subject covers it, its ancestors are among them."""
    return (rule[-1].covers(member[-1]) and not rule[-1].states - member[-1].states
            and all(any(r.covers(m) for m in member[:-1]) for r in rule[:-1]))


def _plain(nodes: Sequence[Any], after: str) -> Compound:
    tag, states, pseudo = None, set(), False
    previous = [None, None, *nodes]
    for i, n in enumerate(nodes):
        before, earlier = previous[i + 1], previous[i]
        if n.type == "ident" and before != "." and before != ":":
            tag = n.lower_value
        elif n.type in ("ident", "function") and before == ":":
            pseudo = pseudo or earlier == ":"
            states.add(n.lower_value if n.type == "ident" else n.lower_name)
    return Compound(None if tag == _UNIVERSAL else tag, frozenset(atoms(nodes)), frozenset(states - _ANY_OF), pseudo,
                    after, specificity(nodes), _functions(nodes))


def _joined(a: Compound, b: Compound) -> Compound | None:
    """`a` with the alternative `b` of its `:is()`, which the weight of `a` already counts."""
    if a.tag and b.tag and a.tag != b.tag:
        return None  # `a:is(button)` matches nothing
    return Compound(a.tag or b.tag, a.atoms | b.atoms, a.states | b.states, a.pseudo or b.pseudo, a.after,
                    a.weight, a.functions | b.functions, a.outside + b.outside)


def _written_out(member: Sequence[Any]) -> list[Member]:
    choices: list[list[Compound]] = []
    for nodes, after in compounds(member):
        found = [_plain(nodes, after)]
        for group in alternatives(nodes):
            inner = [replace(m_out[-1], outside=m_out[:-1] + m_out[-1].outside)
                     for m in group for m_out in _written_out(m) if m_out]
            joined = [j for a in found for b in inner if (j := _joined(a, b)) is not None]
            found = joined[:MAX_MEMBERS + 1]
        choices.append(found)
    total = 1
    for c in choices:
        total *= len(c)
    if total > MAX_MEMBERS:
        return []
    return [tuple(m) for m in itertools.product(*choices)]


@functools.lru_cache(maxsize=1024)
def members(selector: str) -> tuple[Member, ...]:
    """The members of a selector list (module text)."""
    try:
        groups = split(component_values(selector), ",")
    except SourceRefused:
        return ()
    return tuple(m for g in groups for m in _written_out(g) if m)
