"""What one verify run measured about itself, for the Envelope (Story 7.6a; FR-22; AD-21, AD-24; NFR-1).

`run_measures` adds to the scan report the run's use of the private verify cache (`cache`: the specifier store and
graph memo of the import graph, the Baseline verdict, the facts of each analysed file and, staged, the index blobs)
and the sources of its file Reason codes (`fileReasonCodeSources`). Neither changes a status, a code or a gap.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .cache import CACHE_FIELD, CacheTally, cache_field
from .code_sources import FILE_CODE_SOURCES, file_code_sources
from .index_view import IndexView
from .workers import FileWork


def run_measures(cache_on: bool, tally: CacheTally, view: IndexView | None, works: Mapping[str, FileWork],
                 partial: Sequence[Mapping[str, Any]], not_run: Sequence[Mapping[str, Any]],
                 unsupported: Iterable[str]) -> dict[str, Any]:
    """`tally`: the cache items the run looked up before its files were analysed (import graph, Baseline)."""
    run = CacheTally()
    run.add(tally)
    run.count_all(w.cache_hit for w in works.values())
    if view is not None:
        run.add(view.cache_tally)
    return {CACHE_FIELD: cache_field(cache_on, run),
            FILE_CODE_SOURCES: file_code_sources(partial, not_run, unsupported, works)}
