"""Rules that draw the whole edge of a control with the divider color (FND-003; feedback on alpha.11, point 47). Pure, over
the facts of one file: the Check `field-border` reports fields, the note `dividerButtonBorders` lists buttons.

The divider is decorative: nothing holds it to the 3:1 a control boundary needs (the Framework value is 1.2:1 on a light
surface). Read are `border` and `border-color` with the divider on every side: an underline or a list line
(`border-bottom`) is no edge. The other rules of the file that reach the same element count as in the cascade: a side
without a line and a side whose winning color is another one say nothing. A rule in a media or container query counts only
for a declaration in the same query. When the order of two `@layer`s decides, nothing is said. Not seen: a class that a
field or a button has in another file, a color behind a custom property of the repo, `style` and utility classes.
"""
from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace

from .border_sides import BORDER_PROPERTIES, COLOR, Longhand, border_sides, parts
from .facts import DECLARATION, CssValueToken, DeclarationFact, Fact
from .selector_parts import SIBLINGS, Compound, Member, members, reaches
from .use_contrast import ScopePalette

_WHOLE = frozenset({"border", "border-color"})
DIVIDER_TOKENS = frozenset({"--ds-semantic-color-border-divider", "--ds-component-card-border",
                            "--ds-component-table-divider"})
_DIVIDER_ROLES = frozenset({"semantic.color.border.divider", "component.card.border", "component.table.divider"})
# A repo token bridged to a control border too is one: `token-contrast` checks its 3:1.
_CONTROL_ROLES = frozenset({"semantic.color.border.control", "component.input.border"})
# No edge at rest on a screen: other media, and the values a transition starts from.
_ELSEWHERE = ("print", "forced-colors", "@starting-style")
_LAYER, _SUPPORTS = "@layer", "@supports"
_PUNCTUATION = re.compile(r"\s*([:(),<>=])\s*")
_OFF_STATES = frozenset({"disabled", "read-only"})
_IN_USE_STATES = frozenset({"enabled", "read-write"})
_OFF_ATTRIBUTES = ("[disabled", "[readonly", "[aria-disabled", "[aria-readonly")
# On the subject of another rule these hold for every control in use; what a `:not(…)` leaves out is not read.
_TAKEN_TO_MATCH = _IN_USE_STATES | {"not"}
_PAGE_TAGS, _ROOT = frozenset({"html", "body"}), frozenset({"root"})


@dataclass(frozen=True)
class _Rule:
    """One declaration for one selector of its rule: `order` in the file, `layers` and `conditions` around it. `reach`:
    `member` without what every control in use on every page meets."""

    fact: DeclarationFact
    sides: Mapping[Longhand, bool]
    member: Member
    reach: Member
    weight: int
    order: int
    layers: tuple[str, ...]
    conditions: frozenset[str]

    @property
    def whole(self) -> bool:
        """Whether it gives all four sides the divider color."""
        return self.fact.property in _WHOLE and all(v for (_, aspect), v in self.sides.items() if aspect == COLOR)


def _is_divider(token: CssValueToken, palette: ScopePalette | None) -> bool:
    if token.type != "function" or (token.name or "").lower() != "var":
        return False
    name = next((str(t.value) for t in parts(token.children)), "")
    roles = frozenset(palette.roles(name)) if palette is not None else frozenset()
    return name in DIVIDER_TOKENS or (bool(roles & _DIVIDER_ROLES) and not roles & _CONTROL_ROLES)


def _elsewhere(f: DeclarationFact) -> bool:
    return any(word in c.lower() for c in f.context[:-1] for word in _ELSEWHERE)


def _is_off(c: Compound) -> bool:
    return bool(c.states & _OFF_STATES or c.excluded & _IN_USE_STATES
                or any(a.startswith(_OFF_ATTRIBUTES) for a in c.atoms))


def _in_use(member: Member) -> bool:
    """Whether the element can be used: neither it nor an element around it (`fieldset:disabled`) is turned off."""
    around = (*member[:-1], *(o for c in member for o in c.outside))
    return not (_is_off(member[-1]) or any(_is_off(c) for c in around if c.after not in SIBLINGS))


def _on_every_page(c: Compound) -> bool:
    return not c.atoms and c.states <= _ROOT and (c.tag is None or c.tag in _PAGE_TAGS)


def _reach(member: Member) -> Member:
    subject = member[-1]
    return (*(c for c in member[:-1] if not _on_every_page(c)), replace(subject, states=subject.states - _TAKEN_TO_MATCH))


def _condition(text: str) -> str:
    return _PUNCTUATION.sub(r"\1", " ".join(text.split())).lower()


def _rules(declared: Sequence[DeclarationFact], palette: ScopePalette | None) -> Iterator[_Rule]:
    for order, f in enumerate(declared):
        around = f.context[:-1]
        layers = tuple(" ".join(c.split()) for c in around if c.lower().startswith(_LAYER))
        conditions = frozenset(_condition(c) for c in around if not c.lower().startswith((_LAYER, _SUPPORTS)))
        sides = border_sides(f, lambda t: _is_divider(t, palette))
        for m in members(f.context[-1]):
            if _in_use(m):
                yield _Rule(f, sides, m, _reach(m), sum(c.weight for c in m), order, layers, conditions)


def _wins(a: _Rule, b: _Rule, unsure: bool) -> bool:
    """Whether `a` wins over `b` on an element both reach; `unsure`: the answer when the order of two layers decides."""
    if a.fact.important != b.fact.important:
        return a.fact.important
    if a.layers != b.layers:
        # Without a layer it wins, with `!important` it loses.
        return unsure if a.layers and b.layers else bool(a.layers) == a.fact.important
    if _LAYER in a.layers:
        return unsure  # two layers without a name, or one: the text does not tell
    return (a.weight, a.order) > (b.weight, b.order)


def _names(member: Member) -> frozenset[str]:
    return frozenset().union(*(c.atoms for c in member), (c.tag for c in member if c.tag))


def _by_name(rules: Sequence[_Rule]) -> dict[str, list[_Rule]]:
    """The rules under the rarest name an element must have to be reached: a rule is looked up, never compared with every
    other. Of the same selector, place and property only the last one counts."""
    last = {(r.reach, r.weight, r.layers, r.conditions, r.fact.important, r.fact.property): r for r in rules}
    count = Counter(name for r in last.values() for name in _names(r.reach))
    out: dict[str, list[_Rule]] = {}
    for r in last.values():
        out.setdefault(min(_names(r.reach), key=lambda name: (count[name], name), default=""), []).append(r)
    return out


def _shown(rule: _Rule, around: Sequence[_Rule]) -> bool:
    """Whether the divider of `rule` is the edge the element shows on every side, as far as the file says."""
    for o in around:
        for (side, aspect), value in o.sides.items():
            if value:
                continue
            if aspect == COLOR:
                if _wins(o, rule, unsure=True):
                    return False
            elif not any(d.sides.get((side, aspect)) and _wins(d, o, unsure=False) for d in around):
                return False
    return True


def divider_borders(facts: Sequence[Fact], is_control: Callable[[Compound], bool],
                    palette: ScopePalette | None = None) -> list[DeclarationFact]:
    """The declarations that draw the edge of a control with the divider color, one per selector, in source order.
    `palette`: the bridged tokens of the App scope."""
    declared = [f for f in facts if isinstance(f, DeclarationFact) and f.kind == DECLARATION and f.context
                and f.property in BORDER_PROPERTIES and not f.context[-1].startswith("@") and not _elsewhere(f)]
    if not any(_is_divider(t, palette) for f in declared for t in f.value_tokens):
        return []
    rules = list(_rules(declared, palette))
    by_name = _by_name(rules)
    reached: dict[tuple[Member, frozenset[str]], list[_Rule]] = {}
    found: dict[str, DeclarationFact] = {}
    for rule in rules:
        subject, selector = rule.member[-1], rule.fact.context[-1]
        if selector in found or subject.pseudo or not (rule.sides and rule.whole and is_control(subject)):
            continue
        key = (rule.member, rule.conditions)
        if key not in reached:
            reached[key] = [o for name in (*_names(rule.member), "") for o in by_name.get(name, ())
                            if o.conditions <= rule.conditions and reaches(o.reach, rule.member)]
        if _shown(rule, reached[key]):
            found[selector] = rule.fact
    return list(found.values())
