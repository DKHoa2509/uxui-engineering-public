"""One component built in several CSS files of the run (CMP-002, ARC-004; feedback on alpha.11, point 51): the
`consistencySignals` note `repeatedComponentBuilds`. Never an Issue, a status or a gap.

A rule builds a component when it sets two or more of background, border and radius from the tokens of one family
(`--ds-component-badge-*`); a rule for a state only (`:hover`, `:disabled`) is a variant of one. Files are counted over the
whole run, not per App scope: copies often stand one in each app. In a narrow `--scope` only the changed files are read, so
the list is whole only with `--scope full`. A family used in two files is common and says nothing; `menu` has no tokens of
its own and is not seen.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

from .facts import DECLARATION, DeclarationFact, Fact
from .file_kinds import CSS_EXT
from .selector_parts import members

REPEATED_COMPONENT_BUILDS = "repeatedComponentBuilds"
_KINDS = {"background": "background", "background-color": "background", "border": "border", "border-color": "border",
          "border-radius": "radius"}
_FAMILY = re.compile(r"var\(\s*--ds-component-(badge|button|card|dialog|input|table)-")
# Pseudo-classes that name which element, not a state it is in.
_NOT_STATES = frozenset({"not", "has", "root", "host", "first-child", "last-child", "nth-child", "only-child",
                         "first-of-type", "last-of-type"})
_MIN_KINDS = 2
_MIN_FILES = 2

Build = tuple[str, int, str]  # (family, line, selector)


def _only_states(selector: str) -> bool:
    found = members(selector)
    return bool(found) and all(m[-1].pseudo or m[-1].states - _NOT_STATES for m in found)


def file_builds(rel: str, facts: Sequence[Fact]) -> tuple[Build, ...]:
    """The rules of one CSS file that build a component, in source order."""
    if PurePosixPath(rel).suffix.lower() != CSS_EXT:
        return ()
    groups: dict[tuple[str, tuple[str, ...]], dict[str, int]] = {}  # (family, rule) -> kind -> its first line
    for f in facts:
        if (isinstance(f, DeclarationFact) and f.kind == DECLARATION and f.property in _KINDS and f.context
                and not f.context[-1].startswith("@")):
            for family in _FAMILY.findall(f.value):
                groups.setdefault((family, f.context), {}).setdefault(_KINDS[f.property], f.line)
    return tuple((family, min(kinds.values()), context[-1]) for (family, context), kinds in groups.items()
                 if len(kinds) >= _MIN_KINDS and not _only_states(context[-1]))


def aggregate_builds(files: Iterable[tuple[str, Sequence[Build]]], owner: Mapping[str, str],
                     limit: int) -> list[dict[str, Any]]:
    """The components built in two or more files (`files` in path order), each with at most `limit` lines and selectors."""
    by_family: dict[str, list[dict[str, Any]]] = {}
    for rel, builds in files:
        for family in sorted({b[0] for b in builds}):
            own = [b for b in builds if b[0] == family]
            by_family.setdefault(family, []).append({
                "appScope": owner.get(rel, "default"), "file": rel, "lines": sorted({b[1] for b in own})[:limit],
                "selectors": list(dict.fromkeys(b[2] for b in own))[:limit]})
    return [{"component": family, "fileCount": len(found), "files": found}
            for family, found in sorted(by_family.items()) if len(found) >= _MIN_FILES]
