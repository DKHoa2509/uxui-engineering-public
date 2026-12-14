"""Worker processes of one verify run (Story 6.10a; AD-2, AD-24).

`run_items` analyses every `WorkItem` and returns one `FileWork` per item, in item order whatever the process count,
so the Envelope does not depend on `verify.workers`. Processes used: `verify.workers` (default the CPU cores), but
never more than one per `MIN_FILES_PER_WORKER` items; one means the main process (no pool). The pool starts its
workers with `spawn` (the CLI's own interpreter and package, never a file of the Consumer repo, AD-2); each worker
gets the `ScanJob` once (initializer) and loads the parsers once (`adapters.jsx_parse`). Every result, in a worker or
in the main process, goes through `channel` (tests record what crosses it).
"""
from __future__ import annotations

import math
import multiprocessing
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor

from .analyze import analyze
from .job import FileWork, ScanJob, WorkItem

# Files per worker below which another process costs more than it saves (interpreter start and parser load, about
# a second, against a few milliseconds per file): small runs and most tests stay in the main process.
MIN_FILES_PER_WORKER = 64
# Chunks per worker: enough to even out files of very different sizes, few enough to keep IPC overhead low.
CHUNKS_PER_WORKER = 4
START_METHOD = "spawn"  # no fork of a process that may hold threads (`deadline`); same on every platform

_JOB: dict[str, ScanJob] = {}


def channel(work: FileWork) -> FileWork:
    """What a worker hands back for one file (identity; the one place a test swaps for a recorder)."""
    return work


def _init(job: ScanJob) -> None:
    _JOB["job"] = job


def _chunk(items: Sequence[WorkItem]) -> list[FileWork]:
    job = _JOB["job"]
    return [channel(analyze(job, item)) for item in items]


def process_count(workers: int, items: int) -> int:
    return max(1, min(workers, math.ceil(items / MIN_FILES_PER_WORKER)))


def run_items(job: ScanJob, items: Sequence[WorkItem], workers: int) -> list[FileWork]:
    count = process_count(workers, len(items))
    if count == 1:
        return [channel(analyze(job, item)) for item in items]
    size = max(1, math.ceil(len(items) / (count * CHUNKS_PER_WORKER)))
    chunks = [items[i:i + size] for i in range(0, len(items), size)]
    context = multiprocessing.get_context(START_METHOD)
    with ProcessPoolExecutor(count, mp_context=context, initializer=_init, initargs=(job,)) as pool:
        return [work for done in pool.map(_chunk, chunks) for work in done]
