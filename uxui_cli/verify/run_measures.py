"""What one verify run measured about itself, for the Envelope (Story 7.6a; FR-22; AD-21, AD-24; NFR-1).

`run_measures` adds to the scan report the run's use of the private verify cache (`cache`: the specifier store and
graph memo of the import graph, the Baseline verdict, the facts of each analysed file and, staged, the index blobs)
and the sources of its file Reason codes (`fileReasonCodeSources`). Neither changes a status, a code or a gap.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ..config import app_scopes, icon_set_paths
from .cache import CACHE_FIELD, CacheTally, cache_field
from .code_sources import FILE_CODE_SOURCES, file_code_sources
from .consistency_signals import CONSISTENCY_SIGNALS_FIELD, aggregate_consistency_signals
from .index_view import IndexView
from .workers import FileWork


def _scope_modes(cfg: Mapping[str, Any] | None, key: str) -> dict[str, tuple[str, ...]]:
    """`modes.<key>` (`themes`, `densities`) of each App scope."""
    if not isinstance(cfg, Mapping):
        return {}
    root_modes = cfg.get("modes") if isinstance(cfg.get("modes"), Mapping) else {}
    root_values = tuple(root_modes.get(key) or ())
    out: dict[str, tuple[str, ...]] = {}
    for scope in app_scopes(cfg):
        modes = getattr(scope, "modes", None)
        out[scope.name] = tuple(modes.get(key) or root_values) if isinstance(modes, Mapping) else root_values
    return out


def run_measures(cache_on: bool, tally: CacheTally, view: IndexView | None, works: Mapping[str, FileWork],
                 partial: Sequence[Mapping[str, Any]], not_run: Sequence[Mapping[str, Any]],
                 unsupported: Iterable[str], *, owner: Mapping[str, str] | None = None,
                 cfg: Mapping[str, Any] | None = None, whole: bool = True) -> dict[str, Any]:
    """`tally`: the cache items the run looked up before its files were analysed (import graph, Baseline);
    `whole`: the run read every file, not only the changed ones."""
    run = CacheTally()
    run.add(tally)
    run.count_all(w.cache_hit for w in works.values())
    if view is not None:
        run.add(view.cache_tally)
    sigs = [w.signals for w in works.values() if w.signals is not None]
    return {CACHE_FIELD: cache_field(cache_on, run),
            FILE_CODE_SOURCES: file_code_sources(partial, not_run, unsupported, works),
            CONSISTENCY_SIGNALS_FIELD: aggregate_consistency_signals(sigs, owner or {}, _scope_modes(cfg, "themes"),
                                                                      icon_set_paths(cfg),
                                                                      _scope_modes(cfg, "densities"), whole)}
