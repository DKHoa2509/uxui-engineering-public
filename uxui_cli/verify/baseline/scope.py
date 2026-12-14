"""The App scope of a Baseline entry (Story 7.5a; FR-52; AD-5, AD-13).

An entry belongs to the App scope in scope whose Checks read its `file`, by the engine's own assignment
(`config.placement`, the function `run_selection` uses); a file no App scope in scope checks (e.g. `lib/colors.ts`
outside every app, or an App scope declared `inScope: false`) is in the shared part (None), counted in every run.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping

from ...config import Placer, app_scopes, generated_roots, normalize_root

# Project-relative file -> the App scope in scope whose Checks read it; None: the shared part (AD-13).
ScopeOf = Callable[[str], str | None]


def scope_of_file(cfg: Mapping[str, object], *, trusted_lock: bool = True) -> ScopeOf:
    """`ScopeOf` of the converted project config. `trusted_lock`: as the run selecting the files decided it."""
    place_of = Placer(tuple(app_scopes(dict(cfg))), generated_roots(dict(cfg)), trusted_lock=trusted_lock)

    def scope_of(rel: str) -> str | None:
        place = place_of(normalize_root(rel))
        return place.scope.name if place.checked and place.scope is not None and place.scope.in_scope else None
    return scope_of
