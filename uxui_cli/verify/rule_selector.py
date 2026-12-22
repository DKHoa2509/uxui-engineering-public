"""In which themes a CSS rule applies, read from its selector (Audit 2026-12-22 item 24; FR-57; AD-14). Pure.

Only what a selector says for certain narrows the themes; every doubt keeps all of them, so a rule is never left out of
a theme it may apply in. Read are the subject and its ancestors (a compound followed by a space or `>`), the arguments of
`:is()` / `:where()` included; a sibling, `:not()` and `:has()` say nothing. In them a class, id or attribute that stands
in the selector of declared themes (`.dark`) means those themes, and `[data-theme="x"]` the theme `x` (`brand/x`) when no
declared selector has it. Several of them mean the themes they share; when they share none, the one nearest the subject
wins, as a theme inside another one does. A selector list applies in the themes of all its members.

A member whose subject or ancestor is `:disabled`, `[disabled]` or `[aria-disabled="true"]` styles an inactive component:
WCAG 1.4.3 asks no contrast of it, so it applies in no theme here.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from ..tokens import canonical_selector
from .source_limits import SourceRefused, component_values

_COMBINATORS = frozenset(">+~")
_SIBLINGS = frozenset("+~")
_DESCENDANT = " "
_ANY_OF = frozenset({"is", "where", "matches", "-webkit-any", "-moz-any"})
_DISABLED_PSEUDO = "disabled"
_DISABLED = frozenset({"[disabled]", '[disabled=""]', '[aria-disabled="true"]'})
_THEME_ATTRIBUTE = '[data-theme="'
_THEME_ATTRIBUTE_END = '"]'
_THEME_SEPARATOR = "/"  # of a Framework theme key: `brand/theme`


@dataclass(frozen=True)
class _Reach:
    """Where a compound, member or list applies: `themes` None means nothing is said."""

    themes: frozenset[str] | None = None
    disabled: bool = False


def _split(nodes: Sequence[Any], sep: str) -> list[list[Any]]:
    groups: list[list[Any]] = [[]]
    for n in nodes:
        if n == sep:
            groups.append([])
        elif n.type != "comment":
            groups[-1].append(n)
    return groups


def _compounds(member: Sequence[Any]) -> list[tuple[list[Any], str]]:
    """The compounds of one selector, each with the combinator after it (empty for the subject)."""
    out: list[tuple[list[Any], str]] = []
    current: list[Any] = []
    combinator = ""
    for n in member:
        if n.type == "whitespace" or (n.type == "literal" and n.value in _COMBINATORS):
            combinator = _DESCENDANT if n.type == "whitespace" and combinator not in _COMBINATORS else (
                combinator if n.type == "whitespace" else n.value)
            continue
        if combinator and current:
            out.append((current, combinator))
            current = []
        combinator = ""
        current.append(n)
    return [*out, (current, "")] if current else out


def _atoms(compound: Sequence[Any]) -> list[str]:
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


def _alternatives(compound: Sequence[Any]) -> list[list[list[Any]]]:
    """The selector lists of the `:is()` / `:where()` of a compound."""
    return [_split(n.arguments, ",") for before, n in zip([None, *compound], compound)
            if n.type == "function" and before == ":" and n.lower_name in _ANY_OF]


def _said(compounds: Sequence[tuple[list[Any], str]]) -> list[list[Any]]:
    """The subject and its ancestors."""
    return [c for c, combinator in compounds if combinator not in _SIBLINGS]


class RuleThemes:
    """The themes of one App scope and the selectors that name them (`None`: a Framework theme, no selector)."""

    def __init__(self, themes: Mapping[str, str | None]) -> None:
        self.names = frozenset(themes)
        self._by_atom: dict[str, set[str]] = {}
        for name, selector in themes.items():
            if selector is not None:
                self._declare(name, _split(component_values(selector), ","))

    def _declare(self, name: str, members: Sequence[Sequence[Any]]) -> None:
        for member in members:
            for compound in _said(_compounds(member)):
                for atom in _atoms(compound):
                    self._by_atom.setdefault(atom, set()).add(name)
                for inner in _alternatives(compound):
                    self._declare(name, inner)

    def _named(self, atom: str) -> frozenset[str] | None:
        declared = self._by_atom.get(atom)
        if declared is None and atom.startswith(_THEME_ATTRIBUTE) and atom.endswith(_THEME_ATTRIBUTE_END):
            value = atom[len(_THEME_ATTRIBUTE):-len(_THEME_ATTRIBUTE_END)]
            declared = {n for n in self.names if n == value or n.endswith(_THEME_SEPARATOR + value)}
        return frozenset(declared) if declared else None

    def _compound(self, compound: Sequence[Any]) -> _Reach:
        atoms = _atoms(compound)
        inner = [self._list(members) for members in _alternatives(compound)]
        disabled = any(a in _DISABLED for a in atoms) or any(r.disabled for r in inner) or any(
            n.type == "ident" and n.lower_value == _DISABLED_PSEUDO and before == ":"
            for before, n in zip([None, *compound], compound))
        said = [s for s in (*(self._named(a) for a in atoms), *(r.themes for r in inner)) if s is not None]
        if not said:
            return _Reach(None, disabled)
        # On one element there is no nearer one: when they share no theme, any of them may be meant.
        return _Reach(frozenset.intersection(*said) or frozenset.union(*said), disabled)

    def _member(self, member: Sequence[Any]) -> _Reach:
        reach = _Reach()
        for compound in reversed(_said(_compounds(member))):  # from the subject outwards
            found = self._compound(compound)
            themes = found.themes if reach.themes is None else (
                reach.themes if found.themes is None else (reach.themes & found.themes or reach.themes))
            reach = _Reach(themes, reach.disabled or found.disabled)
        return reach

    def _list(self, members: Sequence[Sequence[Any]]) -> _Reach:
        """Of a selector list: the members of a disabled component count only when all of them are."""
        reaches = [self._member(m) for m in members]
        active = [r for r in reaches if not r.disabled]
        if not active:
            return replace(self._union(reaches), disabled=True)
        return self._union(active)

    @staticmethod
    def _union(reaches: Sequence[_Reach]) -> _Reach:
        themes = [r.themes for r in reaches if r.themes is not None]
        return _Reach(frozenset().union(*themes) if len(themes) == len(reaches) else None)

    def of(self, selector: str | None) -> frozenset[str]:
        """The themes a rule is checked in (module text), none for the rule of a disabled component."""
        if selector is None:
            return self.names
        try:
            members = _split(component_values(selector), ",")
        except SourceRefused:  # nesting written out can be deeper than its source: too deep to read says nothing
            return self.names
        reach = self._list(members)
        if reach.disabled:
            return frozenset()
        return self.names if reach.themes is None else reach.themes
