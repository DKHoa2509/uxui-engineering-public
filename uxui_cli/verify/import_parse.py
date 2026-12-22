"""Parse the JS/TS files the specifier store does not know, in worker processes when there are many (perf).

A cold run of a large project (empty verify cache) parses every JS/TS file once for the import graph; in one process
that is most of the run. `parse_specifiers` gives each item's specifiers (`adapters.static_imports`) in item order,
whatever the process count, so the graph does not depend on it. The pool is `process_pool.map_chunks`,
as for `workers.pool`.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

from .adapters import static_imports
from .deadline import stop_if_cancelled
from .process_pool import map_chunks
from .source_text import source_text

# Files per process below which another process costs more than it saves (interpreter start and parser load, about
# a second, against about two milliseconds per file): runs with few unknown files stay in the main process.
PARSE_FILES_PER_WORKER = 512
# Chunks per process: enough to even out files of very different sizes, few enough to keep IPC overhead low.
PARSE_CHUNKS_PER_WORKER = 4
Item = tuple[bytes, str]  # (file content, project-relative path: picks the grammar)


def parse_one(data: bytes, rel: str) -> tuple[str, ...]:
    return static_imports(source_text(data, "replace"), rel).specifiers


def _chunk(items: Sequence[Item]) -> list[tuple[str, ...]]:
    out: list[tuple[str, ...]] = []
    for data, rel in items:
        stop_if_cancelled()
        out.append(parse_one(data, rel))
    return out


def parse_specifiers(items: Sequence[Item], workers: int) -> list[tuple[str, ...]]:
    count = max(1, min(workers, len(items) // PARSE_FILES_PER_WORKER))
    if count == 1:
        return _chunk(items)
    size = max(1, math.ceil(len(items) / (count * PARSE_CHUNKS_PER_WORKER)))
    chunks = [items[i:i + size] for i in range(0, len(items), size)]
    return [found for done in map_chunks(_chunk, chunks, count) for found in done]
