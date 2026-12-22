"""Parse the JS/TS files the specifier store does not know, in worker processes when there are many (perf).

A cold run of a large project (empty verify cache) parses every JS/TS file once for the import graph; in one process
that is most of the run. `parse_specifiers` gives each item's specifiers (`adapters.static_imports`) in item order,
whatever the process count, so the graph does not depend on it. The pool starts its workers with `spawn`, like
`workers.pool` (the CLI's own interpreter and package, never a file of the Consumer repo, AD-2).
"""
from __future__ import annotations

import math
import multiprocessing
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor

from .adapters import static_imports
from .source_text import source_text

# Files per process below which another process costs more than it saves (interpreter start and parser load, about
# a second, against about two milliseconds per file): runs with few unknown files stay in the main process.
PARSE_FILES_PER_WORKER = 512
# Chunks per process: enough to even out files of very different sizes, few enough to keep IPC overhead low.
PARSE_CHUNKS_PER_WORKER = 4
START_METHOD = "spawn"  # as `workers.pool`: no fork of a process that may hold threads (`deadline`)
Item = tuple[bytes, str]  # (file content, project-relative path: picks the grammar)


def parse_one(data: bytes, rel: str) -> tuple[str, ...]:
    return static_imports(source_text(data, "replace"), rel).specifiers


def _chunk(items: Sequence[Item]) -> list[tuple[str, ...]]:
    return [parse_one(data, rel) for data, rel in items]


def parse_specifiers(items: Sequence[Item], workers: int) -> list[tuple[str, ...]]:
    count = max(1, min(workers, len(items) // PARSE_FILES_PER_WORKER))
    if count == 1:
        return _chunk(items)
    size = max(1, math.ceil(len(items) / (count * PARSE_CHUNKS_PER_WORKER)))
    chunks = [items[i:i + size] for i in range(0, len(items), size)]
    with ProcessPoolExecutor(count, mp_context=multiprocessing.get_context(START_METHOD)) as pool:
        return [found for done in pool.map(_chunk, chunks) for found in done]
