"""The verify engine's aggregation (Story 3.4b, AD-5): file, Check and run status, conformance gaps.

Three levels: each file and each Check has its own result; only this function turns them into the run status.
`PASS` has one meaning in every repo and mode: every applicable `static` Check ran on every File UI in scope,
with no Issue and no conformance gap. Anything missing is never `PASS`:

- a File UI not checked (`UNSUPPORTED`), a file only partly checked (a `file` code on a checked file), or an
  applicable Check that did not run (`check` `NOT_RUN`) -> `PARTIAL` while some File UI was checked, `NOT_RUN`
  when none was (`NO_SUPPORTED_FILES`); there is no ratio threshold;
- a conformance gap -> `NO_NEW_ISSUES` with the gap in `conformanceGaps`;
- an Issue -> `FAIL`; a `run` code given by the caller -> its own status (e.g. `BLOCKED`).

The run status is the heaviest by PRD §3 order and `reasonCode` follows `kernel.run_reason_codes`. No parameter
takes a CLI flag or a config key, so none can turn `NO_NEW_ISSUES`, `PARTIAL` or `FAIL` into `PASS`.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..kernel import (
    CONFORMANCE_GAP_CODES,
    Level,
    ReasonCode,
    Status,
    aggregate_status,
    conformance_gap,
    exit_code,
    reason,
    run_reason_codes,
)
from ..tokens import APPROVAL_DETAILS

# Separator of the merged `detail` of one gap code (AD-5: source codes sorted, comma, no space).
GAP_DETAIL_SEPARATOR = ","
# Run statuses a caller-given `run` code may carry: `ERROR` does not aggregate (the run did not execute), `N/A`
# (`NO_CHANGED_FILES`) is decided before any file is checked, and conformance gaps come in through `gaps`. Story 6.9:
# `FAIL` (`EXCEPTION_EXPIRED`: an expired register entry; its Issue is counted in `issue_count` too).
_CALLER_RUN_STATUSES = frozenset({Status.BLOCKED, Status.NOT_RUN, Status.FAIL})
# Story 5.5 (AD-5): gap codes whose `count` is the number of distinct items of the merged `detail` (one Check disabled
# in two selected App scopes is one disabled Check), not the sum of the per App scope counts.
_COUNT_IS_DETAIL_ITEMS = frozenset({"CHECKS_DISABLED"})
# Story 7.1a (AD-14): gap codes whose `detail` items keep a fixed order instead of sorting.
# AD-14, Story 7.1a/7.5b: gap codes whose inputs carry a raw count that may be 0 (an App scope using the Token bridge
# with no bridged use checked); the merged `count` is their sum with the floor of one applied once, so the run's
# `TOKEN_BRIDGE_ACTIVE` count equals `bridgedTokenUsageCount`, at least 1, and each App scope's own result gets its own.
_COUNT_SUM_AT_LEAST_ONE = frozenset({"TOKEN_BRIDGE_ACTIVE"})
_GAP_COUNT_FLOOR = 1
_DETAIL_ORDER: dict[str, tuple[str, ...]] = {"TOKEN_BRIDGE_UNAPPROVED": APPROVAL_DETAILS}


@dataclass(frozen=True)
class FileOutcome:
    """Result of one File UI. `checked`: a Source adapter ran on it. `reason_code`: its `file` code, required when
    it was not checked (`UNSUPPORTED_SOURCE_FILE`); on a checked file it means only partly checked (Epic 6)."""

    path: str
    checked: bool
    reason_code: str | None = None
    app_scope: str | None = None
    # Story 6.3: further `file` codes of the same file (a JS/TS file can be both `PARSE_ERROR_RECOVERED` and
    # `CLASS_EXPRESSION_UNANALYZED`); cited in `reasonCodes`, they need `reason_code`.
    more_reason_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class CheckOutcome:
    """Result of one applicable Check. `ran` False needs its `check` code (e.g. `RULE_NOT_IN_RUNTIME`)."""

    check_id: str
    ran: bool
    reason_code: str | None = None


@dataclass(frozen=True)
class GapInput:
    """A conformance gap as emitted. `app_scope` None: not attributable to one App scope, counts for every one.
    `holds_every_change`: a narrow run whose only changes are ones it cannot read (a submodule commit, a file outside a
    sparse checkout), which this gap names: without a file to check, the gap decides the status, not `NOT_RUN`."""

    code: str
    count: int
    detail: str | None = None
    app_scope: str | None = None
    holds_every_change: bool = False


@dataclass(frozen=True)
class RunOutcome:
    status: Status
    reason_code: str | None
    reason_codes: list[str]
    conformance_gaps: list[dict[str, Any]] = field(default_factory=list)

    def exit_code(self, release: bool) -> int:
        return exit_code(self.status, self.reason_code, release)


def _require_level(code: str | None, level: Level, what: str) -> ReasonCode:
    if code is None:
        raise ValueError(f"{what} needs a {level.value} Reason code")
    rc = reason(code)
    if rc.level is not level:
        raise ValueError(f"{what}: {rc.code} is a {rc.level.value} code, not {level.value}")
    return rc


def _merge_detail(details: Iterable[str], order: Sequence[str] = ()) -> str | None:
    parts = sorted({p for d in details for p in d.split(GAP_DETAIL_SEPARATOR) if p},
                   key=lambda p: (order.index(p) if p in order else len(order), p))
    return GAP_DETAIL_SEPARATOR.join(parts) if parts else None


def merge_gaps(gaps: Iterable[GapInput], selected_app_scopes: Sequence[str] | None) -> list[dict[str, Any]]:
    """`conformanceGaps` of the run: gaps of the selected App scopes plus the shared ones (AD-5, AD-13), whatever
    the Scope file; one item per code in priority order, counts summed (a code whose count is a union of files,
    `SCOPE_EXCLUDED` from Story 5.4, arrives as one shared item already counted), details merged; Story 5.5:
    `CHECKS_DISABLED` counts the distinct Check IDs of its merged detail; AD-14: `TOKEN_BRIDGE_ACTIVE` sums the raw
    per App scope uses and floors the sum once at 1."""
    selected = None if selected_app_scopes is None else set(selected_app_scopes)
    by_code: dict[str, list[GapInput]] = {}
    for gap in gaps:
        floored = gap.code in _COUNT_SUM_AT_LEAST_ONE and gap.count == 0
        conformance_gap(gap.code, _GAP_COUNT_FLOOR if floored else gap.count, gap.detail)  # validates code and count
        if gap.app_scope is None or selected is None or gap.app_scope in selected:
            by_code.setdefault(gap.code, []).append(gap)
    out: list[dict[str, Any]] = []
    for code in CONFORMANCE_GAP_CODES:
        if code not in by_code:
            continue
        detail = _merge_detail((g.detail for g in by_code[code] if g.detail is not None), _DETAIL_ORDER.get(code, ()))
        count = sum(g.count for g in by_code[code])
        if code in _COUNT_SUM_AT_LEAST_ONE:
            count = max(_GAP_COUNT_FLOOR, count)
        if code in _COUNT_IS_DETAIL_ITEMS and detail is not None:
            count = len(detail.split(GAP_DETAIL_SEPARATOR))
        out.append(conformance_gap(code, count, detail))
    return out


def aggregate_run(*, files: Sequence[FileOutcome], checks: Sequence[CheckOutcome], issue_count: int,
                  gaps: Sequence[GapInput] = (), selected_app_scopes: Sequence[str] | None = None,
                  run_codes: Sequence[str] = ()) -> RunOutcome:
    """Run status, `reasonCode`, `reasonCodes` and `conformanceGaps` of one verify run.

    Story 6.2 removed the alpha.1 rule «a file `UNSUPPORTED` makes the whole run `NOT_RUN`» (and its R1 parameter):
    a file `UNSUPPORTED` is a File UI not checked, so the run is at most `PARTIAL`. `run_codes`: `run` codes the
    caller already decided (status `BLOCKED`, `NOT_RUN` or, Story 6.9, `FAIL`).
    """
    if issue_count < 0:
        raise ValueError("issue_count must be >= 0")
    cited: list[ReasonCode] = []
    statuses: list[Status] = []
    for code in run_codes:
        rc = _require_level(code, Level.RUN, "run code")
        if rc.status not in _CALLER_RUN_STATUSES:
            raise ValueError(f"run code {rc.code} ({rc.status}) cannot be aggregated; pass gaps through `gaps`")
        cited.append(rc)
        statuses.append(Status(rc.status))

    checked = [f for f in files if f.checked]
    unchecked = [f for f in files if not f.checked]
    for f in files:
        if f.reason_code is not None or not f.checked or f.more_reason_codes:
            cited.append(_require_level(f.reason_code, Level.FILE, f"file {f.path}"))
        cited.extend(_require_level(code, Level.FILE, f"file {f.path}") for code in f.more_reason_codes)
    incomplete = [f for f in checked if f.reason_code is not None]
    not_run_checks = [c for c in checks if not c.ran]
    for c in not_run_checks:
        cited.append(_require_level(c.reason_code, Level.CHECK, f"Check {c.check_id}"))

    only_unread = not files and any(g.holds_every_change for g in gaps)  # never `PASS`: the gap is in `gap_items`
    if not checked and not only_unread:
        # Nothing checked can never pass. A caller run code keeps its own reasonCode.
        statuses.append(Status.NOT_RUN)
        if not run_codes:
            cited.append(ReasonCode.NO_SUPPORTED_FILES)
    elif unchecked or incomplete or not_run_checks:
        statuses.append(Status.PARTIAL)
    if issue_count:
        statuses.append(Status.FAIL)

    gap_items = merge_gaps(gaps, selected_app_scopes)
    if gap_items:
        statuses.append(Status.NO_NEW_ISSUES)
        cited.extend(reason(g["code"]) for g in gap_items)
    statuses.append(Status.PASS)  # only wins when nothing above was added

    status = aggregate_status(statuses)
    reason_code, reason_codes = run_reason_codes(status, cited)
    return RunOutcome(status, reason_code, reason_codes, gap_items)
