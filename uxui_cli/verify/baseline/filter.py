"""Filter a verify report through the Baseline (Story 7.5a; FR-52; AD-5, AD-10, AD-12, AD-13). Pure.

AD-10 order: raw Issues -> live exceptions -> Baseline. An Issue is filtered only when an entry has both its `file`
(POSIX NFC) and its fingerprint; Issues without a file (`EXCEPTION_EXPIRED`, the strict-tier Issue) never are. The
gap `BASELINE_NOT_EMPTY` does not depend on what was filtered or on the Scope file: per App scope, the number of
entries the engine assigns to it, plus the shared entries (`scope.scope_of_file`); the engine keeps the selected App
scopes and the shared part (AD-5), so a run that filters an Issue always carries the gap and never is `PASS`.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from typing import Any

from ..fingerprint import FINGERPRINT_FIELD, posix_nfc_path
from .document import FILE_FIELD, recordable
from .load import Baseline
from .scope import ScopeOf

# Report keys: the Issues the Baseline filtered (never printed; `baselinedIssueCount` counts them) and the gap units
# (`[{appScope, count}]`, appScope None: the shared part).
BASELINED_ISSUES = "baselinedIssues"
BASELINE_GAPS = "baselineGaps"
APP_SCOPE_KEY = "appScope"
COUNT_KEY = "count"
# Report statuses an Issue count decides (a stopped or `N/A` report is left as it is).
_DECIDED_BY_ISSUES = ("PASS", "FAIL")


def baseline_gaps(baseline: Baseline, scope_of: ScopeOf) -> list[dict[str, Any]]:
    """Entries per App scope (None: shared), App scopes with no entry left out."""
    counts = Counter(scope_of(e.file) for e in baseline.entries)
    return [{APP_SCOPE_KEY: name, COUNT_KEY: n}
            for name, n in sorted(counts.items(), key=lambda kv: (kv[0] is not None, kv[0] or ""))]


def _key(issue: Mapping[str, Any]) -> tuple[str, str]:
    return posix_nfc_path(str(issue.get(FILE_FIELD) or "")), str(issue.get(FINGERPRINT_FIELD) or "")


def filter_report(report: dict[str, Any], baseline: Baseline | None, scope_of: ScopeOf) -> dict[str, Any]:
    """`report` with the Issues an entry matches moved to `BASELINED_ISSUES` and the gap units added."""
    if baseline is None or report.get("status") not in _DECIDED_BY_ISSUES:
        return report
    recorded = {(posix_nfc_path(e.file), e.fingerprint) for e in baseline.entries}
    kept: list[dict[str, Any]] = []
    filtered: list[dict[str, Any]] = []
    for issue in report.get("issues") or []:
        (filtered if recordable(issue) and _key(issue) in recorded else kept).append(issue)
    return {**report, "status": "FAIL" if kept else "PASS", "issues": kept, BASELINED_ISSUES: filtered,
            BASELINE_GAPS: baseline_gaps(baseline, scope_of)}
