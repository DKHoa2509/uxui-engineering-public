"""The background behind a place that paints none (feedback on alpha.10, point 18), read from the same file.

Elements: the nearest ancestor (`ElementFact.parent_id`) with a background class or `style`. The search ends, and the
page background stays assumed, at anything that may paint one unseen: a component, an element with a class this file does
not explain, a background that is an image, raw, unresolved or changes with a variant (`dark:bg-…`).
CSS rules: another rule of the file that paints the same element (`.btn` of `.btn.primary`), then what its selector names
around it (`.nav` of `.nav a`), nearest first; the more specific rule wins, then the later one. A background that also
depends on something the place does not say (a theme, a media query, another ancestor) ends the search.
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import replace

from ..adapters import is_non_design
from ..facts import DECLARATION, ClassTokenFact, DeclarationFact, ElementFact, Fact
from ..selector_parts import SIBLINGS, Member, members
from .class_worlds import chosen, of_table
from .contrast_use import (BACKGROUND, BACKGROUND_IMAGE, BACKGROUND_SHORTHAND, MIXED_CHOICES, Place, Side, Use, class_background,
                           rule_background)

_CLASS_ATTRIBUTES = frozenset({"class", "classname"})
_BACKGROUNDS = (BACKGROUND, BACKGROUND_SHORTHAND, BACKGROUND_IMAGE)
_Rule = tuple[int, Member, tuple[str, ...], Side]  # source order, one selector, at-rules around it, background
_Rules = dict[str, list[_Rule]]  # by one class, id or attribute of the subject, else its tag: a rule is looked up


def _behind(place: Place, use: Use | None) -> Place:
    if use is None:
        return place
    if of_table(use.fact):  # one entry of several: which one is behind the text is not known
        return replace(place, unknown_bg=True, cause=MIXED_CHOICES, at=use.fact)
    return replace(place, bg=replace(use, label=f"{use.label} (line {use.fact.line})"), maybe=place.maybe or chosen(use.fact))


def _bare(place: Place) -> bool:
    return place.fg is not None and place.bg is None and not (place.raw or place.unknown_bg or place.unknown)


def _may_paint(el: ElementFact, classes: Sequence[ClassTokenFact], read_classes: bool) -> bool:
    if el.tag[:1].isupper() or "." in el.tag or "-" in el.tag:
        return True  # a component or custom element
    if not read_classes:
        return any(name.lower() in _CLASS_ATTRIBUTES for name, _ in el.attributes)
    return any(f.declarations is None and not is_non_design(f.raw.rsplit(":", 1)[-1])
               or any(p in _BACKGROUNDS for p, _ in f.declarations or ()) for f in classes)


def element_backgrounds(places: Sequence[Place], facts: Sequence[Fact], read_classes: bool) -> list[Place]:
    """`places` of elements with the background behind them; `read_classes`: the facts hold the classes."""
    if not any(_bare(p) and p.element is not None for p in places):
        return list(places)
    elements: dict[int, ElementFact] = {}
    classes: dict[int, list[ClassTokenFact]] = {}
    styles: dict[int, list[DeclarationFact]] = {}
    current = 0
    for f in facts:
        if isinstance(f, ElementFact):
            elements[f.element_id], current = f, f.element_id
        elif isinstance(f, ClassTokenFact) and f.element_id is not None:
            classes.setdefault(f.element_id, []).append(f)
        elif isinstance(f, DeclarationFact) and not f.context and f.property in _BACKGROUNDS:
            styles.setdefault(current, []).append(f)

    found: dict[int, Use | None] = {}  # element -> the background behind its text: a deep tree is climbed once

    def behind(start: int | None) -> Use | None:
        at, climbed, use = start, [], None
        while at is not None and at in elements and at not in found:
            climbed.append(at)
            stop, use = step(at)
            if stop:
                break
            at = elements[at].parent_id
        else:
            use = found.get(at) if at is not None else None
        found.update(dict.fromkeys(climbed, use))
        return use

    def step(at: int) -> tuple[bool, Use | None]:
        """Whether the climb ends at this element, and the background it gives."""
        own = classes.get(at, [])
        side = rule_background(styles.get(at, []))
        if side.nothing:
            side = class_background([f for f in own if not f.variants])
            if side.use is not None and any(p in _BACKGROUNDS for f in own if f.variants
                                            for p, _ in f.declarations or ()):
                return True, None  # another background in a theme or state
        if not side.nothing:
            return True, side.use if side.cause is None and not side.raw else None
        return _may_paint(elements[at], own, read_classes), None

    return [_behind(p, behind(p.element)) if _bare(p) and p.element is not None else p for p in places]


def _rules(facts: Sequence[Fact]) -> Iterator[_Rule]:
    groups: dict[tuple[str, ...], list[DeclarationFact]] = {}
    for f in facts:
        if (isinstance(f, DeclarationFact) and f.kind == DECLARATION and f.context and f.property in _BACKGROUNDS
                and not f.context[-1].startswith("@")):
            groups.setdefault(f.context, []).append(f)
    for order, (context, decls) in enumerate(groups.items()):
        side = rule_background(decls)
        if not side.nothing:
            for member in members(context[-1]):
                yield order, member, context[:-1], side


def _covers(rule: Member, chain: Member) -> bool:
    """Whether `rule` matches whenever `chain` does: its compounds cover the last ones of `chain`."""
    return len(rule) <= len(chain) and all(
        r.covers(c) and r.states <= c.states for r, c in zip(reversed(rule), reversed(chain)))


def _painted(chain: Member, at_rules: tuple[str, ...], rules: _Rules) -> tuple[bool, Use | None]:
    """Whether a rule may paint the last compound of `chain`, and the background when it is known."""
    subject = chain[-1]
    found = [r for key in (*subject.atoms, subject.tag or "") for r in rules.get(key, ())
             if r[1][-1].covers(subject) and r[1][-1].states <= subject.states]
    if not found:
        return False, None
    if any(not _covers(r[1], chain) or (r[2] and r[2] != at_rules) or r[3].use is None or r[3].cause for r in found):
        return True, None
    return True, max(found, key=lambda r: (sum(c.weight for c in r[1]), r[0]))[3].use


def _behind_rule(place: Place, rules: _Rules) -> Use | None:
    uses: list[Use | None] = []
    for member in members(place.selector or ""):
        use = None
        for end in range(len(member), 0, -1):
            if end < len(member) and member[end - 1].after in SIBLINGS:
                continue
            painted, use = _painted(member[:end], place.context[:-1], rules)
            if painted:
                break
        uses.append(use)
    first = uses[0] if uses else None
    return first if first is not None and all(u is not None and u.fact is first.fact for u in uses) else None


def rule_backgrounds(places: Sequence[Place], facts: Sequence[Fact]) -> list[Place]:
    """`places` of CSS rules with the background behind them."""
    if not any(_bare(p) and p.selector is not None for p in places):
        return list(places)
    rules: _Rules = {}
    for rule in _rules(facts):
        subject = rule[1][-1]
        if subject.atoms or subject.tag:  # `*` says nothing about one element
            rules.setdefault(min(subject.atoms) if subject.atoms else subject.tag or "", []).append(rule)
    return [_behind(p, _behind_rule(p, rules)) if _bare(p) and p.selector is not None else p for p in places]
