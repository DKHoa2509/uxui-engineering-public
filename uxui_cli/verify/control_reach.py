"""Whether a rule of a file reaches every control in use that another rule names (`divider_borders`). Pure.

Unlike `selector_parts.reaches`, a rule under a state (`.field:hover input`, `input:focus`) reaches only a selector that
names the state too, also on an element around the control. A `:not()` is met when the other selector has it, or when no
control in use matches what it leaves out: a disabled one, another tag, a type the caller does not take for its control.
"""
from __future__ import annotations

import functools
import re
from collections.abc import Callable, Hashable
from dataclasses import replace

from .selector_parts import SIBLINGS, Compound, Member, members

IsControl = Callable[[Compound], bool]
_OFF_STATES = frozenset({"disabled", "read-only"})
_IN_USE_STATES = frozenset({"enabled", "read-write"})
_NOT_IN_USE = frozenset(f":not(:{state})" for state in _IN_USE_STATES)
_OFF_ATTRIBUTE = re.compile(r"""\[\s*(?:disabled|readonly|aria-(?:disabled|readonly)(?!\s*=\s*["']?false\b))(?![\w-])""",
                            re.IGNORECASE)
_EXACT = re.compile(r"""\[\s*([\w-]+)\s*=\s*["']?([^"'\]]*?)["']?\s*\]""")
_NOT, _NOT_TEXT = "not", ":not("
# Every control in use meets these; what a `:not()` leaves out is read from `Compound.functions`.
_MET = _IN_USE_STATES | {_NOT}
_PAGE_TAGS, _ROOT = frozenset({"html", "body"}), frozenset({"root"})
_MEMO = 4096


def flat(member: Member) -> Member:
    """The member with the compounds an `:is()` holds in front of its last one among the others."""
    around = (*member[:-1], *(o for c in member for o in c.outside))
    return tuple(replace(c, outside=()) for c in (*around, member[-1]))


def identity(member: Member) -> Hashable:
    """What tells two flat members apart, the arguments of their pseudo-classes included."""
    return tuple((c, c.functions) for c in member)


def _is_off(c: Compound) -> bool:
    return bool(c.states & _OFF_STATES or c.functions & _NOT_IN_USE or any(_OFF_ATTRIBUTE.match(a) for a in c.atoms))


def in_use(member: Member) -> bool:
    """Whether the element can be used: neither it nor an element around it (`fieldset:disabled`) is turned off."""
    return not (_is_off(member[-1]) or any(_is_off(c) for c in member[:-1] if c.after not in SIBLINGS))


def _on_every_page(c: Compound) -> bool:
    return not c.atoms and c.states <= _ROOT and (c.tag is None or c.tag in _PAGE_TAGS)


def needed(member: Member) -> Member:
    """A flat member without the elements around it that every page has."""
    return (*(c for c in member[:-1] if not _on_every_page(c)), member[-1])


def _left_out(text: str) -> tuple[Member, ...]:
    return tuple(flat(m) for m in members(text[len(_NOT_TEXT):-1]))


@functools.lru_cache(maxsize=_MEMO)
def _always_required(text: str) -> bool:
    """Whether only a selector with the same `:not()` can meet it: it leaves out a class or a state of controls in use."""
    return not text.startswith(_NOT_TEXT) or any(
        in_use(m) and m[-1].tag is None and not any(a.startswith("[") for a in m[-1].atoms) for m in _left_out(text))


def _values(c: Compound) -> dict[str, str]:
    return {m[1].lower(): m[2].lower() for a in c.atoms if (m := _EXACT.fullmatch(a))}


@functools.lru_cache(maxsize=_MEMO)
def _met(text: str, c: Compound, is_control: IsControl | None) -> bool:
    """Whether every element in use that `c` names meets the `:not()` `text`. `is_control`: None for an element around."""
    def missed(m: Member) -> bool:
        out, values = m[-1], _values(c)
        if not in_use(m) or (out.tag and c.tag and out.tag != c.tag):
            return True
        if any(values.get(name, value) != value for name, value in _values(out).items()):
            return True
        both = Compound(c.tag or out.tag, c.atoms | out.atoms)
        return is_control is not None and is_control(c) and not is_control(both)

    found = _left_out(text)
    return bool(found) and all(missed(m) for m in found)


def _covers(rule: Compound, c: Compound, is_control: IsControl | None) -> bool:
    return (rule.covers(c) and rule.states - _MET <= c.states
            and all(t.startswith(_NOT_TEXT) and _met(t, c, is_control) for t in rule.functions - c.functions))


def reaches_control(rule: Member, member: Member, is_control: IsControl) -> bool:
    """Whether the `needed` member `rule` applies to every control in use that the flat `member` names."""
    return (_covers(rule[-1], member[-1], is_control)
            and all(any(_covers(r, c, None) for c in member[:-1]) for r in rule[:-1]))


def names(member: Member) -> frozenset[str]:
    """What a member names: classes, ids, attributes, tags and pseudo-classes with an argument."""
    return frozenset().union(*(c.atoms | c.functions for c in member), (c.tag for c in member if c.tag))


def required_names(rule: Member) -> frozenset[str]:
    """The names a member must have for the rule to reach it."""
    return frozenset(name for name in names(rule) if _always_required(name))
