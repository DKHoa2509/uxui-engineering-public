"""Status and exit code of a verify run from Reason codes and the engine (Stories 3.4a, 3.4b; AD-5, audit MV-15).

No message text is ever matched: an error report carries a `run` `reasonCode` and its status comes from the enum
(`kernel.decide_run`); every other report goes through the engine (`engine.aggregate_run`), the only place that
decides `PASS`. The exit code comes only from the run status (`kernel.exit_code`). Every Envelope built here has
`conformanceGaps` (Story 3.4b), empty when the run has no gap.
"""
from __future__ import annotations

from collections.abc import Collection
from typing import Any, Mapping

from ..kernel import (
    CONFORMANCE_GAPS_FIELD,
    REASON_CODES_FIELD,
    Level,
    Status,
    decide_run,
    exit_code,
    new_run_id,
    now_utc,
    reason,
)
from ..config import OUT_OF_SCOPE_APP
from .consumer_scan import (CHECKS_NOT_RUN, EXCLUDED_UI, EXTERNAL_CONFIG, OUT_OF_SCOPE_APP_SCOPES,
                            SELECTED_APP_SCOPES, SOURCE_ADAPTERS)
from .baseline import BASELINE_GAPS
from .class_results import unresolved_check_outcomes
from .disabled_checks import disabled_gaps
from .engine import CheckOutcome, FileOutcome, GapInput, RunOutcome, aggregate_run
from .exceptions import EXCEPTION_EXPIRED, EXCEPTION_GAPS, EXPIRED_EXCEPTIONS
from . import file_results
from .scope_select import MIN_GAP_COUNT, NARROW_FIELDS, ONLY_UNREAD, PARTIAL_SCOPE, UNCOVERED_UI
from .token_bridge_run import bridge_gaps
from .token_contrast import token_contrast_outcomes
from .use_contrast import use_contrast_outcomes

# The alpha.1 exception register: every accepted place is one `EXCEPTIONS_ACTIVE` item (AD-5, Rule EXC-002).
EXCEPTIONS_ACTIVE = "EXCEPTIONS_ACTIVE"
# Story 3.5 (AD-5, AD-13): a `changed`/`staged` run with a non-empty Scope file always has this gap: never `PASS`.
# Review H-3: File UI outside every `sourceRoots` are this gap in every scope (count = union of files).
SCOPE_EXCLUDED = "SCOPE_EXCLUDED"
# Review H-3 (AD-5): a config other than `<project root>/design.config.json`; one source, so `count` 1; Story 5.7: `detail`
# is the resolved path of the config file used.
EXTERNAL_CONFIG_GAP = "EXTERNAL_CONFIG"
# Story 7.5a (AD-5, AD-13): entries of a non-empty Baseline, per App scope (shared entries: in every run).
BASELINE_NOT_EMPTY = "BASELINE_NOT_EMPTY"
PACKAGE_ENVELOPE_MODE = "package"  # `mode` of the Envelope of Verify gói
_ONE_SOURCE = 1


def decided_outcome(raw: dict[str, Any]) -> RunOutcome | None:
    """Outcome of a report the engine does not aggregate: a `run` error code, or `N/A` (`platform: no-ui`)."""
    code = raw.get("reasonCode")
    if code and reason(code).level is Level.RUN:
        status, run_code = decide_run([code])
        return RunOutcome(status, run_code, [code])
    if raw.get("status") == Status.NA.value:
        return RunOutcome(Status.NA, None, [])
    return None


def file_outcomes(raw: dict[str, Any]) -> list[FileOutcome]:
    """Files the scan checked (Story 6.3: with their `file` codes), files not run and files no Source adapter reads."""
    return file_results.file_outcomes(raw, tuple(SOURCE_ADAPTERS))


def check_outcomes(raw: dict[str, Any], files: Collection[str] | None = None, *,
                   app_scope: str | None = None) -> list[CheckOutcome]:
    """Story 6.1 (AD-10): the Checks that did not run (`RULE_NOT_IN_RUNTIME`); Story 6.4: plus each Check not run on
    a file with unresolved Tailwind classes (`TAILWIND_CLASS_UNRESOLVED`; only the files of `files` when given).
    A6-T1: with `app_scope`, the contrast outcomes are that App scope's own (None: the run's, every App scope)."""
    return ([CheckOutcome(c["checkId"], ran=False, reason_code=c["reasonCode"]) for c in raw.get(CHECKS_NOT_RUN, [])]
            + unresolved_check_outcomes(raw, files) + token_contrast_outcomes(raw, app_scope)  # Story 7.3a
            + use_contrast_outcomes(raw, app_scope))  # Story 7.3b


def run_gaps(raw: dict[str, Any]) -> list[GapInput]:
    """Conformance gaps of a scan report, by App scope (AD-5): `EXCEPTIONS_ACTIVE` per App scope (Story 6.9: count =
    places accepted there, at least 1 per App scope with a live entry matching its files, matched or not, in every
    scope; detail = entry IDs; App scope None counts for every App scope), `CHECKS_DISABLED` per selected App scope
    (Story 5.5), and the shared `EXTERNAL_CONFIG` and `SCOPE_EXCLUDED` (Story 3.5: `partial-scope` of a narrow run);
    Story 7.5a: `BASELINE_NOT_EMPTY` per App scope with Baseline entries, shared entries for every App scope."""
    gaps = [GapInput(EXCEPTIONS_ACTIVE, g["count"], g["detail"], app_scope=g["appScope"])
            for g in raw.get(EXCEPTION_GAPS, [])]
    if raw.get(EXTERNAL_CONFIG):
        gaps.append(GapInput(EXTERNAL_CONFIG_GAP, _ONE_SOURCE, raw[EXTERNAL_CONFIG]))  # Story 5.7: detail = path used
    gaps.extend(disabled_gaps(raw))  # Story 5.5: `CHECKS_DISABLED` per selected App scope disabling a Check
    gaps.extend(_scope_excluded(raw))
    gaps.extend(bridge_gaps(raw))  # Story 7.1a: TOKEN_BRIDGE_UNAPPROVED, TOKEN_BRIDGE_ACTIVE per App scope using it
    gaps.extend(GapInput(BASELINE_NOT_EMPTY, g["count"], app_scope=g["appScope"])  # Story 7.5a: no `detail`
                for g in raw.get(BASELINE_GAPS, []))
    return gaps


def engine_outcome(raw: dict[str, Any], issue_count: int) -> RunOutcome:
    """Engine aggregation of a scan report over the App scopes the run selected (Story 5.4), the shared gaps and
    (Story 6.1) the Checks that did not run."""
    return aggregate_run(files=file_outcomes(raw), checks=check_outcomes(raw), issue_count=issue_count,
                         gaps=run_gaps(raw), selected_app_scopes=raw.get(SELECTED_APP_SCOPES),
                         run_codes=[EXCEPTION_EXPIRED] if raw.get(EXPIRED_EXCEPTIONS) else [])  # Story 6.9


def _scope_excluded(raw: dict[str, Any]) -> list[GapInput]:
    """One shared `SCOPE_EXCLUDED` item (AD-5): File UI the repo's declarations leave out on the whole project (every
    run, `--app-scope` included) plus, for a narrow run, File UI of the selected App scopes not in the Scope file
    (disjoint sets, so the sum is the union); at least 1 when there is a source. Story 5.4: an App scope declared
    `inScope: false` is always the source `out-of-scope-app`, even without File UI."""
    sources = {code: n for code, n in (raw.get(EXCLUDED_UI) or {}).items() if n}
    count = sum(sources.values())
    if raw.get(OUT_OF_SCOPE_APP_SCOPES):
        sources.setdefault(OUT_OF_SCOPE_APP, 0)
    narrow = raw.get(NARROW_FIELDS) or {}
    if narrow.get(UNCOVERED_UI) is not None:
        sources[PARTIAL_SCOPE] = narrow[UNCOVERED_UI]
        count += narrow[UNCOVERED_UI]
    if not sources:
        return []
    return [GapInput(SCOPE_EXCLUDED, max(MIN_GAP_COUNT, count), ",".join(sorted(sources)),
                     holds_every_change=bool(narrow.get(ONLY_UNREAD)))]


def uncovered_ui_file_count(raw: dict[str, Any]) -> int | None:
    """Envelope `uncoveredUiFileCount` (AD-5, AD-9): the `count` of `SCOPE_EXCLUDED`, 0 without the gap; None when
    the run stopped before the File UI of the project were selected."""
    if EXCLUDED_UI not in raw:
        return None
    return sum(g.count for g in _scope_excluded(raw))


def run_outcome(raw: dict[str, Any], issue_count: int) -> RunOutcome:
    return decided_outcome(raw) or engine_outcome(raw, issue_count)


def result_fields(outcome: RunOutcome) -> dict[str, Any]:
    """The result-model fields added after the alpha.1 ones (Story 3.4b)."""
    return {REASON_CODES_FIELD: list(outcome.reason_codes), CONFORMANCE_GAPS_FIELD: list(outcome.conformance_gaps)}


def _error_outcome(code: str, release: bool) -> tuple[RunOutcome, int]:
    status, run_code = decide_run([code])
    outcome = RunOutcome(status, run_code, [code])
    return outcome, exit_code(status, code, release)


def run_error_envelope(code: str, message: str, *, scope: str, release: bool,
                       fields: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], int]:
    """Envelope of a run stopped before the check by a `run` Reason code (fields of the alpha.1 MISSING_CONFIG one);
    `fields`: the error's added Envelope fields (Story 5.1: `configPaths` of `CONFIG_INVALID`), after the others."""
    outcome, ec = _error_outcome(code, release)
    return ({"runId": new_run_id(), "mode": "consumer", "scope": scope, "status": outcome.status.value,
             "reasonCode": code, "error": message, "exitCode": ec, "timestamp": now_utc(), **result_fields(outcome),
             **(fields or {})}, ec)


def scope_error_envelope(code: str, message: str, *, scope: str, release: bool) -> tuple[dict[str, Any], int]:
    """Envelope of a refused `--release` run (fields of the alpha.1 INVALID_SCOPE one)."""
    outcome, ec = _error_outcome(code, release)
    return ({"runId": new_run_id(), "status": outcome.status.value, "reasonCode": code, "error": message,
             "scope": scope, "release": release, "exitCode": ec, "timestamp": now_utc(), **result_fields(outcome)}, ec)
