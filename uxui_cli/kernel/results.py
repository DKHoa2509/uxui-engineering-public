"""Result model (AD-5): aggregation order, run Reason code choice and the single `exit_code` mapping."""
from __future__ import annotations

from typing import Iterable

from .exit_codes import EXIT_CONFLICT, EXIT_FINDINGS, EXIT_INTERNAL, EXIT_OK, EXIT_UNAVAILABLE
from .reason_codes import FileStatus, Level, ReasonCode, Status, reason

# PRD §3 aggregation order, heaviest first. ERROR is not part of it: the run did not execute.
STATUS_ORDER: tuple[Status, ...] = (
    Status.BLOCKED,
    Status.FAIL,
    Status.NOT_RUN,
    Status.PARTIAL,
    Status.NO_NEW_ISSUES,
    Status.PASS,
    Status.NA,
)

# Exit code by status without --release (PRD §3). ERROR without a run code is an internal error.
_STATUS_EXIT: dict[Status, int] = {
    Status.PASS: EXIT_OK,
    Status.NO_NEW_ISSUES: EXIT_OK,
    Status.NA: EXIT_OK,
    Status.PARTIAL: EXIT_OK,
    Status.FAIL: EXIT_FINDINGS,
    Status.NOT_RUN: EXIT_UNAVAILABLE,
    Status.BLOCKED: EXIT_CONFLICT,
    Status.ERROR: EXIT_INTERNAL,
}

# Statuses whose exit code changes under --release (PRD §3).
_RELEASE_STATUS_EXIT: dict[Status, int] = {
    Status.NO_NEW_ISSUES: EXIT_FINDINGS,
    Status.PARTIAL: EXIT_UNAVAILABLE,
}
# Rule EXC-003: a release with valid exceptions as its only gap passes. Because `EXCEPTIONS_ACTIVE` is the last
# gap code, it is the run `reasonCode` only when it is the only gap, so `exit_code` needs no other field.
_RELEASE_SOLE_GAP_OK = ReasonCode.EXCEPTIONS_ACTIVE

# Check/file statuses that mean "not checked": the engine turns them into run `PARTIAL` (some File UI
# still checked) or `NOT_RUN` (nothing checked), so such codes lead to either run status (Story 3.4a).
_UNCHECKED_LOWER_STATUSES: frozenset[Status | FileStatus] = frozenset({Status.NOT_RUN, FileStatus.UNSUPPORTED})
_UNCHECKED_RUN_STATUSES: frozenset[Status] = frozenset({Status.PARTIAL, Status.NOT_RUN})

_DECLARATION_INDEX: dict[ReasonCode, int] = {m: i for i, m in enumerate(ReasonCode)}


def exit_code(status: Status | str, reason_code: str | ReasonCode | None = None, release: bool = False) -> int:
    """The only place that maps a result to a process exit code (AD-5, PRD §3).

    A run's exit code is derived from its (aggregated) status; `release` applies the PRD §3 overrides. The
    Reason code only picks between 2 and 5 for `ERROR` and the EXC-003 carve-out. A `run` code must agree with
    `status` (ValueError otherwise), except that non-verify commands print `ERROR` for every error and take the
    exit code of the code (`exit_code("ERROR", "PIN_MISMATCH")` is 4). `check`/`file`/`warning` codes never
    set the exit code.
    """
    st = Status(status)
    rc = reason(reason_code) if reason_code is not None else None
    if rc is not None and rc.level is Level.RUN and rc.exit_code is not None:
        if st is Status.ERROR:
            if rc.exit_code == EXIT_OK:
                raise ValueError(f"{rc.code} has exit 0 and cannot be an ERROR")
            return rc.exit_code
        if rc.status is not st:
            raise ValueError(f"Status {st.value} does not match {rc.code} (declared {rc.status})")
    if release and st is Status.NO_NEW_ISSUES and rc is _RELEASE_SOLE_GAP_OK:
        return EXIT_OK
    if release and st in _RELEASE_STATUS_EXIT:
        return _RELEASE_STATUS_EXIT[st]
    return _STATUS_EXIT[st]


def aggregate_status(statuses: Iterable[Status | str]) -> Status:
    """Heaviest status by PRD §3 order; nothing to check gives N/A. ERROR is rejected."""
    vals = [Status(s) for s in statuses]
    if Status.ERROR in vals:
        raise ValueError("ERROR does not take part in status aggregation")
    for st in STATUS_ORDER:
        if st in vals:
            return st
    return Status.NA


def _rank(rc: ReasonCode) -> tuple[int, int]:
    # Same status: `run` codes come before `check`/`file` codes, then declaration order.
    return (0 if rc.level is Level.RUN else 1, _DECLARATION_INDEX[rc])


def _leads_to(rc: ReasonCode, run_status: Status) -> bool:
    """Whether `rc` can have led to `run_status`: its declared status, or for an unchecked check/file status
    the run `PARTIAL`/`NOT_RUN` the engine turns it into."""
    if rc.level is Level.WARNING or rc.status is None:
        return False
    if rc.status is run_status:
        return True
    return rc.level is not Level.RUN and rc.status in _UNCHECKED_LOWER_STATUSES and run_status in _UNCHECKED_RUN_STATUSES


def run_reason_codes(run_status: Status | str, codes: Iterable[str | ReasonCode]) -> tuple[str | None, list[str]]:
    """(`reasonCode`, `reasonCodes`) of a run whose aggregated status is `run_status` (AD-5).

    `reasonCodes` lists every cited non-warning code once, heaviest first. `reasonCode` is the heaviest code
    that led to exactly `run_status`: only codes whose status equals it (unchecked check/file codes count
    for `PARTIAL` and `NOT_RUN`); within it `run` codes before `check`/`file` codes, then enum order (so the
    seven conformance gaps follow their declared priority). None when no cited code led to the status.
    """
    st = Status(run_status)
    cited = sorted({reason(c) for c in codes if reason(c).level is not Level.WARNING}, key=_rank)
    matching = [rc for rc in cited if _leads_to(rc, st)]
    return (matching[0].code if matching else None), [rc.code for rc in cited]


def _run_contribution(rc: ReasonCode) -> Status:
    # Without file counts, an unchecked file is taken as nothing checked (alpha.1 rule); the engine
    # (Story 3.4b) lowers it to PARTIAL when other File UI were checked.
    return Status.NOT_RUN if isinstance(rc.status, FileStatus) else Status(rc.status)


def decide_run(codes: Iterable[str | ReasonCode]) -> tuple[Status, str | None]:
    """Run status and run `reasonCode` from the codes cited by a run.

    `warning` codes never affect the run. A cited ERROR code makes the run ERROR. Otherwise
    the run status is the aggregate, and `reasonCode` is the heaviest code that led to exactly
    that status (`run_reason_codes`).
    """
    cited = [reason(c) for c in codes]
    decisive = [rc for rc in cited if rc.level is not Level.WARNING and rc.status is not None]
    errors = [rc for rc in decisive if rc.status is Status.ERROR]
    if errors:
        return Status.ERROR, min(errors, key=_rank).code
    run_status = aggregate_status(_run_contribution(rc) for rc in decisive)
    return run_status, run_reason_codes(run_status, decisive)[0]


def warning_entry(code: str | ReasonCode, count: int) -> dict[str, object]:
    """Envelope `warnings` item. Any enum code may be cited; its status and exit code do not apply."""
    return {"code": reason(code).code, "count": count}
