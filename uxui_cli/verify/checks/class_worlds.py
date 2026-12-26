"""Which classes of one element are on it together (plan alpha.13, 2a; FR-57). Pure.

`TONE[kind]` with `{ primary: 'bg-… text-…', ghost: 'text-…' }` puts the classes of one entry on the element, never the
background of `primary` with the text of `ghost`. `ClassTokenFact.choice` says what a class depends on; a world is one
branch or entry of each condition, with the classes on the element then. Equal conditions choose together
(`on ? 'bg-…' : …` beside `on ? 'text-…' : …`). Only choices that change a color make worlds.
"""
from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Sequence

from ..adapters import TERNARY_CHOICE
from ..facts import ClassTokenFact, Fact

# Worlds looked at per element; one with more is not evaluated.
MAX_WORLDS = 64


def worlds(group: Sequence[ClassTokenFact], colored: Callable[[ClassTokenFact], bool]
           ) -> list[list[ClassTokenFact]] | None:
    """The classes of each world of one element (one, all of them, when no choice changes a color); None: too many."""
    roots: dict[str, dict[str, None]] = {}
    for f in group:
        if f.choice and colored(f):
            for root, branch in f.choice:
                roots.setdefault(root, {})[branch] = None
    if not roots:
        return [list(group)]
    if math.prod(len(branches) for branches in roots.values()) > MAX_WORLDS:
        return None
    found: dict[tuple[int, ...], list[ClassTokenFact]] = {}
    for chosen in itertools.product(*roots.values()):
        world = dict(zip(roots, chosen))
        on = [f for f in group if all(world.get(root, branch) == branch for root, branch in f.choice)]
        found.setdefault(tuple(id(f) for f in on if colored(f)), on)
    return list(found.values())


def _roots(fact: Fact | None) -> frozenset[str]:
    return frozenset(root for root, _ in fact.choice) if isinstance(fact, ClassTokenFact) else frozenset()


def together(a: Fact | None, b: Fact | None) -> bool:
    """Whether two classes of one world are for certain on the element together: they depend on the same conditions."""
    first, second = _roots(a), _roots(b)
    return first <= second or second <= first


def of_table(fact: Fact) -> bool:
    """The class is one entry of a table: the others are not looked at from here."""
    return any(not root.startswith(TERNARY_CHOICE) for root in _roots(fact))


def chosen(fact: Fact) -> bool:
    return bool(_roots(fact))
