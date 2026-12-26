"""What a verify run did, as Envelope fields (Story 3.6, FR-12; AD-5, AD-10).

Added after every earlier field of the Envelope, in this order: `filesByAdapter`, `checksRun`, `checksDisabled`,
`checksNotApplicable`, `baselinedIssueCount`, `bridgedTokenUsageCount`, `rulesNotStaticallyChecked`; Story 7.3a adds
`contrastPairsEvaluated`, `contrastPairsNotEvaluated`, `contrastIssueCount`, `tokenContrast`. A consumer Envelope
always has all of them; a run stopped before the scan has empty lists, zero counts and
`rulesNotStaticallyChecked` null (the Runtime's Rule index was not read). None of them changes the status:
`PASS` says nothing about Rules without a `static` Check, whose number is `rulesNotStaticallyChecked`.

Story 7.6a: `measurement_fields` — how the run measured itself, after `svgAssetCount` and before the config fields:
`cache` (`{state: off|cold|partial|warm, hits, misses}`, `cache.tally`; null when the run stopped before its files
were analysed), `contrastPairsByTheme` (`[{appScope, theme, contrastPairsEvaluated, contrastPairsNotEvaluated}]`,
summed: the run's two pair counts) and `fileReasonCodeSources` (`{code: {files, bySource}}`, `file_code_sources`).
A6-T1 adds `contrastDiagnostics` (`contrast_diagnostics`), then `browserChecks`: the Rules a source file cannot show and
only a browser measures, always `NOT_RUN` here (verify starts no browser).
None of them changes `status`, `reasonCode(s)` or `conformanceGaps`.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

from ..frameworkdata import RULE_INDEX_FILE, OpenedRuntime
from ..kernel import InvalidError, Status
from .baseline import BASELINED_ISSUES
from .checks import checks_run, files_by_adapter, rules_not_statically_checked
from .disabled_checks import CHECKS_RAN, checks_disabled_field
from .token_bridge_run import TOKEN_BRIDGE_IN_USE, bridged_token_usage_count
from .cache import CACHE_FIELD
from .code_sources import FILE_CODE_SOURCES
from .contrast_diagnostics import CONTRAST_DIAGNOSTICS_FIELD
from .consistency_signals import CONSISTENCY_SIGNALS_FIELD, empty_consistency_signals
from .exceptions import MISSING_TICKET_EXCEPTIONS, UNUSED_EXCEPTIONS
from .token_contrast import (PAIRS_BY_THEME, checks_run_field, contrast_diagnostics_field, contrast_fields,
                             not_applicable_field)
from .use_contrast import class_contrast_field

RULES_NOT_STATICALLY_CHECKED_FIELD = "rulesNotStaticallyChecked"
MISSING_RULE_INDEX = "MISSING_RULE_INDEX"


def runtime_rule_count(runtime: OpenedRuntime) -> int:
    """`rulesNotStaticallyChecked` of the verified Runtime; MISSING_RULE_INDEX when it has no Rule index."""
    if not runtime.has(RULE_INDEX_FILE):
        raise InvalidError(f"Missing {RULE_INDEX_FILE} in the Runtime", reason_code=MISSING_RULE_INDEX)
    return rules_not_statically_checked(runtime.read_json(RULE_INDEX_FILE))


def description_fields(checked_files: list[str] | None, rules_unchecked: int | None,
                       raw: Mapping[str, Any] | None = None, checks_not_run: Collection[str] = ()) -> dict[str, Any]:
    """The Story 3.6 and 7.3a fields. `checked_files`: files the scan checked (None: the scan did not run). `raw`: the
    scan report; Story 5.5: `checksRun` leaves out a Check disabled on every file of its Source adapter
    (`checksRan` of the report) and `checksDisabled` lists the Checks the selected App scopes disable by config.
    `checks_not_run`: IDs of Checks that did not run (Story 6.1, `RULE_NOT_IN_RUNTIME`), never in `checksRun`."""
    by_adapter = files_by_adapter(checked_files or [])
    report = raw or {}
    return {
        "filesByAdapter": by_adapter,
        "checksRun": checks_run_field(report, [c for c in report[CHECKS_RAN] if c not in checks_not_run]
                                      if CHECKS_RAN in report else checks_run(by_adapter, checks_not_run)),
        # Story 5.5: config-disabled Checks only, never because of a Profile (AD-9). Story 7.3a: `token-contrast`
        # when no selected App scope uses the Token bridge (`token-bridge-not-in-use`).
        "checksDisabled": checks_disabled_field(report),
        "checksNotApplicable": not_applicable_field(report),
        # Story 7.5a: Issues of this run the Baseline filtered (0 without a Baseline).
        "baselinedIssueCount": len(report.get(BASELINED_ISSUES) or []),
        # Story 7.1a (AD-14): bridged token uses in the checked files (0 without a Token bridge in use).
        "bridgedTokenUsageCount": bridged_token_usage_count(report),
        RULES_NOT_STATICALLY_CHECKED_FIELD: rules_unchecked,
        TOKEN_BRIDGE_IN_USE: list(report.get(TOKEN_BRIDGE_IN_USE) or []),  # Story 7.1a: selected App scopes using it
        **contrast_fields(report),  # Story 7.3a: pair counts, contrast Issue count, per App scope detail
        **class_contrast_field(report),  # Story 7.3b: places of the per-use contrast Checks not evaluated
    }


BROWSER_CHECKS = "browserChecks"
# Header rows, touch areas, input text size, covered buttons, virtual keyboard, reflow: `testing/phone-probe.md` measures them. Heights in a
# row, roles of buttons, room for the open object: `testing/density-probe.md`. ENT-005 is left out: it is of one Profile.
BROWSER_RULE_IDS = ("RSP-003", "A11Y-003", "A11Y-004", "CMP-007", "CMP-009", "RSP-012", "RSP-006", "RSP-007")


def browser_checks_field() -> list[dict[str, str]]:
    return [{"ruleId": rule, "status": Status.NOT_RUN.value} for rule in BROWSER_RULE_IDS]


def measurement_fields(raw: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Story 7.6a + observational consistency/exception fields, in Envelope order."""
    report = raw or {}
    return {CACHE_FIELD: report.get(CACHE_FIELD), PAIRS_BY_THEME: list(report.get(PAIRS_BY_THEME) or []),
            FILE_CODE_SOURCES: dict(report.get(FILE_CODE_SOURCES) or {}),
            CONSISTENCY_SIGNALS_FIELD: dict(report.get(CONSISTENCY_SIGNALS_FIELD) or empty_consistency_signals()),
            UNUSED_EXCEPTIONS: list(report.get(UNUSED_EXCEPTIONS) or []),
            MISSING_TICKET_EXCEPTIONS: list(report.get(MISSING_TICKET_EXCEPTIONS) or []),
            CONTRAST_DIAGNOSTICS_FIELD: contrast_diagnostics_field(report),  # A6-T1: where, why, which App scope
            BROWSER_CHECKS: browser_checks_field()}
