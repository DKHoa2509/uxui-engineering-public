"""Bars that stay at the top or the bottom of the screen, and the `scroll-padding` that keeps the focus out from under them
(feedback on alpha.12, point 74; A11Y-002). `consistencySignals` note `stickyWithoutScrollPadding`: never an Issue, a status
or a gap. A browser scrolls an element that takes the focus to the edge of its scroll box, under the bar.

At most once per App scope, and only for a run over the whole project: the padding may stand in a file a narrow run did
not read. A bar is `position: sticky` with a `top` or a `bottom`, or `position: fixed` with one of the two and both sides
(a layer over the whole window has `top` and `bottom`, a floating button one side).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .facts import DECLARATION, ClassTokenFact, DeclarationFact, Fact

STICKY_WITHOUT_SCROLL_PADDING = "stickyWithoutScrollPadding"
_STICKY, _FIXED = "sticky", "fixed"
_EDGES = {"top": frozenset({"top"}), "inset-block-start": frozenset({"top"}), "bottom": frozenset({"bottom"}),
          "inset-block-end": frozenset({"bottom"}), "inset-block": frozenset({"top", "bottom"}),
          "left": frozenset({"left"}), "inset-inline-start": frozenset({"left"}), "right": frozenset({"right"}),
          "inset-inline-end": frozenset({"right"}), "inset-inline": frozenset({"left", "right"})}
_INSET_ORDER = ("top", "right", "bottom", "left")
# Tailwind utilities: `top-0`, `inset-x-0`, `start-0`.
_CLASS_EDGES = {"inset-x-": frozenset({"left", "right"}), "inset-y-": frozenset({"top", "bottom"}),
                "top-": frozenset({"top"}), "bottom-": frozenset({"bottom"}), "left-": frozenset({"left"}),
                "right-": frozenset({"right"}), "start-": frozenset({"left"}), "end-": frozenset({"right"}),
                "inset-": frozenset(_INSET_ORDER)}
_WIDE = {"width": frozenset({"100%", "100vw", "100dvw", "stretch"}), "inline-size": frozenset({"100%", "100vw", "stretch"})}
_WIDE_CLASSES = frozenset({"w-full", "w-screen", "w-dvw"})
_AUTO = "auto"
_SIDES = frozenset({"left", "right"})
_ENDS = frozenset({"top", "bottom"})
# The padding that moves the edge up or down; one of the inline axis alone does not.
_PADDING = frozenset({"scroll-padding", "scroll-padding-top", "scroll-padding-bottom", "scroll-padding-block",
                      "scroll-padding-block-start", "scroll-padding-block-end"})
_PADDING_CLASSES = ("scroll-p-", "scroll-py-", "scroll-pt-", "scroll-pb-", "scroll-pbs-", "scroll-pbe-", "[scroll-padding")

Bars = tuple[tuple[int, ...], bool]  # lines of the bars of one file, and whether the file sets a `scroll-padding`


def _is_bar(position: set[str], edges: set[str]) -> bool:
    if _STICKY in position and edges & _ENDS:
        return True
    return _FIXED in position and len(edges & _ENDS) == 1 and _SIDES <= edges


def _inset(value: str) -> set[str]:
    parts = value.split()
    if not parts or len(parts) > len(_INSET_ORDER) or "(" in value:
        return set(_INSET_ORDER)
    top = parts[0]
    right = parts[1] if len(parts) > 1 else top
    bottom = parts[2] if len(parts) > 2 else top
    left = parts[3] if len(parts) > 3 else right
    return {name for name, v in zip(_INSET_ORDER, (top, right, bottom, left)) if v != _AUTO}


def _add(prop: str, value: str, position: set[str], edges: set[str]) -> None:
    if prop == "position":
        position.add(value)
    elif prop == "inset":
        edges |= _inset(value)
    elif prop in _EDGES and value != _AUTO:
        edges |= _EDGES[prop]
    elif value in _WIDE.get(prop, ()):
        edges |= _SIDES


def file_bars(facts: Sequence[Fact]) -> Bars:
    """The bars of one file, by rule, `style` object or element, and whether it sets a padding for them."""
    found: dict[Any, tuple[set[str], set[str], list[int]]] = {}
    padded = False
    for f in facts:
        if isinstance(f, DeclarationFact) and f.kind == DECLARATION:
            prop, value = f.property.lower(), f.value.strip().lower()
            padded = padded or prop in _PADDING
            position, edges, lines = found.setdefault(f.context if f.context else (f.file, f.line), (set(), set(), []))
            _add(prop, value, position, edges)
            if prop == "position" and value in (_STICKY, _FIXED):
                lines.append(f.line)
        elif isinstance(f, ClassTokenFact) and f.element_id is not None:
            name = f.raw.rsplit(":", 1)[-1].lstrip("!-") if not f.raw.startswith("[") else f.raw
            padded = padded or name.startswith(_PADDING_CLASSES)
            position, edges, lines = found.setdefault(f.element_id, (set(), set(), []))
            if name in (_STICKY, _FIXED):
                position.add(name)
                lines.append(f.line)
            elif name in _WIDE_CLASSES:
                edges |= _SIDES
            elif not name.endswith("-auto"):
                edges |= next((e for start, e in _CLASS_EDGES.items() if name.startswith(start)), frozenset())
    bars = {line for position, edges, lines in found.values() if _is_bar(position, edges) for line in lines}
    return tuple(sorted(bars)), padded


def aggregate_bars(files: Iterable[tuple[str, Bars]], owner: Mapping[str, str], max_lines: int) -> list[dict[str, Any]]:
    """One item per App scope with a bar and no `scroll-padding`: the first file with one, and how many there are."""
    bars: dict[str, list[tuple[str, tuple[int, ...]]]] = {}
    padded: set[str] = set()
    for rel, (lines, padding) in files:
        scope = owner.get(rel, "default")
        if padding:
            padded.add(scope)
        if lines:
            bars.setdefault(scope, []).append((rel, lines))
    return [{"appScope": scope, "file": found[0][0], "count": sum(len(lines) for _, lines in found),
             "lines": list(found[0][1][:max_lines])} for scope, found in sorted(bars.items()) if scope not in padded]
