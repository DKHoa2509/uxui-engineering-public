"""Rules that draw the whole edge of a control with the divider color (FND-003; feedback on alpha.11, point 47). Pure, over
the facts of one file: the Check `field-border` reports fields, the note `dividerButtonBorders` lists buttons.

The divider is decorative: nothing holds it to the 3:1 a control boundary needs (the Framework value is 1.2:1 on a light
surface). Read are `border` and `border-color` with the divider on every side: an underline or a list line
(`border-bottom`) is no edge. The other rules of the file that reach the same element count as in the cascade: a side
without a line and a side whose winning color is another one say nothing. A rule in a media or container query counts only
for a declaration in the same query, a rule under a state (`.field:hover input`) only for one under it (`control_reach`).
When the order of two `@layer`s decides, nothing is said. Not seen: a class that a field or a button has in another file, a
color behind a custom property of the repo, `style` and utility classes.

Known limits: a side that one rule turns off and a third one restores says nothing when the file does not show that the
third one wins; two queries that imply each other but are written differently (`min-width: 50rem`, `min-width: 40rem`)
are two conditions, so a correction in the wider one is not seen; a reset in a layer that a `@layer a, b;` statement puts
lower still counts as winning, so nothing is said.
"""
from __future__ import annotations

import re
from collections import Counter
from collections.abc import Hashable, Iterator, Mapping, Sequence
from dataclasses import dataclass

from .border_sides import BORDER_PROPERTIES, COLOR, Longhand, border_sides, parts
from .control_reach import IsControl, flat, identity, in_use, names, needed, reaches_control, required_names
from .facts import DECLARATION, AtRuleFact, CssValueToken, DeclarationFact, Fact
from .selector_parts import Member, members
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


@dataclass(frozen=True)
class _Rule:
    """One declaration for one selector of its rule: `order` in the file, `layers` and `conditions` around it. `reach`:
    `member` without the elements every page has."""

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


def _condition(text: str) -> str:
    return _PUNCTUATION.sub(r"\1", " ".join(text.split())).lower()


def _layered(facts: Sequence[Fact]) -> Iterator[tuple[DeclarationFact, tuple[str, ...]]]:
    """Each declaration with the layers around it. A layer without a name is named by its block, the last one begun:
    where one such block holds another, that can take one block for two, which says less."""
    block = 0
    for f in facts:
        if isinstance(f, AtRuleFact) and f.name == _LAYER[1:] and not f.prelude.strip():
            block += 1
        elif isinstance(f, DeclarationFact) and f.kind == DECLARATION:
            layers = (" ".join(c.split()) for c in f.context[:-1] if c.lower().startswith(_LAYER))
            yield f, tuple(f"{_LAYER} {{{block}}}" if name.lower() == _LAYER else name for name in layers)


def _rules(declared: Sequence[tuple[DeclarationFact, tuple[str, ...]]], palette: ScopePalette | None) -> Iterator[_Rule]:
    for order, (f, layers) in enumerate(declared):
        conditions = frozenset(_condition(c) for c in f.context[:-1] if not c.lower().startswith((_LAYER, _SUPPORTS)))
        sides = border_sides(f, lambda t: _is_divider(t, palette))
        for m in members(f.context[-1]):
            member = flat(m)
            if in_use(member):
                yield _Rule(f, sides, member, needed(member), sum(c.weight for c in m), order, layers, conditions)


def _wins(a: _Rule, b: _Rule, unsure: bool) -> bool:
    """Whether `a` wins over `b` on an element both reach; `unsure`: the answer when the order of two layers decides."""
    if a.fact.important != b.fact.important:
        return a.fact.important
    if a.layers != b.layers:
        # Without a layer it wins, with `!important` it loses.
        return unsure if a.layers and b.layers else bool(a.layers) == a.fact.important
    return (a.weight, a.order) > (b.weight, b.order)


def _by_name(rules: Sequence[_Rule]) -> dict[str, list[_Rule]]:
    """The rules under the rarest name an element must have to be reached: a rule is looked up, never compared with every
    other. Of the same selector, place and property only the last one counts."""
    last = {(identity(r.reach), r.weight, r.layers, r.conditions, r.fact.important, r.fact.property): r for r in rules}
    count = Counter(name for r in last.values() for name in required_names(r.reach))
    out: dict[str, list[_Rule]] = {}
    for r in last.values():
        out.setdefault(min(required_names(r.reach), key=lambda name: (count[name], name), default=""), []).append(r)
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


def divider_borders(facts: Sequence[Fact], is_control: IsControl, palette: ScopePalette | None = None) -> list[DeclarationFact]:
    """The declarations that draw the edge of a control with the divider color, one per selector, in source order.
    `palette`: the bridged tokens of the App scope."""
    declared = [(f, layers) for f, layers in _layered(facts) if f.context and f.property in BORDER_PROPERTIES
                and not f.context[-1].startswith("@") and not _elsewhere(f)]
    if not any(_is_divider(t, palette) for f, _ in declared for t in f.value_tokens):
        return []
    rules = list(_rules(declared, palette))
    by_name = _by_name(rules)
    reached: dict[tuple[Hashable, frozenset[str]], list[_Rule]] = {}
    found: dict[str, DeclarationFact] = {}
    for rule in rules:
        subject, selector = rule.member[-1], rule.fact.context[-1]
        if selector in found or subject.pseudo or not (rule.sides and rule.whole and is_control(subject)):
            continue
        key = (identity(rule.member), rule.conditions)
        if key not in reached:
            reached[key] = [o for name in (*names(rule.member), "") for o in by_name.get(name, ())
                            if o.conditions <= rule.conditions and reaches_control(o.reach, rule.member, is_control)]
        if _shown(rule, reached[key]):
            found[selector] = rule.fact
    return list(found.values())
