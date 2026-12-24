"""Check `select-appearance` (CMP-004; feedback on alpha.10, point 4): a `select` with its own border or background and
without `appearance: none`.

Safari then draws a menu button of its own height and ignores `min-height`: a control token of 44px is 23px on an iPhone.
The rules of one file are read together: a rule styles a `select` when its subject is one (`select`, `.field select`,
`:is(input, select)`), and `appearance` counts when a rule of the file that reaches the same elements sets it to anything
but `auto`. `select[multiple]` and `select[size]` are lists, drawn as styled; a CSS reset (no border, no background, a corner
radius) draws nothing. A `select` styled only through a class of its own (`.input`) is not seen: a CSS file does not say
which element has the class.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from ..facts import DECLARATION, DeclarationFact, Diagnostic, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..selector_parts import Member, members
from .declaration import CheckContext, CheckDecl

SELECT_APPEARANCE_CHECK_ID = "select-appearance"
SELECT_APPEARANCE_RULE_ID = "CMP-004"
SELECT_APPEARANCE_MESSAGE = ("A select with its own border or background needs appearance: none (and its own arrow), "
                             "or Safari ignores its height")
SELECT_TAG = "select"
_LISTS = ("[multiple", "[size")
_APPEARANCE = frozenset({"appearance", "-webkit-appearance"})
_NATIVE = frozenset({"auto", "menulist", "initial", "unset", "revert", "revert-layer"})
_NO_STYLE = frozenset({"inherit", "initial", "unset", "revert", "revert-layer"})
_STYLED = ("border", "background")
_NOT_DRAWN = ("border-spacing", "border-collapse")
# What a CSS reset sets: no border, no background.
_NOTHING = re.compile(r"(?:0[a-z%]*|none|transparent)(?=\s|$)", re.IGNORECASE)
_RADIUS = "-radius"


def _styles(f: DeclarationFact) -> bool:
    return (f.property.startswith(_STYLED) and f.property not in _NOT_DRAWN and not f.property.endswith(_RADIUS)
            and f.value.strip().lower() not in _NO_STYLE and _NOTHING.match(f.value.strip()) is None)


def _selects(selector: str) -> list[Member]:
    return [m for m in members(selector) if m[-1].tag == SELECT_TAG and not m[-1].pseudo
            and not any(a.startswith(_LISTS) for a in m[-1].atoms)]


def _reaches(rule: Member, member: Member) -> bool:
    """Whether the rule `rule` applies to what `member` matches: its subject covers it, its ancestors are among them."""
    return (rule[-1].covers(member[-1]) and not rule[-1].states - member[-1].states
            and all(any(r.covers(m) for m in member[:-1]) for r in rule[:-1]))


def select_appearance_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                             ctx: CheckContext) -> list[dict[str, Any]]:
    declared = [f for f in facts if isinstance(f, DeclarationFact) and f.context and not f.context[-1].startswith("@")]
    drawn = [m for f in declared if f.property in _APPEARANCE and f.value.strip().lower() not in _NATIVE
             for m in members(f.context[-1]) if m[-1].tag in (None, SELECT_TAG)]
    issues: list[dict[str, Any]] = []
    seen: set[str] = set()  # one Issue per selector, at its first border or background
    for f in declared:
        selector = f.context[-1]
        if not _styles(f) or selector in seen or SELECT_TAG not in selector.lower():
            continue
        bare = [m for m in _selects(selector) if not any(_reaches(r, m) for r in drawn)]
        if bare:
            seen.add(selector)
            issues.append({"file": f.file, "line": f.line, "column": f.column, "property": f.property, "value": f.value,
                           "ruleId": SELECT_APPEARANCE_RULE_ID, "message": SELECT_APPEARANCE_MESSAGE,
                           CHECK_ID_FIELD: SELECT_APPEARANCE_CHECK_ID, SNIPPET_FIELD: f.snippet})
    return issues


CHECK = CheckDecl(SELECT_APPEARANCE_CHECK_ID, (SELECT_APPEARANCE_RULE_ID,), frozenset({DECLARATION}),
                  select_appearance_issues)
