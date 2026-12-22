"""What the per-use contrast Checks share (Story 7.3b; FR-57; AD-10, AD-12, AD-14): the places of one file, the ratio
of each per theme, and their Issue.

A place is one element (`class_token` facts with one `elementId`, no variant: `hover:`/`dark:` colors are another
state) or one CSS rule (`declaration` facts with one `context`, the selector block and its at-rules). A JSX `style`
has no `context`: there each `element` fact starts the next place. Its colors are the last `color` and the
last `background-color` there, one marked `!important` (`!x` / `x!` on a class) before the others, read by
`contrast_value` (a Tailwind theme color is already reduced to `var(--x)`, its opacity modifier is the fact's `alpha`); a place with a raw color is `FND-001`'s and one with
a token the App scope does not know is too. Children never take their parent's background: no background means
`semantic.color.bg.page`. The foreground alpha is composited onto the background, a translucent background onto
`semantic.color.bg.page`. A place whose color cannot be computed (a color class Tailwind could not resolve, an
expression `contrast_value` does not read, a token without a color value in a theme) is recorded with its cause
(`ScopePalette.skip`), never passed; A6-T2: a theme that does evaluate under the threshold is an Issue all the same, and
a place is never both. A place that takes its text color from another element (`inherit`, `currentColor`, `unset`) and
paints no background has no color of its own: it is no pair, so neither an Issue nor recorded (every CSS reset has it).
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from ...tokens import BACKDROP_ROLE, blend, contrast_ratio
from ..adapters import is_important
from ..facts import DECLARATION, ClassTokenFact, DeclarationFact, ElementFact, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..use_contrast import ScopePalette
from ..contrast_value import (INHERITED_COLOR, MAX_COLOR_VALUE_LENGTH, OPAQUE, VALUE_TOO_LONG, ColorRead, Paint,
                              read_color)

CONTRAST_RULE_ID = "A11Y-001"
FOREGROUND, BACKGROUND, BACKGROUND_SHORTHAND = "color", "background-color", "background"
RATIO_DIGITS = 2  # as `token-contrast` (WCAG tools show two)
# Utility prefixes of a text and of a background color class: such a class Tailwind could not resolve is a color the
# Check cannot evaluate (an unresolved background counts only beside a text color: alone it colors no text here).
TEXT_CLASS_PREFIX, BG_CLASS_PREFIX = "text-", "bg-"
VARIANT_SEPARATOR, IMPORTANT = ":", "!"
UNRESOLVED_CLASS = "unresolved-class"
TOKEN_WITHOUT_COLOR = "token-without-color"
MIXED_STYLE_OBJECTS = "mixed-style-objects"


@dataclass(frozen=True)
class Use:
    """One color of a place: its fact, what it paints and how an Issue names it."""

    fact: Fact
    paint: Paint
    label: str


@dataclass(frozen=True)
class _Side:
    """The text or background side of a place: the color used, or why it is not known (`cause`, at `fact`)."""

    use: Use | None = None
    fact: Fact | None = None
    cause: str | None = None
    raw: bool = False

    @property
    def nothing(self) -> bool:
        """Nothing declared, or a background that paints nothing."""
        return self.use is None and self.cause is None and not self.raw


@dataclass(frozen=True)
class Place:
    """One element or rule: foreground and background token colors; `raw`: a color that is no token; `unknown_fg` /
    `unknown_bg`: a text / background color that cannot be computed, `cause` why and `at` where."""

    fg: Use | None
    bg: Use | None
    raw: bool
    unknown_fg: bool = False
    unknown_bg: bool = False
    too_long: bool = False  # a color value over `MAX_COLOR_VALUE_LENGTH`
    cause: str | None = None
    at: Fact | None = None

    @property
    def unknown(self) -> bool:
        return self.unknown_fg or (self.fg is not None and self.unknown_bg) or self.too_long


def _important(fact: Fact) -> bool:
    return fact.important if isinstance(fact, DeclarationFact) else (isinstance(fact, ClassTokenFact)
                                                                     and is_important(fact.raw))


def _side(reads: Sequence[tuple[Fact, ColorRead, str]]) -> _Side:
    """The color one side shows: the last `!important` one, else the last."""
    if not reads:
        return _Side()
    fact, read, label = next((r for r in reversed(reads) if _important(r[0])), reads[-1])
    return _Side(Use(fact, read.paint, label) if read.paint is not None else None, fact, read.cause, read.raw)


def _place(fg: _Side, bg: _Side, long: Fact | None) -> Place:
    if long is not None:
        return Place(fg.use, bg.use, False, too_long=True, cause=VALUE_TOO_LONG, at=long)
    if fg.cause == INHERITED_COLOR and bg.nothing:
        return Place(None, None, False)
    known = fg.cause is None and bg.cause is None
    shown = fg if fg.cause is not None else bg
    return Place(fg.use, bg.use, (fg.raw or bg.raw) and known, fg.cause is not None, bg.cause is not None,
                 cause=shown.cause, at=shown.fact if not known else None)


def _class_reads(group: Sequence[ClassTokenFact], prop: str) -> list[tuple[Fact, ColorRead, str]]:
    out: list[tuple[Fact, ColorRead, str]] = []
    for f in group:
        values = dict(f.declarations or ())
        if prop in values:
            read = read_color(values[prop], background=prop == BACKGROUND)
            if read.paint is not None and f.alpha is not None:  # the class's own opacity modifier
                read = ColorRead(Paint(read.paint.parts, f.alpha * read.paint.alpha))
            out.append((f, read, f.raw))
    return out


def _unresolved(group: Sequence[ClassTokenFact], prefix: str) -> list[ClassTokenFact]:
    return [f for f in group if f.declarations is None
            and f.raw.rsplit(VARIANT_SEPARATOR, 1)[-1].lstrip(IMPORTANT).startswith(prefix)]


def _class_side(group: Sequence[ClassTokenFact], prop: str, prefix: str) -> _Side:
    side, unresolved = _side(_class_reads(group, prop)), _unresolved(group, prefix)
    if side.fact is not None and _important(side.fact):
        unresolved = [f for f in unresolved if _important(f)]  # the others lose to the `!important` color
    return side if not unresolved else _Side(side.use, unresolved[0], UNRESOLVED_CLASS, side.raw)


def class_places(facts: Sequence[Fact]) -> list[Place]:
    """The elements of one file, in source order."""
    elements: dict[int, list[ClassTokenFact]] = {}
    for f in facts:
        if isinstance(f, ClassTokenFact) and not f.variants and f.element_id is not None:
            elements.setdefault(f.element_id, []).append(f)
    return [_place(_class_side(group, FOREGROUND, TEXT_CLASS_PREFIX), _class_side(group, BACKGROUND, BG_CLASS_PREFIX),
                   next((f for f in group for p, v in f.declarations or ()
                         if p in (FOREGROUND, BACKGROUND) and len(v) > MAX_COLOR_VALUE_LENGTH), None))
            for group in elements.values()]


def _style_side(reads: Sequence[tuple[Fact, ColorRead, str]]) -> _Side:
    """`_side` of declarations without a `context`: style objects of several calls (`css({…})`) read as one, so
    «nothing» or an inherited color may be one object's and a color that is there another's."""
    side = _side(reads)
    if (side.nothing or side.cause == INHERITED_COLOR) and any(r[1].paint or r[1].raw for r in reads):
        return _Side(None, side.fact, MIXED_STYLE_OBJECTS)
    return side


def rule_places(facts: Sequence[Fact]) -> list[Place]:
    """The CSS rules of one file with a `color`, `background-color`, or `background` declaration, in source order."""
    rules: dict[tuple[int, tuple[str, ...]], list[DeclarationFact]] = {}
    element = 0  # the element whose `style` a declaration without `context` is in (0: a style object of a call)
    for f in facts:
        if isinstance(f, ElementFact):
            element = f.element_id
        elif (isinstance(f, DeclarationFact) and f.kind == DECLARATION
                and f.property in (FOREGROUND, BACKGROUND, BACKGROUND_SHORTHAND)):
            rules.setdefault((0 if f.context else element, f.context), []).append(f)
    out = []
    for (_, context), decls in rules.items():
        reads = [(f, read_color(f.value, background=f.property != FOREGROUND,
                                shorthand=f.property == BACKGROUND_SHORTHAND), f"{f.property}: {f.value}")
                 for f in decls]
        side = _side if context else _style_side
        out.append(_place(side([r for r in reads if r[0].property == FOREGROUND]),
                          side([r for r in reads if r[0].property != FOREGROUND]),
                          next((f for f in decls if len(f.value) > MAX_COLOR_VALUE_LENGTH), None)))
    return out


def _ratios(p: ScopePalette, fg: Use, bg: Use | None) -> tuple[dict[str, float], list[str]]:
    """Theme -> ratio after compositing, and the themes where a color has no value."""
    out: dict[str, float] = {}
    missing: list[str] = []
    for theme in p.themes:
        page, text = p.page(theme), fg.paint.color(lambda n, t=theme: p.color(n, t))
        under = bg.paint.color(lambda n, t=theme: p.color(n, t)) if bg is not None else page
        if page is None or text is None or under is None:
            missing.append(theme)
            continue
        out[theme] = contrast_ratio(text, blend(under, page) if under.a < OPAQUE else under)
    return out, missing


def _limit(p: ScopePalette, check_id: str, fg: Use, bg: Use | None) -> float:
    """The strictest threshold of every (text token, background token) pair: a mix has no role of its own, so one
    pair's lower minimum never relaxes another's."""
    backs = [p.roles(t) for t in bg.paint.tokens] if bg is not None else [(BACKDROP_ROLE,)]
    return max(p.threshold(check_id, p.roles(t), back) for t in fg.paint.tokens for back in backs)


def _issue(check_id: str, scope: str, fg: Use, bg: Use | None, low: dict[str, float], limit: float
           ) -> dict[str, Any]:
    worst = min(low.values())
    shown = f"{worst:.{RATIO_DIGITS}f}".rstrip("0").rstrip(".")
    under = bg.label if bg is not None else BACKDROP_ROLE
    return {"ruleId": CONTRAST_RULE_ID, CHECK_ID_FIELD: check_id, "file": fg.fact.file, "line": fg.fact.line,
            "column": fg.fact.column, SNIPPET_FIELD: fg.fact.snippet, "appScope": scope, "themes": sorted(low),
            "foreground": fg.label, "background": under, "ratio": round(worst, RATIO_DIGITS), "minimum": limit,
            "message": (f"Contrast {shown}:1 < {limit:g}:1 in App scope {scope}, theme {', '.join(sorted(low))}: "
                        f"{fg.label} on {under}")}


def _known(palette: ScopePalette, use: Use | None) -> bool:
    return use is None or all(palette.is_token(t) for t in use.paint.tokens)


def contrast_issues(check_id: str, places: Sequence[Place], palette: ScopePalette | None) -> list[dict[str, Any]]:
    """One Issue per place under its threshold in at least one theme (every such theme, the lowest ratio)."""
    if palette is None:
        return []
    issues = []
    for place in places:
        fg, bg = place.fg, place.bg
        if place.raw or (fg is None and not place.unknown):
            continue
        if place.unknown or fg is None:
            if place.at is not None and place.cause is not None:
                palette.skip(check_id, place.at, place.cause)
            continue
        if not (_known(palette, fg) and _known(palette, bg)):
            continue  # a token the App scope does not know: `FND-001`
        ratios, missing = _ratios(palette, fg, bg)
        limit = _limit(palette, check_id, fg, bg)
        low = {t: r for t, r in ratios.items() if r < limit}
        if low:
            issues.append(_issue(check_id, palette.app_scope, fg, bg, low, limit))
        elif missing or not ratios:
            palette.skip(check_id, fg.fact, TOKEN_WITHOUT_COLOR, missing)
    return issues
