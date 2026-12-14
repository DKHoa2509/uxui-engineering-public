"""Per-file work of a verify run in `verify.workers` processes (Story 6.10a; FR-22; AD-24). Internal to `verify`:
`scan_work`, `consumer_scan` and tests import from here or through the `verify` barrel."""
from __future__ import annotations

from .analyze import analyze
from .job import FileWork, ScanJob, WorkItem
from .pool import MIN_FILES_PER_WORKER, channel, process_count, run_items

__all__ = [
    "FileWork",
    "MIN_FILES_PER_WORKER",
    "ScanJob",
    "WorkItem",
    "analyze",
    "channel",
    "process_count",
    "run_items",
]
