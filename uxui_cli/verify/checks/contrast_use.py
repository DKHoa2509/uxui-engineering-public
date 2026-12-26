"""What the per-use contrast Checks share (Story 7.3b; FR-57; AD-10, AD-12, AD-14): the places of one file, the ratio
of each per theme, and their Issue.

A place is one element (`class_token` facts with one `elementId`, no variant: `hover:`/`dark:` colors are another
state) or one CSS rule (`declaration` facts with one `context`, the selector block and its at-rules). A JSX `style`
has no `context`: there each `element` fact starts the next place. Its colors are the last `color` and the
last `background-color` there, one marked `!important` (`!x` / `x!` on a class) before the others, read by
`contrast_value` (a Tailwind theme color is already reduced to `var(--x)`, its opacity modifier is the fact's `alpha`); a place with a raw color is `FND-001`'s and one with
a token the App scope does not know is too. A place without a background takes the one the file shows behind it
(`contrast_ancestors`), else `semantic.color.bg.page` is assumed and the Issue says so. The foreground alpha is composited onto the background, a translucent background onto
`semantic.color.bg.page`. A place whose color cannot be computed (a color class Tailwind could not resolve, an
expression `contrast_value` does not read, a token without a color value in a theme) is recorded with its cause
(`ScopePalette.skip`), never passed; A6-T2: a theme that does evaluate under the threshold is an Issue all the same, and
a place is never both. A place that takes its text color from another element (`inherit`, `currentColor`, `unset`) and
paints no background has no color of its own: it is no pair, so neither an Issue nor recorded (every CSS reset has it).
Audit 2026-12-22: text on a `background-image` that is not `none` is not evaluated, whatever the background color under it
(item 23; an image without a text color is decoration, no pair); a CSS rule is checked in the themes its selector
applies in, and not at all when it styles a disabled component (item 24, `rule_selector.py`).
"""
from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from typing import Any

from ...tokens import BACKDROP_ROLE, blend, contrast_ratio
from ..adapters import is_important
from ..facts import DECLARATION, ClassTokenFact, DeclarationFact, ElementFact, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..use_contrast import ScopePalette
from ..contrast_value import (INHERITED_COLOR, MAX_COLOR_VALUE_LENGTH, OPAQUE, VALUE_TOO_LONG, ColorRead, Paint,
                              read_color, read_image)
from ..rule_selector import RuleThemes
from .class_worlds import together, worlds

CONTRAST_RULE_ID = "A11Y-001"
FOREGROUND, BACKGROUND, BACKGROUND_SHORTHAND = "color", "background-color", "background"
BACKGROUND_IMAGE = "background-image"
RATIO_DIGITS = 2  # as `token-contrast` (WCAG tools show two)
# Utility prefixes of a text and of a background color class: such a class Tailwind could not resolve is a color the
# Check cannot evaluate (an unresolved background counts only beside a text color: alone it colors no text here).
TEXT_CLASS_PREFIX, BG_CLASS_PREFIX = "text-", "bg-"
VARIANT_SEPARATOR, IMPORTANT = ":", "!"
UNRESOLVED_CLASS = "unresolved-class"
TOKEN_WITHOUT_COLOR = "token-without-color"
MIXED_STYLE_OBJECTS = "mixed-style-objects"
# Alpha.13 (`class_worlds.py`): the text and the background depend on two choices, or on more than are looked at.
MIXED_CHOICES = "mixed-choices"
ASSUMED_BACKGROUND = " (assumed: this file shows no background behind the text)"


@dataclass(frozen=True)
class Use:
    """One color of a place: its fact, what it paints and how an Issue names it."""

    fact: Fact
    paint: Paint
    label: str


@dataclass(frozen=True)
class Side:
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
    `unknown_bg`: a text / background color that cannot be computed, `cause` why and `at` where; `selector`: of a CSS rule
    (None: every theme)."""

    fg: Use | None
    bg: Use | None
    raw: bool
    unknown_fg: bool = False
    unknown_bg: bool = False
    too_long: bool = False  # a color value over `MAX_COLOR_VALUE_LENGTH`
    cause: str | None = None
    at: Fact | None = None
    selector: str | None = None
    element: int | None = None  # whose classes or `style` it is; None: a CSS rule
    context: tuple[str, ...] = ()  # of a CSS rule
    maybe: bool = False  # the two colors may never be there together: under the threshold it is not decided

    @property
    def unknown(self) -> bool:
        return self.unknown_fg or (self.fg is not None and self.unknown_bg) or self.too_long


def _important(fact: Fact) -> bool:
    return fact.important if isinstance(fact, DeclarationFact) else (isinstance(fact, ClassTokenFact)
                                                                     and is_important(fact.raw))


def _side(reads: Sequence[tuple[Fact, ColorRead, str]]) -> Side:
    """The color one side shows: the last `!important` one, else the last."""
    if not reads:
        return Side()
    fact, read, label = next((r for r in reversed(reads) if _important(r[0])), reads[-1])
    return Side(Use(fact, read.paint, label) if read.paint is not None else None, fact, read.cause, read.raw)


def _place(fg: Side, bg: Side, long: Fact | None) -> Place:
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


def _class_side(group: Sequence[ClassTokenFact], prop: str, prefix: str) -> Side:
    side, unresolved = _side(_class_reads(group, prop)), _unresolved(group, prefix)
    if side.fact is not None and _important(side.fact):
        unresolved = [f for f in unresolved if _important(f)]  # the others lose to the `!important` color
    return side if not unresolved else Side(side.use, unresolved[0], UNRESOLVED_CLASS, side.raw)


def class_places(facts: Sequence[Fact]) -> list[Place]:
    """The elements of one file, in source order."""
    elements: dict[int, list[ClassTokenFact]] = {}
    for f in facts:
        if isinstance(f, ClassTokenFact) and not f.variants and f.element_id is not None:
            elements.setdefault(f.element_id, []).append(f)
    return [replace(place, element=element) for element, group in elements.items() for place in _element_places(group)]


def _colored(f: ClassTokenFact) -> bool:
    return (any(p in (FOREGROUND, BACKGROUND) for p, _ in f.declarations or ())
            or bool(_unresolved([f], TEXT_CLASS_PREFIX) or _unresolved([f], BG_CLASS_PREFIX)))


def _element_places(group: Sequence[ClassTokenFact]) -> list[Place]:
    """One place per world of the element (`class_worlds.py`), each pair of colors once."""
    known = worlds(group, _colored)
    if known is None:
        return [Place(None, None, False, True, cause=MIXED_CHOICES, at=next(f for f in group if f.choice))]
    found: dict[tuple[int, int, int], Place] = {}
    for world in known:
        place = _place(_class_side(world, FOREGROUND, TEXT_CLASS_PREFIX), class_background(world),
                       next((f for f in world for p, v in f.declarations or ()
                             if p in (FOREGROUND, BACKGROUND) and len(v) > MAX_COLOR_VALUE_LENGTH), None))
        fg, bg = (use.fact if use is not None else None for use in (place.fg, place.bg))
        found.setdefault((id(fg), id(bg), id(place.at)), replace(place, maybe=not together(fg, bg)))
    return list(found.values())


def class_background(group: Sequence[ClassTokenFact]) -> Side:
    """The background the classes of one element give it."""
    return _class_side(group, BACKGROUND, BG_CLASS_PREFIX)


def rule_background(decls: Sequence[DeclarationFact]) -> Side:
    """The background the declarations of one CSS rule or `style` give."""
    return _image(decls, True) or _side([(f, read_color(f.value, background=True, shorthand=f.property == BACKGROUND_SHORTHAND),
                                          f"{f.property}: {f.value}") for f in decls
                                         if f.property in (BACKGROUND, BACKGROUND_SHORTHAND)])


def _style_side(reads: Sequence[tuple[Fact, ColorRead, str]]) -> Side:
    """`_side` of declarations without a `context`: style objects of several calls (`css({…})`) read as one, so
    «nothing» or an inherited color may be one object's and a color that is there another's."""
    side = _side(reads)
    if (side.nothing or side.cause == INHERITED_COLOR) and any(r[1].paint or r[1].raw for r in reads):
        return Side(None, side.fact, MIXED_STYLE_OBJECTS)
    return side


def _image(decls: Sequence[DeclarationFact], together: bool) -> Side | None:
    """The background when an image covers it: of the `background-image` or `background` that wins; of any of them when
    the declarations are of several style objects (not `together`: which one is shown is not known)."""
    found = [(f, read_image(f.value, shorthand=f.property == BACKGROUND_SHORTHAND)) for f in decls
             if f.property in (BACKGROUND_IMAGE, BACKGROUND_SHORTHAND)]
    if together and found:
        found = [next((r for r in reversed(found) if r[0].important), found[-1])]
    return next((Side(None, f, cause) for f, cause in found if cause is not None), None)


def rule_places(facts: Sequence[Fact]) -> list[Place]:
    """The CSS rules of one file with a `color` or background declaration, in source order."""
    rules: dict[tuple[int, tuple[str, ...]], list[DeclarationFact]] = {}
    element = 0  # the element whose `style` a declaration without `context` is in (0: a style object of a call)
    for f in facts:
        if isinstance(f, ElementFact):
            element = f.element_id
        elif (isinstance(f, DeclarationFact) and f.kind == DECLARATION
                and f.property in (FOREGROUND, BACKGROUND, BACKGROUND_SHORTHAND, BACKGROUND_IMAGE)):
            rules.setdefault((0 if f.context else element, f.context), []).append(f)
    out = []
    for (owner, context), decls in rules.items():
        reads = [(f, read_color(f.value, background=f.property != FOREGROUND,
                                shorthand=f.property == BACKGROUND_SHORTHAND), f"{f.property}: {f.value}")
                 for f in decls if f.property != BACKGROUND_IMAGE]
        side = _side if context else _style_side
        place = _place(side([r for r in reads if r[0].property == FOREGROUND]),
                       _image(decls, bool(context)) or side([r for r in reads if r[0].property != FOREGROUND]),
                       next((f for f, _, _ in reads if len(f.value) > MAX_COLOR_VALUE_LENGTH), None))
        named = context and not context[-1].startswith("@")
        out.append(replace(place, selector=context[-1] if named else None, element=owner or None, context=context))
    return out


def _ratios(p: ScopePalette, fg: Use, bg: Use | None, themes: Collection[str]) -> tuple[dict[str, float], list[str]]:
    """Theme -> ratio after compositing, and the themes where a color has no value."""
    out: dict[str, float] = {}
    missing: list[str] = []
    for theme in (t for t in p.themes if t in themes):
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
                        f"{fg.label} on {under}" + ("" if bg is not None else ASSUMED_BACKGROUND))}


def _known(palette: ScopePalette, use: Use | None) -> bool:
    return use is None or all(palette.is_token(t) for t in use.paint.tokens)


def contrast_issues(check_id: str, places: Sequence[Place], palette: ScopePalette | None) -> list[dict[str, Any]]:
    """One Issue per place under its threshold in at least one theme (every such theme, the lowest ratio)."""
    if palette is None:
        return []
    issues = []
    rules = RuleThemes(palette.theme_selectors)
    for place in places:
        fg, bg = place.fg, place.bg
        if place.raw or (fg is None and not place.unknown):
            continue
        themes = rules.of(place.selector)
        if not themes and place.selector is not None:
            continue  # a disabled component: WCAG 1.4.3 asks no contrast of it
        if place.unknown or fg is None:
            if place.at is not None and place.cause is not None:
                palette.skip(check_id, place.at, place.cause)
            continue
        if not (_known(palette, fg) and _known(palette, bg)):
            continue  # a token the App scope does not know: `FND-001`
        ratios, missing = _ratios(palette, fg, bg, themes)
        limit = _limit(palette, check_id, fg, bg)
        low = {t: r for t, r in ratios.items() if r < limit}
        if low and place.maybe:
            palette.skip(check_id, fg.fact, MIXED_CHOICES, low)
        elif low:
            issues.append(_issue(check_id, palette.app_scope, fg, bg, low, limit))
        elif missing or not ratios:
            palette.skip(check_id, fg.fact, TOKEN_WITHOUT_COLOR, missing)
    return issues
