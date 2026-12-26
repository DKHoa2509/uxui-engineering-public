"""What a person should look at in one file: patterns a static Check cannot decide (feedback on alpha.10, points 5, 6, 7,
9, 11; feedback on alpha.11, points 40, 46, 47). Part of the Envelope `consistencySignals`: never an Issue, a status, a code or a gap.

- `controlNamesToReview`: a button or link holding only components: does one of them render its name (A11Y-005)? Also an
  empty one that is `hidden` or in a `<template>`: does the script that shows it name it?
- `localLinksToReview`: a relative link of an HTML page to a file the project does not have: does a build make it?
- `hoverOnlyParts`: a part shown only on hover that is no control as far as the file says (A11Y-002).
- `hoverOutsideMedia`: `:hover` styles outside `@media (hover: hover)`: they stick after a tap (A11Y-002).
- `primaryButtonBackgrounds`: a button painted with the inverse background or a text color, not the primary button tokens
  (CMP-003); toggles (`aria-pressed`, `aria-selected`, `aria-current`) are left out.
- `negatedMediaQueries`: a style turned on by `@media not (…)` of a new query: a browser that does not know the query
  never turns it on (RSP-008).
- `handDrawnIcons`: `<svg><path>` written by hand outside the folders of `iconSet.paths` (FND-008).
- `dividerButtonBorders`: a button with the divider color on all four sides (FND-003): under 3:1, but a button known by its
  text needs no edge.
- `dangerTextOffStatus`: text in the danger status color with no danger status background, as far as this file shows
  (FND-002). It is nearly white in the dark theme: `--ds-semantic-color-text-danger` stays red, and a button has
  `--ds-component-button-danger-quiet-fg`.
- `wordBreakOnRoot`: `overflow-wrap: anywhere` or `word-break: break-all` for the whole page (`html`, `body`, `*`): short
  words break in every narrow box (RSP-002).
- `largeControlSizes`: a button or field as high as `control-large`, in an App scope whose every density is `compact`,
  outside a pointer, hover or width query (CMP-007).
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

from .a11y_elements import Verdict
from .checks.contrast_ancestors import element_backgrounds, rule_backgrounds
from .checks.contrast_use import Place, class_places, rule_places
from .control_names import control_name, name_from_data, not_shown
from .divider_borders import divider_borders
from .facts import DECLARATION, AtRuleFact, ClassTokenFact, DeclarationFact, ElementFact, Fact
from .hover_reveal import HOVER_MEDIA, reveals
from .selector_parts import Compound, members
from .use_contrast import ScopePalette

REVIEW_NOTES = ("controlNamesToReview", "hoverOnlyParts", "hoverOutsideMedia", "primaryButtonBackgrounds",
                "negatedMediaQueries", "handDrawnIcons", "dividerButtonBorders", "dangerTextOffStatus",
                "largeControlSizes", "localLinksToReview", "wordBreakOnRoot")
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
_CONTROL_TAGS = frozenset({_BUTTON, "input", "select", "textarea"})
_DANGER_TEXT = frozenset({"--ds-semantic-color-status-danger-fg", "--ds-component-badge-danger-fg"})
_DANGER_BACKGROUND = frozenset({"--ds-semantic-color-status-danger-bg", "--ds-component-badge-danger-bg"})
_HEIGHTS = frozenset({"height", "min-height", "block-size", "min-block-size"})
_LARGE = re.compile(r"\s*var\(\s*--ds-semantic-size-control-large\s*\)\s*")  # the whole value: no `calc()`
_SIZE_QUERY = re.compile(r"@(?:media|container)\b.*(?:pointer|hover|width|inline-size)", re.IGNORECASE | re.DOTALL)
_COMPACT = "compact"
_WORD_BREAKS = frozenset({("overflow-wrap", "anywhere"), ("word-wrap", "anywhere"), ("word-break", "break-all")})
_WORD_BREAK_CLASSES = frozenset({"break-all", "wrap-anywhere", "[overflow-wrap:anywhere]", "[word-break:break-all]"})
_ROOTS = frozenset({"html", "body"})
_WHOLE_PAGE = re.compile(r"(?:^|,)\s*(?:(?:html|:root)\s+)?(?:html|body|:root|\*)\s*(?=,|$)", re.IGNORECASE)

Notes = dict[str, tuple[int, ...]]  # note -> its lines in one file


def _negated(prelude: str) -> bool:
    """Whether a query of the list negates a new feature. Each part is searched once from its first `not` (linear)."""
    return any(found is not None and _NEW_QUERY.search(part, found.end()) is not None
               for part in prelude.split(",") for found in (_NOT.search(part),))


def _names_button(c: Compound) -> bool:
    return c.tag == _BUTTON or any(a.startswith(".") and _BUTTON_NAME.search(a) for a in c.atoms)


def _is_button(c: Compound) -> bool:
    return _names_button(c) and not any(a.startswith(_TOGGLES) for a in c.atoms)


def _button_rule(selector: str) -> bool:
    return any(_is_button(m[-1]) for m in members(selector))


def _large_control(f: DeclarationFact) -> bool:
    return (f.property in _HEIGHTS and _LARGE.fullmatch(f.value) is not None
            and not any(_SIZE_QUERY.match(c) for c in f.context[:-1])
            and any(not m[-1].pseudo and (m[-1].tag in _CONTROL_TAGS or _names_button(m[-1]))
                    for m in members(f.context[-1])))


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
        if (f.property, f.value.strip().lower()) in _WORD_BREAKS and _WHOLE_PAGE.search(selector):
            out["wordBreakOnRoot"].add(f.line)
        if _large_control(f):
            out["largeControlSizes"].add(f.line)


def _danger_text(p: Place) -> bool:
    return p.fg is not None and len(p.fg.paint.tokens) == 1 and p.fg.paint.tokens[0] in _DANGER_TEXT


def _danger_off_status(facts: Sequence[Fact]) -> set[int]:
    rules = [p for p in rule_places(facts) if _danger_text(p)]
    classes = [p for p in class_places(facts) if _danger_text(p)]
    places = [*rule_backgrounds(element_backgrounds(rules, facts, True), facts),
              *element_backgrounds(classes, facts, True)]
    return {p.fg.fact.line for p in places if p.fg is not None and not (p.raw or p.unknown_bg) and not (
        p.bg is not None and _DANGER_BACKGROUND & set(p.bg.paint.tokens))}


def _elements(facts: Sequence[Fact], jsx: bool, out: dict[str, set[int]]) -> None:
    elements = {f.element_id: f for f in facts if isinstance(f, ElementFact)}
    for el in elements.values():
        named = control_name(el.tag, el.attributes, el.content, jsx)
        if named is Verdict.UNKNOWN or (named is Verdict.ISSUE and not_shown(el, elements, jsx)):
            out["controlNamesToReview"].add(el.line)
        parent = elements.get(el.parent_id) if el.parent_id is not None else None
        if el.tag == _PATH and parent is not None and parent.tag == _SVG:
            out["handDrawnIcons"].add(parent.line)
    for f in facts:
        if isinstance(f, ClassTokenFact) and f.element_id in elements and not f.variants:
            el = elements[f.element_id]
            if f.raw in _WORD_BREAK_CLASSES and el.tag in _ROOTS:
                out["wordBreakOnRoot"].add(f.line)
            if el.tag == _BUTTON and not _TOGGLE_PROPS & {n for n, _ in el.attributes} and any(
                    p in _BACKGROUNDS and _NOT_ACTION_COLOR.search(v) for p, v in f.declarations or ()):
                out["primaryButtonBackgrounds"].add(f.line)


def names_from_data(facts: Sequence[Fact], jsx: bool) -> int:
    """Buttons and links named only by a value the page writes (`<button>{label}</button>`)."""
    return sum(name_from_data(f.tag, f.attributes, f.content, jsx) for f in facts if isinstance(f, ElementFact))


def file_notes(facts: Sequence[Fact], jsx: bool, palette: ScopePalette | None = None,
               lost_links: Iterable[int] = ()) -> Notes:
    """The notes of one file; `palette`: the bridged tokens of its App scope; `lost_links`: lines of `localLinksToReview`."""
    out: dict[str, set[int]] = {name: set() for name in REVIEW_NOTES}
    _css(facts, out)
    _elements(facts, jsx, out)
    out["localLinksToReview"].update(lost_links)
    out["hoverOnlyParts"].update(r.fact.line for r in reveals(facts) if not r.action)
    out["dividerButtonBorders"].update(f.line for f in divider_borders(facts, _names_button, palette))
    out["dangerTextOffStatus"].update(_danger_off_status(facts))
    return {name: tuple(sorted(lines)) for name, lines in out.items() if lines}


def _under(rel: str, folders: Iterable[str]) -> bool:
    return any(PurePosixPath(rel).is_relative_to(PurePosixPath(f)) for f in folders)


def aggregate_notes(files: Iterable[tuple[str, Notes]], owner: Mapping[str, str],
                    icon_paths: Sequence[str], scope_densities: Mapping[str, Sequence[str]]
                    ) -> dict[str, list[dict[str, Any]]]:
    """Per note, one item per file (`files` in path order): App scope, `count` and the first `MAX_NOTE_LINES` lines."""
    out: dict[str, list[dict[str, Any]]] = {name: [] for name in REVIEW_NOTES}
    for rel, notes in files:
        for name, lines in notes.items():
            if name == "handDrawnIcons" and _under(rel, icon_paths):
                continue
            scope = owner.get(rel, "default")
            if name == "largeControlSizes" and set(scope_densities.get(scope, ())) != {_COMPACT}:
                continue
            out[name].append({"appScope": scope, "file": rel, "count": len(lines),
                              "lines": list(lines[:MAX_NOTE_LINES])})
    return out
