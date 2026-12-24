"""What a person should look at in one file: patterns a static Check cannot decide (feedback on alpha.10, points 5, 6, 7,
9, 11). Part of the Envelope `consistencySignals`: never an Issue, a status, a code or a gap.

- `controlNamesToReview`: a button or link holding only components: does one of them render its name (A11Y-005)?
- `hoverOnlyParts`: a part shown only on hover that is no control as far as the file says (A11Y-002).
- `hoverOutsideMedia`: `:hover` styles outside `@media (hover: hover)`: they stick after a tap (A11Y-002).
- `primaryButtonBackgrounds`: a button painted with the inverse background or a text color, not the primary button tokens
  (CMP-003); toggles (`aria-pressed`, `aria-selected`, `aria-current`) are left out.
- `negatedMediaQueries`: a style turned on by `@media not (…)` of a new query: a browser that does not know the query
  never turns it on (RSP-008).
- `handDrawnIcons`: `<svg><path>` written by hand outside the folders of `iconSet.paths` (FND-008).
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

from .a11y_elements import Verdict
from .control_names import control_name
from .facts import DECLARATION, AtRuleFact, ClassTokenFact, DeclarationFact, ElementFact, Fact
from .hover_reveal import HOVER_MEDIA, reveals
from .selector_parts import Compound, members

REVIEW_NOTES = ("controlNamesToReview", "hoverOnlyParts", "hoverOutsideMedia", "primaryButtonBackgrounds",
                "negatedMediaQueries", "handDrawnIcons")
# Lines listed per file and note; `count` has them all. A longer list is not read line by line.
MAX_NOTE_LINES = 20
_NOT = re.compile(r"\bnot\b", re.IGNORECASE)
_NEW_QUERY = re.compile(r"\((?:prefers-|forced-colors|inverted-colors|scripting|update|dynamic-range"
                        r"|video-dynamic-range|overflow-|any-|hover|pointer|display-mode)", re.IGNORECASE)
_NOT_ACTION_COLOR = re.compile(r"var\(\s*--ds-semantic-color-(?:bg-inverse|text-[a-z-]+)", re.IGNORECASE)
_BACKGROUNDS = frozenset({"background", "background-color"})
_TOGGLES = ("[aria-pressed", "[aria-selected", "[aria-current")
_TOGGLE_PROPS = frozenset({"aria-pressed", "aria-selected", "aria-current"})
_BUTTON_NAME = re.compile(r"(?:^|[-_.])(?:btn|button|cta|primary)(?:$|[-_])", re.IGNORECASE)
_BUTTON, _SVG, _PATH = "button", "svg", "path"

Notes = dict[str, tuple[int, ...]]  # note -> its lines in one file


def _negated(prelude: str) -> bool:
    """Whether a query of the list negates a new feature. Each part is searched once from its first `not` (linear)."""
    return any(found is not None and _NEW_QUERY.search(part, found.end()) is not None
               for part in prelude.split(",") for found in (_NOT.search(part),))


def _is_button(c: Compound) -> bool:
    return (c.tag == _BUTTON or any(a.startswith(".") and _BUTTON_NAME.search(a) for a in c.atoms)) and not any(
        a.startswith(_TOGGLES) for a in c.atoms)


def _button_rule(selector: str) -> bool:
    return any(_is_button(m[-1]) for m in members(selector))


def _css(facts: Sequence[Fact], out: dict[str, set[int]]) -> None:
    for f in facts:
        if isinstance(f, AtRuleFact) and f.name == "media" and _negated(f.prelude):
            out["negatedMediaQueries"].add(f.line)
        if not isinstance(f, DeclarationFact) or f.kind != DECLARATION or not f.context:
            continue
        selector = f.context[-1]
        if ":hover" in selector and not any(HOVER_MEDIA.search(c) for c in f.context[:-1]):
            out["hoverOutsideMedia"].add(f.line)
        if f.property in _BACKGROUNDS and _NOT_ACTION_COLOR.search(f.value) and _button_rule(selector):
            out["primaryButtonBackgrounds"].add(f.line)


def _elements(facts: Sequence[Fact], jsx: bool, out: dict[str, set[int]]) -> None:
    elements = {f.element_id: f for f in facts if isinstance(f, ElementFact)}
    for el in elements.values():
        if control_name(el.tag, el.attributes, el.content, jsx) is Verdict.UNKNOWN:
            out["controlNamesToReview"].add(el.line)
        parent = elements.get(el.parent_id) if el.parent_id is not None else None
        if el.tag == _PATH and parent is not None and parent.tag == _SVG:
            out["handDrawnIcons"].add(parent.line)
    for f in facts:
        if isinstance(f, ClassTokenFact) and f.element_id in elements and not f.variants:
            el = elements[f.element_id]
            if el.tag == _BUTTON and not _TOGGLE_PROPS & {n for n, _ in el.attributes} and any(
                    p in _BACKGROUNDS and _NOT_ACTION_COLOR.search(v) for p, v in f.declarations or ()):
                out["primaryButtonBackgrounds"].add(f.line)


def file_notes(facts: Sequence[Fact], jsx: bool) -> Notes:
    """The notes of one file."""
    out: dict[str, set[int]] = {name: set() for name in REVIEW_NOTES}
    _css(facts, out)
    _elements(facts, jsx, out)
    out["hoverOnlyParts"].update(r.fact.line for r in reveals(facts) if not r.action)
    return {name: tuple(sorted(lines)) for name, lines in out.items() if lines}


def _under(rel: str, folders: Iterable[str]) -> bool:
    return any(PurePosixPath(rel).is_relative_to(PurePosixPath(f)) for f in folders)


def aggregate_notes(files: Iterable[tuple[str, Notes]], owner: Mapping[str, str],
                    icon_paths: Sequence[str]) -> dict[str, list[dict[str, Any]]]:
    """Per note, one item per file (`files` in path order): App scope, `count` and the first `MAX_NOTE_LINES` lines."""
    out: dict[str, list[dict[str, Any]]] = {name: [] for name in REVIEW_NOTES}
    for rel, notes in files:
        for name, lines in notes.items():
            if name == "handDrawnIcons" and _under(rel, icon_paths):
                continue
            out[name].append({"appScope": owner.get(rel, "default"), "file": rel, "count": len(lines),
                              "lines": list(lines[:MAX_NOTE_LINES])})
    return out
