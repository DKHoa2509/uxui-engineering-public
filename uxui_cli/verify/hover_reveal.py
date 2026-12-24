"""Parts of a page shown only under the mouse pointer (A11Y-002; feedback on alpha.10, point 6). Pure, over the facts of
one file; the Check `hover-action` reports the actions among them, `consistencySignals` lists the rest for review.

A part is hidden (`opacity: 0`, `visibility: hidden`, `display: none`) and a `:hover` rule shows it. It is fine when it
also shows on focus (`:focus-within`, `:focus-visible`) and there is a way without a mouse: it is hidden only where a
mouse is (`@media (hover: hover)`), a `(hover: none)` or `(pointer: coarse)` rule shows it. Any other state that shows it
(`.open`, `[aria-expanded="true"]`, `:checked`) is a way of its own for both. Read are CSS rules by their selectors, and
the classes of one element (`opacity-0 group-hover:opacity-100`). Whether a part is an action comes from its tag, its
class name (`row-actions`, `btn-delete`) or a button inside it; a tooltip or a card overlay is none.
"""
from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from .facts import DECLARATION, ClassTokenFact, DeclarationFact, ElementFact, Fact
from .selector_parts import Compound, Member, members

_ACTION_TAGS = frozenset({"button", "a", "input", "select", "textarea", "summary"})
_ACTION_COMPONENT = re.compile(r"(?:Button|Link|Btn)$")
_ACTION_WORDS = frozenset({"btn", "button", "buttons", "action", "actions", "toolbar", "menu", "submenu", "close",
                           "delete", "edit", "remove", "more", "control", "controls", "kebab"})
_WORD = re.compile(r"[A-Z]?[a-z]+")
_NOT_ACTION_WORDS = frozenset({"tooltip", "tip", "hint", "overlay", "backdrop"})
HOVER_MEDIA = re.compile(r"\((?:any-)?(?:hover\s*:\s*hover|pointer\s*:\s*fine)\)", re.IGNORECASE)
_TOUCH_MEDIA = re.compile(r"\((?:any-)?(?:hover\s*:\s*none|pointer\s*:\s*coarse)\)", re.IGNORECASE)
_HOVER, _FOCUS = "hover", ("focus", "focus-within", "focus-visible")
_NOT_STATES = frozenset({"not", "has", "root", "host", "first-child", "last-child", "nth-child", "only-child"})
_HIDDEN_CLASSES = {"opacity-0": "opacity", "invisible": "visibility", "hidden": "display"}
_SHOWN_CLASSES = {"visible": "visibility", **{c: "display" for c in (
    "block", "flex", "inline", "inline-block", "inline-flex", "grid", "inline-grid", "contents")}}
_OPACITY_SHOWN = re.compile(r"^opacity-(?!0$)(?:\d+|\[.+\])$")
_ZERO = re.compile(r"(?:0+(?:\.0*)?|\.0+)%?")  # linear: no zero can be read two ways
_PLACE_VARIANTS = frozenset({"sm", "md", "lg", "xl", "2xl", "pointer-fine", "dark", "motion-safe", "motion-reduce"})


@dataclass(frozen=True)
class HoverReveal:
    """`fact`: where the part is hidden; `focus` / `touch`: it also shows on focus / without a mouse; `action`: it is or
    holds a control, as far as the file says."""

    fact: Fact
    focus: bool
    touch: bool
    action: bool


def _hides(prop: str, value: str) -> bool:
    v = value.strip().lower()
    return (prop == "opacity" and _ZERO.fullmatch(v) is not None) or (prop, v) in (
        ("visibility", "hidden"), ("display", "none"))


def _action_name(subject: Compound) -> bool:
    words = {w.lower() for a in subject.atoms if a[0] in ".#" for w in _WORD.findall(a)}
    return (subject.tag in _ACTION_TAGS or bool(words & _ACTION_WORDS)) and not words & _NOT_ACTION_WORDS


def _states(member: Member) -> frozenset[str]:
    return frozenset().union(*(c.states for c in member)) - _NOT_STATES


def _same_part(a: Compound, b: Compound) -> bool:
    return a.tag == b.tag and a.atoms >= b.atoms


def rule_reveals(facts: Sequence[Fact]) -> Iterator[HoverReveal]:
    """Of CSS rules: a hidden part and the rules of the file that show the same part."""
    decls = [f for f in facts if isinstance(f, DeclarationFact) and f.kind == DECLARATION and f.context
             and f.property in ("opacity", "visibility", "display") and not f.context[-1].startswith("@")]
    if not any(":hover" in f.context[-1] for f in decls):
        return
    # The rules showing something, by property and by what their subject names: a part is looked up, never compared
    # with every rule of the file.
    shown: dict[tuple[str, str], list[tuple[DeclarationFact, Member]]] = {}
    for f in decls:
        if not _hides(f.property, f.value):
            for m in members(f.context[-1]):
                for key in m[-1].atoms or (m[-1].tag or "",):
                    shown.setdefault((f.property, key), []).append((f, m))
                if m[-1].atoms and m[-1].tag:
                    shown.setdefault((f.property, m[-1].tag), []).append((f, m))
    seen: set[tuple[str, frozenset[str]]] = set()
    for f in decls:
        if not _hides(f.property, f.value):
            continue
        for member in members(f.context[-1]):
            part = member[-1]
            if _states(member) or part.pseudo or not (part.atoms or part.tag):
                continue
            if (part.tag or "", part.atoms) in seen:
                continue
            key = min(part.atoms) if part.atoms else part.tag or ""
            ways = [(d, m) for d, m in shown.get((f.property, key), ()) if _same_part(m[-1], part)]
            hovered = [m for _, m in ways if _HOVER in _states(m)]
            if not hovered:
                continue
            seen.add((part.tag or "", part.atoms))
            own = HOVER_MEDIA.search(" ".join(f.context[:-1])) is not None
            focus = any(_states(m) & set(_FOCUS) for _, m in ways)
            touch = own or any(_TOUCH_MEDIA.search(" ".join(d.context[:-1])) for d, _ in ways)
            other = any(_other_way(m, part) for _, m in ways)
            yield HoverReveal(f, focus or other, touch or other, _action_name(part))


def _other_way(member: Member, part: Compound) -> bool:
    """A state that is neither hover nor focus shows it: `:checked`, or a class or attribute added to the part
    (`.menu.open`) or standing on what is around it (`[aria-expanded="true"] .menu`)."""
    states = _states(member)
    if _HOVER in states or states & set(_FOCUS):
        return False
    return bool(states) or member[-1].atoms > part.atoms or any(
        "[" in a or ".is-" in a or ".open" in a or ".active" in a for c in member[:-1] for a in c.atoms)


def _base(f: ClassTokenFact) -> str:
    return (f.raw[len(":".join(f.variants)) + 1:] if f.variants else f.raw).strip("!")


def class_reveals(facts: Sequence[Fact]) -> Iterator[HoverReveal]:
    """Of the classes of one element (Tailwind)."""
    elements = {f.element_id: f for f in facts if isinstance(f, ElementFact)}
    groups: dict[int, list[ClassTokenFact]] = {}
    for f in facts:
        if isinstance(f, ClassTokenFact) and f.element_id is not None:
            groups.setdefault(f.element_id, []).append(f)
    holders: set[int] | None = None
    for element_id, group in groups.items():
        for f in group:
            prop = _HIDDEN_CLASSES.get(_base(f))
            places = [v for v in f.variants if v in _PLACE_VARIANTS or HOVER_MEDIA.search(v)]
            if prop is None or len(places) != len(f.variants):
                continue
            ways = [o.variants for o in group if o.variants and (
                _SHOWN_CLASSES.get(_base(o)) == prop or (prop == "opacity" and _OPACITY_SHOWN.match(_base(o))))]
            if not any(_HOVER in v for way in ways for v in way if not HOVER_MEDIA.search(v)):
                continue
            holders = _holders(elements) if holders is None else holders
            focus = any(s in v for way in ways for v in way for s in _FOCUS)
            touch = bool(places) or any("pointer-coarse" in v or _TOUCH_MEDIA.search(v) for way in ways for v in way)
            other = any(all(_HOVER not in v and "focus" not in v for v in way)
                        and any("[" in v or "aria-" in v or "data-" in v or "open" in v for v in way) for way in ways)
            yield HoverReveal(f, focus or other, touch or other, element_id in holders)
            break


def _is_action(el: ElementFact) -> bool:
    return el.tag in _ACTION_TAGS or _ACTION_COMPONENT.search(el.tag) is not None


def _holders(elements: dict[int, ElementFact]) -> set[int]:
    """The elements that are an action or hold one."""
    out: set[int] = set()
    for el in elements.values():
        at: int | None = el.element_id if _is_action(el) else None
        while at is not None and at not in out:
            out.add(at)
            at = elements[at].parent_id if at in elements else None
    return out


def reveals(facts: Sequence[Fact]) -> list[HoverReveal]:
    """Every hover-only part of one file that lacks focus or a way without a mouse."""
    return [r for r in (*rule_reveals(facts), *class_reveals(facts)) if not (r.focus and r.touch)]
