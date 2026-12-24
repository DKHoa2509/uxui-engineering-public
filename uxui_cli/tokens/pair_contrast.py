"""Contrast of the Framework's role pairs on a Consumer repo's bridged token values (Story 7.3a; FR-51, FR-57; AD-14).

Pure: the input is the Runtime's `tokens/contrast-pairs.json` content, the effective mapping of one App scope and its
resolved tokens (`ScopeTokens`, Story 7.2); nothing here reads a Consumer file.
- required roles: every role of the pairs (both sides) not marked `optional` in that file, whatever the Profile; no config key or bridge entry narrows it.
- per theme of the App scope, a pair is evaluated when both roles are mapped and every token of both roles resolves
  to a color; then every (foreground token, background token) combination is one ratio. A pair with an unmapped role
  or an unresolved token is not evaluated (`contrastPairsNotEvaluated`); a Framework token value never stands in.
- threshold: the pair's `minimum`, raised (never lowered) by the configured minimum.
- alpha: a translucent foreground is blended onto its background; a translucent background is first blended onto the
  value of `BACKDROP_ROLE` (the page) of the same theme; with no opaque page value the pair is not evaluated.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .color_value import Rgba
from .consumer_values import DEFAULT_DENSITY, ResolvedToken, ScopeTokens
from .wcag import ratio

# The role whose value a translucent background is blended onto (the page surface, as in a rendered screen).
BACKDROP_ROLE = "semantic.color.bg.page"
OPAQUE = 1.0
TRANSLUCENT_BACKDROP_REASON = f"no opaque {BACKDROP_ROLE} value to blend a translucent background onto"


@dataclass(frozen=True)
class ContrastPair:
    foreground: str
    background: str
    minimum: float
    purpose: str
    # A role a product may not have (app chrome, a separate error text color): the pair is measured where both roles are
    # mapped; an unmapped one is no missing role.
    optional: bool = False


@dataclass(frozen=True)
class PairFailure:
    """One (foreground token, background token) combination of a pair under its threshold in one theme."""

    theme: str
    pair: ContrastPair
    foreground: ResolvedToken
    background: ResolvedToken
    ratio: float
    threshold: float


@dataclass(frozen=True)
class ScopeContrast:
    """Token contrast of one App scope: pair counts over its themes, the roles of no mapping, unresolved tokens."""

    app_scope: str
    themes: tuple[str, ...]
    evaluated: int
    not_evaluated: int
    missing_roles: tuple[str, ...]
    unresolved: tuple[ResolvedToken, ...]
    failures: tuple[PairFailure, ...]
    # Story 7.6a: (theme, evaluated, not evaluated) in theme order; summed, the two counts above.
    by_theme: tuple[tuple[str, int, int], ...] = ()
    # A6-T1: (theme, token) of `unresolved`, in the same order.
    unresolved_by_theme: tuple[tuple[str, ResolvedToken], ...] = ()


def contrast_pairs(data: Sequence[Mapping[str, Any]]) -> tuple[ContrastPair, ...]:
    """The pairs of a `tokens/contrast-pairs.json` document, in file order."""
    return tuple(ContrastPair(str(p["foreground"]), str(p["background"]), float(p["minimum"]), str(p.get("purpose", "")),
                              p.get("optional") is True)
                 for p in data)


def required_roles(pairs: Iterable[ContrastPair]) -> frozenset[str]:
    return frozenset(r for p in pairs if not p.optional for r in (p.foreground, p.background))


def role_tokens(mapping: Mapping[str, Sequence[str]]) -> dict[str, tuple[str, ...]]:
    """Role -> the repo tokens mapped to it (sorted), from an effective mapping (token -> roles)."""
    out: dict[str, list[str]] = {}
    for token, roles in mapping.items():
        for role in roles:
            out.setdefault(role, []).append(token)
    return {role: tuple(sorted(tokens)) for role, tokens in out.items()}


def missing_roles(mapping: Mapping[str, Sequence[str]], pairs: Iterable[ContrastPair]) -> tuple[str, ...]:
    """Required roles no token of the effective mapping maps to (sorted)."""
    return tuple(sorted(required_roles(pairs) - set(role_tokens(mapping))))


def _wcag(c: Rgba) -> dict[str, Any]:
    return {"components": [c.r, c.g, c.b], "alpha": OPAQUE}


def blend(top: Rgba, under: Rgba) -> Rgba:
    """`top` composited onto the opaque `under` (source-over)."""
    a = top.a
    return Rgba(top.r * a + under.r * (1 - a), top.g * a + under.g * (1 - a), top.b * a + under.b * (1 - a), OPAQUE)


def contrast_ratio(fg: Rgba, bg: Rgba) -> float:
    """WCAG ratio of `fg` blended onto the opaque `bg`."""
    return ratio(_wcag(blend(fg, bg)), _wcag(bg))


class _Theme:
    """The resolved tokens of one theme, memoized."""

    def __init__(self, tokens: ScopeTokens, theme: str, roles: Mapping[str, tuple[str, ...]]) -> None:
        self.tokens, self.theme, self.roles = tokens, theme, roles
        self.cache: dict[str, ResolvedToken] = {}

    def get(self, name: str) -> ResolvedToken:
        if name not in self.cache:
            self.cache[name] = self.tokens.value(name, self.theme, DEFAULT_DENSITY)
        return self.cache[name]

    def backdrop(self) -> Rgba | None:
        colors = [self.get(t).color for t in self.roles.get(BACKDROP_ROLE, ())]
        opaque = [c for c in colors if c is not None and c.a >= OPAQUE]
        return opaque[0] if opaque else None


def _opaque_background(theme: _Theme, token: ResolvedToken) -> Rgba | None:
    color = token.color
    if color is None or color.a >= OPAQUE:
        return color
    backdrop = theme.backdrop()
    return blend(color, backdrop) if backdrop is not None else None


def evaluate_scope(tokens: ScopeTokens, mapping: Mapping[str, Sequence[str]], pairs: Sequence[ContrastPair],
                   minimum: float | None = None) -> ScopeContrast:
    """Token contrast of one App scope (module text); `minimum`: the configured threshold (None: the pairs' own)."""
    roles = role_tokens(mapping)
    evaluated = not_evaluated = 0
    unresolved: dict[tuple[str, str], ResolvedToken] = {}
    failures: list[PairFailure] = []
    by_theme: list[tuple[str, int, int]] = []
    for theme_name in tokens.themes:
        theme = _Theme(tokens, theme_name, roles)
        before = (evaluated, not_evaluated)
        for pair in pairs:
            fg_tokens, bg_tokens = roles.get(pair.foreground, ()), roles.get(pair.background, ())
            if not fg_tokens or not bg_tokens:
                not_evaluated += 0 if pair.optional else 1
                continue
            bad = [t for t in (*fg_tokens, *bg_tokens) if theme.get(t).color is None]
            backgrounds = {t: _opaque_background(theme, theme.get(t)) for t in bg_tokens}
            if bad or any(c is None for c in backgrounds.values()):
                not_evaluated += 1
                for name in bad:
                    unresolved.setdefault((theme_name, name), theme.get(name))
                for name, color in backgrounds.items():
                    if color is None and name not in bad:
                        token = theme.get(name)
                        unresolved.setdefault((theme_name, name), ResolvedToken(
                            name, None, TRANSLUCENT_BACKDROP_REASON, token.file, token.line, token.column))
                continue
            evaluated += 1
            threshold = max(pair.minimum, minimum or pair.minimum)
            for fg_name in fg_tokens:
                fg = theme.get(fg_name)
                for bg_name in bg_tokens:
                    fg_color, bg_color = fg.color, backgrounds[bg_name]
                    if fg_color is None or bg_color is None:
                        continue  # excluded above; keeps the types exact
                    r = contrast_ratio(fg_color, bg_color)
                    if r < threshold:
                        failures.append(PairFailure(theme_name, pair, fg, theme.get(bg_name), r, threshold))
        by_theme.append((theme_name, evaluated - before[0], not_evaluated - before[1]))
    return ScopeContrast(tokens.app_scope, tuple(tokens.themes), evaluated, not_evaluated,
                         missing_roles(mapping, pairs), tuple(unresolved[k] for k in sorted(unresolved)),
                         tuple(failures), tuple(by_theme), tuple((k[0], unresolved[k]) for k in sorted(unresolved)))
