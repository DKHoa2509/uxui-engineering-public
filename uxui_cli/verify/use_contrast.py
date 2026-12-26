"""The token colors the per-use contrast Checks read, per App scope, and their accounting (Story 7.3b; FR-57; AD-5,
AD-14).

`UseContrast` (one per scan, built by `token_bridge_run.bridge_scan`) gives each App scope a `ScopePalette`: a color
token is a bridged repo token of an App scope using the Token bridge (its Story 7.2 value per theme) or a Framework
`--ds-*` color role (`tokens.framework_colors`, so App scopes without a bridge are checked too). Themes: the bridge's
in an App scope using it, else the Framework's. A token's roles: its effective mapping, or the role a `--ds-*` name
spells. `semantic.color.bg.page` is the backdrop: of a place without a background and of a translucent one.
Threshold: the highest `minimum` of the Runtime contrast pairs (`tokens/contrast-pairs.json`) between the two colors'
roles, else `CONTRAST_MINIMUM_FLOOR` (4.5, body text: a Check does not know the font size), raised by
`checks.<checkId>.minimum`. The Checks record each place they could not evaluate (`ScopePalette.skip`); the report gives
`classContrastNotEvaluated` and one `NOT_RUN` / `TOKEN_UNRESOLVED` outcome per Check that skipped a place. A6-T1: a place
keeps its App scope, so the outcome of one App scope comes from its own places only.
Reads the Framework token directory once, lazily; never a Consumer file.
"""
from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any

from ..config import CONTRAST_MINIMUM_FLOOR, app_scopes, check_minimums
from ..kernel import load_source_json
from ..tokens import BACKDROP_ROLE, ContrastPair, Rgba, ScopeTokens, contrast_pairs, framework_colors, parse_color
from .contrast_diagnostics import TOKEN_UNRESOLVED, USE_CONTRAST_PLACES, Unevaluated
from .engine import CheckOutcome
from .facts import Fact

CONTRAST_PAIRS_FILE = "contrast-pairs.json"
# Report keys: the Envelope field of the places not evaluated, and the Checks that skipped at least one.
CLASS_CONTRAST_NOT_EVALUATED = "classContrastNotEvaluated"
USE_CONTRAST_NOT_RUN = "useContrastNotRun"
NO_MINIMUM = 0.0
_CHANNEL = 255  # colors are compared as a browser stores them


def _eight_bit(color: Rgba) -> tuple[int, ...]:
    return tuple(round(c * _CHANNEL) for c in (color.r, color.g, color.b, color.a))


@dataclass
class _Skips:
    places: list[Unevaluated] = field(default_factory=list)  # the places not evaluated


@dataclass
class ScopePalette:
    """The token colors of one App scope (see the module text)."""

    app_scope: str
    framework: Mapping[str, Mapping[str, tuple[str, Rgba]]]
    pairs: Sequence[ContrastPair]
    minimums: Mapping[str, float | None]  # Check ID -> `checks.<checkId>.minimum` of the App scope
    skips: _Skips
    tokens: ScopeTokens | None = None
    mapping: Mapping[str, Sequence[str]] = field(default_factory=dict)
    # Custom properties built only from tokens (`derived_tokens`): name -> theme -> color. They have no role of their own.
    derived: Mapping[str, Mapping[str, Rgba | None]] = field(default_factory=dict)

    @property
    def themes(self) -> list[str]:
        if self.tokens is not None and self.tokens.themes:
            return list(self.tokens.themes)
        return sorted(self.framework)

    @property
    def theme_selectors(self) -> dict[str, str | None]:
        """Each of `themes` with the selector the Token bridge declares for it (None: a Framework theme)."""
        declared = self.tokens.themes if self.tokens is not None else {}
        return {t: declared.get(t) for t in self.themes}

    def _framework(self, theme: str) -> Mapping[str, tuple[str, Rgba]]:
        if not self.framework:
            return {}
        if theme in self.framework:
            return self.framework[theme]
        for suffix in (f"default/{theme}", f"/{theme}"):
            for key, colors in self.framework.items():
                if key == suffix or key.endswith(suffix):
                    return colors
        return self.framework.get(min(self.framework), {})

    def is_token(self, name: str) -> bool:
        return name in self.mapping or name in self.derived or any(name in t for t in self.framework.values())

    def roles(self, name: str) -> tuple[str, ...]:
        if name in self.mapping:
            return tuple(self.mapping[name])
        found = next((t[name] for t in self.framework.values() if name in t), None)
        return (found[0],) if found else ()

    def color(self, name: str, theme: str) -> Rgba | None:
        if name in self.mapping:
            return self.tokens.value(name, theme).color if self.tokens is not None else None
        if name in self.derived:
            return self.derived[name].get(theme)
        found = self._framework(theme).get(name)
        return found[1] if found else None

    def has_color(self, literal: str) -> bool:
        """A color written out equals the value of a token of the App scope, in some theme."""
        color = parse_color(literal)
        return color is not None and _eight_bit(color) in self._values

    @cached_property
    def _values(self) -> frozenset[tuple[int, ...]]:
        names = {*self.mapping, *(n for t in self.framework.values() for n in t)}
        found = [self.color(n, t) for t in self.themes for n in names]
        own = [c for colors in self.framework.values() for _, c in colors.values()]
        return frozenset(_eight_bit(c) for c in (*found, *own) if c is not None)

    def page(self, theme: str) -> Rgba | None:
        """The `semantic.color.bg.page` color: its bridged token, else the Framework value."""
        bridged = next((n for n, roles in self.mapping.items() if BACKDROP_ROLE in roles), None)
        if bridged is not None:
            return self.color(bridged, theme)
        return next((c for role, c in self._framework(theme).values() if role == BACKDROP_ROLE), None)

    def threshold(self, check_id: str, fg_roles: Collection[str], bg_roles: Collection[str]) -> float:
        found = [p.minimum for p in self.pairs if p.foreground in fg_roles and p.background in bg_roles]
        return max(max(found, default=CONTRAST_MINIMUM_FLOOR), self.minimums.get(check_id) or NO_MINIMUM)

    def skip(self, check_id: str, at: Fact, cause: str, themes: Iterable[str] = ()) -> None:
        """Record one place of `check_id` that could not be evaluated: where, why, and the themes when known."""
        self.skips.places.append(Unevaluated(self.app_scope, check_id, at.file, at.line, at.column, cause,
                                             tuple(sorted(themes))))


@dataclass
class UseContrast:
    """The palettes of one scan (Framework colors and pairs read once, on first use)."""

    token_dir: Path
    cfg: Mapping[str, Any]
    check_ids: Sequence[str]
    skips: _Skips = field(default_factory=_Skips)

    @cached_property
    def _framework(self) -> dict[str, dict[str, tuple[str, Rgba]]]:
        modes = self.cfg.get("modes") if isinstance(self.cfg, Mapping) else None
        brands = modes.get("brands") if isinstance(modes, Mapping) else None
        preset = modes.get("preset") if isinstance(modes, Mapping) else None
        return framework_colors(
            self.token_dir,
            brands=brands if isinstance(brands, list) else None,
            preset=preset if isinstance(preset, str) else None,
        )

    @cached_property
    def _pairs(self) -> tuple[ContrastPair, ...]:
        return contrast_pairs(load_source_json(self.token_dir / CONTRAST_PAIRS_FILE))

    @cached_property
    def _minimums(self) -> dict[str, dict[str, float | None]]:
        return {c: check_minimums(self.cfg, c) for c in self.check_ids}

    def _scope_framework(self, app_scope: str) -> dict[str, dict[str, tuple[str, Rgba]]]:
        scopes = {s.name: s for s in app_scopes(self.cfg)} if isinstance(self.cfg, Mapping) and self.cfg else {}
        scope = scopes.get(app_scope)
        if scope is None or not scope.modes:
            return self._framework
        brands = scope.modes.get("brands")
        preset = scope.modes.get("preset")
        themes = scope.modes.get("themes")
        colors = framework_colors(
            self.token_dir,
            brands=brands if isinstance(brands, list) else None,
            preset=preset if isinstance(preset, str) else None,
        )
        if isinstance(themes, list) and themes:
            allowed = set(themes)
            filtered = {k: v for k, v in colors.items() if k in allowed or k.rsplit("/", 1)[-1] in allowed}
            if filtered:
                return filtered
        return colors

    def palette(self, app_scope: str, tokens: ScopeTokens | None, mapping: Mapping[str, Sequence[str]]
                ) -> ScopePalette:
        minimums = {c: m.get(app_scope) for c, m in self._minimums.items()}
        return ScopePalette(app_scope, self._scope_framework(app_scope), self._pairs, minimums, self.skips, tokens,
                            mapping)

    def report(self) -> dict[str, Any]:
        return {CLASS_CONTRAST_NOT_EVALUATED: len(self.skips.places),
                USE_CONTRAST_NOT_RUN: sorted({p.check_id for p in self.skips.places}),
                USE_CONTRAST_PLACES: list(self.skips.places)}


def use_contrast_outcomes(raw: Mapping[str, Any], app_scope: str | None = None) -> list[CheckOutcome]:
    """`NOT_RUN` / `TOKEN_UNRESOLVED` of each per-use contrast Check that skipped a place (AD-5: at most `PARTIAL`);
    A6-T1: with `app_scope`, a place of that App scope."""
    checks = (raw.get(USE_CONTRAST_NOT_RUN) or [] if app_scope is None else
              sorted({p.check_id for p in raw.get(USE_CONTRAST_PLACES) or [] if p.app_scope == app_scope}))
    return [CheckOutcome(c, ran=False, reason_code=TOKEN_UNRESOLVED) for c in checks]


def class_contrast_field(raw: Mapping[str, Any]) -> dict[str, int]:
    """Envelope `classContrastNotEvaluated` (0 when the scan did not run the Checks)."""
    return {CLASS_CONTRAST_NOT_EVALUATED: raw.get(CLASS_CONTRAST_NOT_EVALUATED, 0)}
