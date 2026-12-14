"""Run, Check and file statuses and the status <-> exit mapping of `run` Reason codes (AD-5, PRD §3).

Split out of `reason_codes.py` (one concern: statuses; that module re-exports them).
"""
from __future__ import annotations

from enum import Enum

from .exit_codes import EXIT_CONFLICT, EXIT_FINDINGS, EXIT_INTERNAL, EXIT_INVALID, EXIT_OK, EXIT_UNAVAILABLE


class Level(str, Enum):
    RUN = "run"  # decides the whole run: exactly one status and one exit code
    CHECK = "check"  # status at Check level, never an exit code
    FILE = "file"  # status at file level, never an exit code
    WARNING = "warning"  # warning only: no status, no exit code


class Status(str, Enum):
    """Result statuses of PRD §3."""

    PASS = "PASS"
    NO_NEW_ISSUES = "NO_NEW_ISSUES"
    NA = "N/A"
    PARTIAL = "PARTIAL"
    FAIL = "FAIL"
    NOT_RUN = "NOT_RUN"
    BLOCKED = "BLOCKED"
    ERROR = "ERROR"


class FileStatus(str, Enum):
    """File-level statuses (AD-5: three levels, file / Check / run). Never a run status."""

    UNSUPPORTED = "UNSUPPORTED"  # a File UI no Source adapter checks (PRD §3)


# Status a `run` code carries, by its exit code (PRD §3 table).
STATUS_FOR_RUN_EXIT: dict[int, Status] = {
    EXIT_CONFLICT: Status.BLOCKED,
    EXIT_UNAVAILABLE: Status.NOT_RUN,
    EXIT_INVALID: Status.ERROR,
    EXIT_INTERNAL: Status.ERROR,
}

# Story 3.4a: statuses a `run` code may carry and the exit codes allowed for each (PRD §3 table, no --release).
# Exit 0 has two run statuses (`N/A`, `NO_NEW_ISSUES`), so the mapping goes status -> exits.
RUN_CODE_EXITS: dict[Status, frozenset[int]] = {
    Status.NA: frozenset({EXIT_OK}),
    Status.NO_NEW_ISSUES: frozenset({EXIT_OK}),
    Status.FAIL: frozenset({EXIT_FINDINGS}),  # Story 6.9: `EXCEPTION_EXPIRED`
    Status.NOT_RUN: frozenset({EXIT_UNAVAILABLE}),
    Status.BLOCKED: frozenset({EXIT_CONFLICT}),
    Status.ERROR: frozenset({EXIT_INVALID, EXIT_INTERNAL}),
}
