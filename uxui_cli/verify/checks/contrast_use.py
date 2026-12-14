"""What the per-use contrast Checks share (Story 7.3b; FR-57; AD-10, AD-12, AD-14): the places of one file, the ratio
of each per theme, and their Issue.

A place is one element (`class_token` facts with one `elementId`, no variant: `hover:`/`dark:` colors are another
state) or one CSS rule (`declaration` facts with one `context`, the selector block and its at-rules). Its colors are
the last `color` and the last `background-color` there. A color counts only as a token: `var(--x)` or
`fn(var(--x) / a)` (a Tailwind theme color is already reduced to `var(--x)`, its opacity modifier is the fact's
`alpha`); a place with a raw color is `FND-001`'s and one with a token the App scope does not know is too. Children
never take their parent's background: no background means `semantic.color.bg.page`. The foreground alpha is composited
onto the background, a translucent background onto `semantic.color.bg.page`. A place with a color class Tailwind could
not resolve, or a token without a color value in a theme, is skipped and recorded (`ScopePalette.skip`), never passed.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from ...tokens import BACKDROP_ROLE, Rgba, blend, contrast_ratio
from ..facts import DECLARATION, ClassTokenFact, DeclarationFact, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..use_contrast import ScopePalette

CONTRAST_RULE_ID = "A11Y-001"
FOREGROUND, BACKGROUND = "color", "background-color"
OPAQUE = 1.0
PERCENT = 100.0
RATIO_DIGITS = 2  # as `token-contrast` (WCAG tools show two)
# `var(--x)` alone or as the only channel argument of a color function, with an optional alpha (`/ 0.5`, `/ 50%`).
_TOKEN_COLOR = re.compile(r"^\s*(?:[a-z-]+\(\s*)?var\(\s*(--[A-Za-z0-9_-]+)\s*\)\s*"
                          r"(?:/\s*(\d+(?:\.\d+)?|\.\d+)(%?)\s*)?\)?\s*$", re.IGNORECASE)
# Longest color value matched (`hsl(var(--a-long-token-name) / 0.5)` is ~40 characters): a longer one is not matched
# (the pattern's whitespace runs make a long value slow) and its place is not evaluated, so never passed.
MAX_COLOR_VALUE_LENGTH = 256
# Utility prefixes of a text and of a background color class: such a class Tailwind could not resolve is a color the
# Check cannot evaluate (an unresolved background counts only beside a text color: alone it colors no text here).
TEXT_CLASS_PREFIX, BG_CLASS_PREFIX = "text-", "bg-"
VARIANT_SEPARATOR, IMPORTANT = ":", "!"


@dataclass(frozen=True)
class Use:
    """One color of a place: its fact, the token and its alpha."""

    fact: Fact
    token: str
    alpha: float
    label: str


@dataclass(frozen=True)
class Place:
    """One element or rule: foreground and background token colors; `raw`: a color that is no token; `unknown_fg` /
    `unknown_bg`: a text / background color class Tailwind did not resolve."""

    fg: Use | None
    bg: Use | None
    raw: bool
    unknown_fg: bool = False
    unknown_bg: bool = False
    too_long: bool = False  # a color value over `MAX_COLOR_VALUE_LENGTH`

    @property
    def unknown(self) -> bool:
        return self.unknown_fg or (self.fg is not None and self.unknown_bg) or self.too_long


def _long(values: Sequence[str]) -> bool:
    return any(len(v) > MAX_COLOR_VALUE_LENGTH for v in values)


def _match(value: str) -> re.Match[str] | None:
    return _TOKEN_COLOR.match(value) if len(value) <= MAX_COLOR_VALUE_LENGTH else None


def _class_use(fact: ClassTokenFact, prop: str) -> Use | None:
    value = dict(fact.declarations or ()).get(prop, "")
    m = _match(value)
    return Use(fact, m.group(1), fact.alpha if fact.alpha is not None else OPAQUE, fact.raw) if m else None


def _declaration_use(fact: DeclarationFact) -> Use | None:
    m = _match(fact.value)
    if not m:
        return None
    alpha = float(m.group(2)) / (PERCENT if m.group(3) else OPAQUE) if m.group(2) else OPAQUE
    return Use(fact, m.group(1), min(alpha, OPAQUE), f"{fact.property}: {fact.value}")


def _last(uses: list[Use | None]) -> tuple[Use | None, bool]:
    """The last color of a place and whether it is raw (declared, but no token)."""
    return (uses[-1], uses[-1] is None) if uses else (None, False)


def _unknown(f: ClassTokenFact, prefix: str) -> bool:
    return f.declarations is None and f.raw.rsplit(VARIANT_SEPARATOR, 1)[-1].lstrip(IMPORTANT).startswith(prefix)


def class_places(facts: Sequence[Fact]) -> list[Place]:
    """The elements of one file, in source order."""
    elements: dict[int, list[ClassTokenFact]] = {}
    for f in facts:
        if isinstance(f, ClassTokenFact) and not f.variants and f.element_id is not None:
            elements.setdefault(f.element_id, []).append(f)
    out = []
    for group in elements.values():
        fg, fg_raw = _last([_class_use(f, FOREGROUND) for f in group if FOREGROUND in dict(f.declarations or ())])
        bg, bg_raw = _last([_class_use(f, BACKGROUND) for f in group if BACKGROUND in dict(f.declarations or ())])
        long = _long([v for f in group for p, v in f.declarations or () if p in (FOREGROUND, BACKGROUND)])
        out.append(Place(fg, bg, (fg_raw or bg_raw) and not long, any(_unknown(f, TEXT_CLASS_PREFIX) for f in group),
                         any(_unknown(f, BG_CLASS_PREFIX) for f in group), long))
    return out


def rule_places(facts: Sequence[Fact]) -> list[Place]:
    """The CSS rules of one file with a `color` or `background-color` declaration, in source order."""
    rules: dict[tuple[str, ...], list[DeclarationFact]] = {}
    for f in facts:
        if isinstance(f, DeclarationFact) and f.kind == DECLARATION and f.property in (FOREGROUND, BACKGROUND):
            rules.setdefault(f.context, []).append(f)
    out = []
    for decls in rules.values():
        fg, fg_raw = _last([_declaration_use(f) for f in decls if f.property == FOREGROUND])
        bg, bg_raw = _last([_declaration_use(f) for f in decls if f.property == BACKGROUND])
        long = _long([f.value for f in decls])
        out.append(Place(fg, bg, (fg_raw or bg_raw) and not long, too_long=long))
    return out


def _ratios(p: ScopePalette, fg: Use, bg: Use | None) -> dict[str, float] | None:
    """Theme -> ratio after compositing, or None when a color has no value in a theme."""
    out = {}
    for theme in p.themes:
        page, text = p.page(theme), p.color(fg.token, theme)
        under = p.color(bg.token, theme) if bg is not None else page
        if page is None or text is None or under is None:
            return None
        if under.a * (bg.alpha if bg is not None else OPAQUE) < OPAQUE:
            under = blend(Rgba(under.r, under.g, under.b, under.a * (bg.alpha if bg is not None else OPAQUE)), page)
        out[theme] = contrast_ratio(Rgba(text.r, text.g, text.b, text.a * fg.alpha), under)
    return out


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


def contrast_issues(check_id: str, places: Sequence[Place], palette: ScopePalette | None) -> list[dict[str, Any]]:
    """One Issue per place under its threshold in at least one theme (every such theme, the lowest ratio)."""
    if palette is None:
        return []
    issues = []
    for place in places:
        fg, bg = place.fg, place.bg
        if place.raw or (fg is None and not place.unknown):
            continue
        known = fg is not None and palette.is_token(fg.token) and (bg is None or palette.is_token(bg.token))
        if fg is not None and not known and not place.unknown:
            continue  # a token the App scope does not know: `FND-001`
        ratios = _ratios(palette, fg, bg) if fg is not None and known and not place.unknown else None
        if ratios is None or fg is None:
            palette.skip(check_id)
            continue
        bg_roles = palette.roles(bg.token) if bg is not None else (BACKDROP_ROLE,)
        limit = palette.threshold(check_id, palette.roles(fg.token), bg_roles)
        low = {t: r for t, r in ratios.items() if r < limit}
        if low:
            issues.append(_issue(check_id, palette.app_scope, fg, bg, low, limit))
    return issues
