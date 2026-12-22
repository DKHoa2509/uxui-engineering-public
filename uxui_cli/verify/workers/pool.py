"""Worker processes of one verify run (Story 6.10a; AD-2, AD-24).

`run_items` analyses every `WorkItem` and returns one `FileWork` per item, in item order whatever the process count,
so the Envelope does not depend on `verify.workers`. Processes used: `verify.workers` (default the CPU cores), but
never more than one per `MIN_FILES_PER_WORKER` items; one means the main process (no pool). The pool
(`process_pool`: `spawn`, and it ends with a run past its timeout) gives each worker the `ScanJob` once (initializer) and loads the parsers once (`adapters.jsx_parse`). Every result, in a worker or
in the main process, goes through `channel` (tests record what crosses it).
"""
from __future__ import annotations

import math
from collections.abc import Sequence

from ..deadline import stop_if_cancelled
from ..process_pool import map_chunks
from .analyze import analyze
from .job import FileWork, ScanJob, WorkItem

# Files per worker below which another process costs more than it saves (interpreter start and parser load, about
# a second, against a few milliseconds per file): small runs and most tests stay in the main process.
MIN_FILES_PER_WORKER = 64
# Chunks per worker: enough to even out files of very different sizes, few enough to keep IPC overhead low.
CHUNKS_PER_WORKER = 4

_JOB: dict[str, ScanJob] = {}


def channel(work: FileWork) -> FileWork:
    """What a worker hands back for one file (identity; the one place a test swaps for a recorder)."""
    return work


def _analyzed(job: ScanJob, items: Sequence[WorkItem]) -> list[FileWork]:
    out: list[FileWork] = []
    for item in items:
        stop_if_cancelled()
        out.append(channel(analyze(job, item)))
    return out


def _init(job: ScanJob) -> None:
    _JOB["job"] = job


def _chunk(items: Sequence[WorkItem]) -> list[FileWork]:
    return _analyzed(_JOB["job"], items)


def process_count(workers: int, items: int) -> int:
    return max(1, min(workers, math.ceil(items / MIN_FILES_PER_WORKER)))


def run_items(job: ScanJob, items: Sequence[WorkItem], workers: int) -> list[FileWork]:
    count = process_count(workers, len(items))
    if count == 1:
        return _analyzed(job, items)
    size = max(1, math.ceil(len(items) / (count * CHUNKS_PER_WORKER)))
    chunks = [items[i:i + size] for i in range(0, len(items), size)]
    return [work for done in map_chunks(_chunk, chunks, count, _init, (job,)) for work in done]
