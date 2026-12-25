"""Rules that draw the whole edge of a control with the divider color (FND-003; feedback on alpha.11, point 47). Pure, over
the facts of one file: the Check `field-border` reports fields, the note `dividerButtonBorders` lists buttons.

The divider is decorative: 1.2:1 on a light surface, under the 3:1 a control boundary needs. Read are `border` and
`border-color` with the divider on every side: an underline or a list line (`border-bottom`) is no edge. The other rules of
the file that reach the same element count as in the cascade: a border turned off (`border: 0`, the wrapper draws the
edge) and a border color that wins over the divider say nothing. A rule in a media or container query counts only for a
declaration in the same query. When the order of two `@layer`s decides, nothing is said. Not seen: a class that a field or a
button has in another file, a color behind a custom property of the repo, `style` and utility classes.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace

from .facts import DECLARATION, CssValueToken, DeclarationFact, Fact
from .selector_parts import Compound, Member, members, reaches
from .use_contrast import ScopePalette

BORDER, BORDER_COLOR = "border", "border-color"
_COLORS = frozenset({BORDER, BORDER_COLOR})
_EDGES = frozenset({BORDER, "border-width", "border-style"})
DIVIDER_TOKENS = frozenset({"--ds-semantic-color-border-divider", "--ds-component-card-border",
                            "--ds-component-table-divider"})
_DIVIDER_ROLES = frozenset({"semantic.color.border.divider", "component.card.border", "component.table.divider"})
# A repo token bridged to a control border too is one: `token-contrast` checks its 3:1.
_CONTROL_ROLES = frozenset({"semantic.color.border.control", "component.input.border"})
_OTHER_OUTPUT = ("print", "forced-colors")
_LAYER, _SUPPORTS = "@layer", "@supports"
_NOT = "not"
_OFF_STATES = frozenset({"disabled", "read-only"})
_OFF_ATTRIBUTES = ("[disabled", "[readonly", "[aria-disabled", "[aria-readonly")
_NO_LINE = frozenset({"none", "hidden"})
_SPACE = frozenset({"whitespace", "comment"})


@dataclass(frozen=True)
class _Rule:
    """One declaration for one selector of its rule: `order` in the file, `layers` and `conditions` around it."""

    fact: DeclarationFact
    member: Member
    order: int
    layers: tuple[str, ...]
    conditions: frozenset[str]

    @property
    def weight(self) -> int:
        return sum(c.weight for c in self.member)


def _parts(f: DeclarationFact) -> list[CssValueToken]:
    return [t for t in f.value_tokens if t.type not in _SPACE]


def _is_divider(token: CssValueToken, palette: ScopePalette | None) -> bool:
    if token.type != "function" or (token.name or "").lower() != "var":
        return False
    name = next((str(t.value) for t in token.children if t.type not in _SPACE), "")
    roles = frozenset(palette.roles(name)) if palette is not None else frozenset()
    return name in DIVIDER_TOKENS or (bool(roles & _DIVIDER_ROLES) and not roles & _CONTROL_ROLES)


def _divider_edge(f: DeclarationFact, palette: ScopePalette | None) -> bool:
    """Whether the declaration gives all four sides the divider color."""
    found = [_is_divider(t, palette) for t in _parts(f)]
    return any(found) if f.property == BORDER else f.property == BORDER_COLOR and bool(found) and all(found)


def _no_edge(f: DeclarationFact) -> bool:
    """Whether the declaration leaves a side without a line."""
    return any((t.type in ("number", "dimension") and t.value == 0)
               or (t.type == "ident" and str(t.value).lower() in _NO_LINE) for t in _parts(f))


def _other_output(f: DeclarationFact) -> bool:
    return any(word in c.lower() for c in f.context[:-1] for word in _OTHER_OUTPUT)


def _in_use(c: Compound) -> bool:
    return not (c.pseudo or c.states & _OFF_STATES or any(a.startswith(_OFF_ATTRIBUTES) for a in c.atoms))


def _rules(declared: Sequence[DeclarationFact]) -> Iterator[_Rule]:
    for order, f in enumerate(declared):
        around = f.context[:-1]
        layers = tuple(c for c in around if c.lower().startswith(_LAYER))
        conditions = frozenset(c for c in around if not c.lower().startswith((_LAYER, _SUPPORTS)))
        for m in members(f.context[-1]):
            yield _Rule(f, m, order, layers, conditions)


def _wins(a: _Rule, b: _Rule) -> bool:
    """Whether `a` wins over `b` on an element both reach (module text: two layers count as won)."""
    if a.fact.important != b.fact.important:
        return a.fact.important
    if a.layers != b.layers:
        return not a.layers or bool(b.layers)
    return (a.weight, a.order) > (b.weight, b.order)


def _names(member: Member) -> frozenset[str]:
    return frozenset().union(*(c.atoms for c in member))


def _key(member: Member) -> str:
    """What a member must name to be reached by this rule: a rule is looked up, never compared with every other."""
    names = _names(member)
    return min(names) if names else member[-1].tag or ""


def _applies(rule: _Rule, to: _Rule) -> bool:
    """Whether `rule` reaches the element of `to`. `:not(…)` is taken to match: what it leaves out is not read."""
    subject = rule.member[-1]
    member = (*rule.member[:-1], replace(subject, states=subject.states - {_NOT}))
    return rule.conditions <= to.conditions and reaches(member, to.member)


def _shown(rule: _Rule, around: Sequence[_Rule], palette: ScopePalette | None) -> bool:
    """Whether the divider of `rule` is the edge the element shows, as far as the file says."""
    if any(o.fact.property in _COLORS and not _divider_edge(o.fact, palette) and _wins(o, rule) for o in around):
        return False
    edges = [o for o in around if o.fact.property in _EDGES]
    drawn = [o for o in edges if not _no_edge(o.fact)]
    return not any(_no_edge(z.fact) and not any(
        _wins(o, z) and (o.fact.property == BORDER or z.fact.property in (BORDER, o.fact.property)) for o in drawn)
        for z in edges)


def divider_borders(facts: Sequence[Fact], is_control: Callable[[Compound], bool],
                    palette: ScopePalette | None = None) -> list[DeclarationFact]:
    """The declarations that draw the edge of a control with the divider color, one per selector, in source order.
    `palette`: the bridged tokens of the App scope."""
    declared = [f for f in facts if isinstance(f, DeclarationFact) and f.kind == DECLARATION and f.context
                and f.property in _COLORS | _EDGES and not f.context[-1].startswith("@") and not _other_output(f)]
    if not any(_divider_edge(f, palette) for f in declared):
        return []
    rules = list(_rules(declared))
    by_name: dict[str, list[_Rule]] = {}
    for rule in rules:
        by_name.setdefault(_key(rule.member), []).append(rule)
    found: dict[str, DeclarationFact] = {}
    for rule in rules:
        subject, selector = rule.member[-1], rule.fact.context[-1]
        if selector in found or not (_divider_edge(rule.fact, palette) and _in_use(subject) and is_control(subject)):
            continue
        around = [o for name in (*_names(rule.member), subject.tag or "", "") for o in by_name.get(name, ())
                  if _applies(o, rule)]
        if _shown(rule, around, palette):
            found[selector] = rule.fact
    return list(found.values())
