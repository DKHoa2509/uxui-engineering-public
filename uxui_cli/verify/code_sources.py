"""Which part of verify emitted each file Reason code of a run (Story 7.6a; FR-22; AD-10, AD-11).

Envelope `fileReasonCodeSources`: for each file-level code the run cites on a file (`partialFiles`, `notRunFiles`,
`unsupportedFiles`), `{files, bySource}`. `files` is the number of files carrying the code; `bySource` counts them per
source: a Source adapter (`css`, `html`, `jsx`, as in `filesByAdapter`), a lexer of `raw-literal-sweep`
(`raw-literal-sweep:css`, `raw-literal-sweep:markup`, `raw-literal-sweep:js`), the sweep's safe reader
(`raw-literal-sweep:safe-read`, `SOURCE_FILE_REFUSED`; a file nested past `source_limits` is counted under the Source
adapter or lexer that refused it), the import graph whose parser could not be loaded
(`import-graph`, a Framework test/story file left unchecked) or the file selection (`file-selection`, a File UI no
enabled Source adapter reads). A file whose code two sources emitted counts once in `files` and once under each source,
so the sum of `bySource` is at least `files`. A measurement only: it never changes a status or a code.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Protocol

from ..kernel import ReasonCode

FILE_CODE_SOURCES = "fileReasonCodeSources"
SAFE_READ_SOURCE = "raw-literal-sweep:safe-read"
GRAPH_SOURCE = "import-graph"
SELECTION_SOURCE = "file-selection"
_REFUSED = ReasonCode.SOURCE_FILE_REFUSED.code
_UNSUPPORTED = ReasonCode.UNSUPPORTED_SOURCE_FILE.code


class _Work(Protocol):
    """What the run knows of one analysed file (`workers.FileWork`)."""

    code_sources: dict[str, list[str]]


def _sources(rel: str, code: str, works: Mapping[str, _Work]) -> list[str]:
    work = works.get(rel)
    found = work.code_sources.get(code) if work is not None else None
    if code == _REFUSED and not found:
        return [SAFE_READ_SOURCE]  # refused before any lexer or Source adapter read the file
    # Not analysed at all: a Framework test/story file kept unchecked because the import graph is not known.
    return list(found) if found else [GRAPH_SOURCE]


def _codes(entry: Mapping[str, Any]) -> Iterable[str]:
    return entry.get("reasonCodes") or [entry["reasonCode"]]


def file_code_sources(partial: Sequence[Mapping[str, Any]], not_run: Sequence[Mapping[str, Any]],
                      unsupported: Iterable[str], works: Mapping[str, _Work]) -> dict[str, Any]:
    """The Envelope value over the run's file entries (`unsupported`: the `UNSUPPORTED` File UI; `works`: the
    analysed files by path)."""
    by_code: dict[str, dict[str, set[str]]] = {}  # code -> file -> sources
    for entry in (*partial, *not_run):
        for code in _codes(entry):
            by_code.setdefault(code, {}).setdefault(entry["file"], set()).update(_sources(entry["file"], code, works))
    for rel in unsupported:
        by_code.setdefault(_UNSUPPORTED, {}).setdefault(rel, set()).add(SELECTION_SOURCE)
    out: dict[str, Any] = {}
    for code in sorted(by_code):
        files = by_code[code]
        counts: dict[str, int] = {}
        for found in files.values():
            for source in found:
                counts[source] = counts.get(source, 0) + 1
        out[code] = {"files": len(files), "bySource": dict(sorted(counts.items()))}
    return out
