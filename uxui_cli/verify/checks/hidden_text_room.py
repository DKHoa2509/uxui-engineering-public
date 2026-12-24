"""Check `hidden-text-room` (RSP-001): text hidden from sight that still takes its full width.

`position: absolute; clip-path: inset(50%)` hides what is drawn, not the box: without a small width and `overflow: hidden`
the text still counts for the scrollable area around it, and a list with `overflow: auto` scrolls sideways. So an Issue is
a rule that hides this way when no rule of the file reaching the same elements gives a width, or none contains the
overflow. Left alone: a reveal (`clip-path` under a transition or an animation, `@keyframes`) and a box held on both sides
(`inset: 0`), whose width is not the one of its text. Only the rules of CSS files are read: an inline style beside classes
does not say what the classes set.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from ..facts import DECLARATION, DeclarationFact, Diagnostic, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..selector_parts import Member, members, reaches
from .declaration import CheckContext, CheckDecl

HIDDEN_TEXT_CHECK_ID = "hidden-text-room"
HIDDEN_TEXT_RULE_ID = "RSP-001"
HIDDEN_TEXT_MESSAGE = ("Visually hidden text still takes its full width and can make its container scroll sideways; "
                       "add width: 1px and overflow: hidden, or use [data-ds-visually-hidden] of runtime.css")
_CLIP = "clip-path"
_CLIPPED_AWAY = re.compile(r"inset\((?:\s*(?:[5-9]\d|100)%)+\s*\)", re.IGNORECASE)
_WIDTHS = frozenset({"width", "max-width", "inline-size", "max-inline-size"})
_OF_THE_TEXT = frozenset({"auto", "none", "max-content", "fit-content", "initial", "unset", "revert", "revert-layer"})
_OVERFLOWS = frozenset({"overflow", "overflow-x", "overflow-inline"})
_CONTAINED = re.compile(r"\b(?:paint|strict|content)\b", re.IGNORECASE)
_MOVES = re.compile(r"\b(?:clip-path|all)\b", re.IGNORECASE)
_SIDES = (frozenset({"left", "inset-inline-start"}), frozenset({"right", "inset-inline-end"}))
_ANY = "*"

_Rules = dict[str, list[tuple[DeclarationFact, Member]]]


def _value(f: DeclarationFact) -> str:
    return f.value.strip().lower()


def _by_name(decls: Sequence[DeclarationFact]) -> _Rules:
    """The rules by one name of their subject: a hidden part is looked up, never compared with every rule of the file."""
    rules: _Rules = {}
    for f in decls:
        for m in members(f.context[-1]):
            rules.setdefault(min(m[-1].atoms) if m[-1].atoms else m[-1].tag or _ANY, []).append((f, m))
    return rules


def _reaching(rules: _Rules, member: Member) -> list[DeclarationFact]:
    names = (*member[-1].atoms, member[-1].tag, _ANY)
    return [f for name in names if name for f, rule in rules.get(name, ()) if reaches(rule, member)]


def _keeps_room(decls: Sequence[DeclarationFact]) -> bool:
    """Whether an element with these declarations is out of the flow and as wide as its text, or lets the text out."""
    sides = {f.property for f in decls if _value(f) != "auto"}
    if not any(f.property == "position" and _value(f) == "absolute" for f in decls):
        return False
    if all(side & sides for side in _SIDES) or any(
            f.property in ("inset", "inset-inline") and "auto" not in _value(f) for f in decls):
        return False
    if any(f.property.startswith("animation") or (
            f.property in ("transition", "transition-property", "will-change") and _MOVES.search(f.value)) for f in decls):
        return False
    narrow = any(f.property in _WIDTHS and _value(f) not in _OF_THE_TEXT for f in decls)
    closed = any((f.property in _OVERFLOWS and "visible" not in _value(f))
                 or (f.property == "contain" and _CONTAINED.search(f.value)) for f in decls)
    return not (narrow and closed)


def hidden_text_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                       ctx: CheckContext) -> list[dict[str, Any]]:
    decls = [f for f in facts if isinstance(f, DeclarationFact) and f.context and not f.context[-1].startswith("@")
             and not any("keyframes" in c for c in f.context)]
    hiding = [f for f in decls if f.property == _CLIP and _CLIPPED_AWAY.fullmatch(f.value.strip())]
    if not hiding:
        return []
    rules = _by_name(decls)
    issues: list[dict[str, Any]] = []
    seen: set[str] = set()  # one Issue per selector
    for f in hiding:
        selector = f.context[-1]
        if selector in seen:
            continue
        seen.add(selector)
        if any(_keeps_room(_reaching(rules, m)) for m in members(selector)):
            issues.append({"file": f.file, "line": f.line, "column": f.column, "property": f.property, "value": f.value,
                           "ruleId": HIDDEN_TEXT_RULE_ID, "message": HIDDEN_TEXT_MESSAGE,
                           CHECK_ID_FIELD: HIDDEN_TEXT_CHECK_ID, SNIPPET_FIELD: f.snippet})
    return issues


CHECK = CheckDecl(HIDDEN_TEXT_CHECK_ID, (HIDDEN_TEXT_RULE_ID,), frozenset({DECLARATION}), hidden_text_issues)
