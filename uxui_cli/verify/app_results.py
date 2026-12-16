"""Result of each selected App scope in the verify Envelope (`appScopes`; Story 5.4; FR-53; AD-5, AD-9).

Each App scope the run selected gets its own result from the same engine function and the same gap rules as the run
(`engine.aggregate_run` with `outcome.run_gaps`, selected App scope = that one): its files, its Issues, its own
`EXCEPTIONS_ACTIVE` units, and every gap no single App scope owns (`EXTERNAL_CONFIG`, `SCOPE_EXCLUDED`, units no App
scope in scope reads). The run status is decided first; an App scope whose own result is `PASS` while the run is not
`PASS` is reported with the run status and `inheritedFromRun: true`, its own Issue list unchanged (empty): no Issue
of another App scope is copied in, nothing is aggregated again from the printed fields. So `appScopes[i].status` is
`PASS` only when the run is `PASS`. A run decided before the engine (an error, `N/A`) has no App scope result.
"""
from __future__ import annotations

from typing import Any

from ..kernel import Status
from .consumer_scan import (APP_SCOPE_FILES, EXCLUDED_FILE_COUNT, EXCLUDED_FILE_COUNTS, OUT_OF_SCOPE_APP_SCOPES,
                            UI_FILES_FOUND)
from .engine import RunOutcome, aggregate_run
from .outcome import check_outcomes, decided_outcome, file_outcomes, run_gaps, uncovered_ui_file_count
from .profile_report import DETECTED_PROFILES_FIELD, PROFILE_DETECTION_FIELD

APP_SCOPE_FIELD = "appScope"
APP_SCOPES_FIELD = "appScopes"
INHERITED_FROM_RUN = "inheritedFromRun"
UNCOVERED_UI_FILE_COUNT_FIELD = "uncoveredUiFileCount"


def app_scope_fields(app_scope: str | None, raw: dict[str, Any], run: RunOutcome | None) -> dict[str, Any]:
    """The Story 5.4 Envelope fields, in this order: `appScope` (the App scope `--app-scope` selected, None for every
    one), `appScopes`, `outOfScopeAppScopes`, `uncoveredUiFileCount` (null when the run stopped before the selection),
    and the report-only `detectedProfiles` / `profileDetection` (App scope -> value); `uiFilesFound` only on the
    `platform: no-ui` refusal. `raw`: the scan report ({} for a run stopped before the scan)."""
    fields: dict[str, Any] = {
        APP_SCOPE_FIELD: app_scope,
        APP_SCOPES_FIELD: app_scope_results(raw, run) if run is not None else {},
        OUT_OF_SCOPE_APP_SCOPES: list(raw.get(OUT_OF_SCOPE_APP_SCOPES) or []),
        UNCOVERED_UI_FILE_COUNT_FIELD: uncovered_ui_file_count(raw),
        DETECTED_PROFILES_FIELD: dict(raw.get(DETECTED_PROFILES_FIELD) or {}),
        PROFILE_DETECTION_FIELD: dict(raw.get(PROFILE_DETECTION_FIELD) or {}),
    }
    if UI_FILES_FOUND in raw:
        fields[UI_FILES_FOUND] = list(raw[UI_FILES_FOUND])
    return fields


def place_app_scope_fields(envelope: dict[str, Any], app_scope: str | None) -> None:
    """Put the Story 5.4 fields last, after `runtimeTrust` (each story appends its fields after every earlier one),
    with their defaults on an Envelope of a run stopped before the scan."""
    found = {k: envelope.pop(k) for k in (*app_scope_fields(app_scope, {}, None), UI_FILES_FOUND) if k in envelope}
    defaults = app_scope_fields(app_scope, {}, None)
    envelope.update({**defaults, **found})


def app_scope_results(raw: dict[str, Any], run: RunOutcome) -> dict[str, dict[str, Any]]:
    """`appScopes`: selected App scope name -> `{status, inheritedFromRun, reasonCode, reasonCodes, checkedFiles,
    unsupportedFiles, issues}` (see the module text)."""
    if decided_outcome(raw) is not None:
        return {}
    files = file_outcomes(raw)
    gaps = run_gaps(raw)
    issues = raw.get("issues", [])
    out: dict[str, dict[str, Any]] = {}
    for name, owned in (raw.get(APP_SCOPE_FILES) or {}).items():
        mine = set(owned)
        own_issues = [i for i in issues if i.get("file") in mine]
        # Story 6.1: a Check not run is not run for every App scope; Story 6.4: one not run on a file, for its own;
        # A6-T1: contrast not evaluated counts where it happened.
        own = aggregate_run(files=[f for f in files if f.path in mine],
                            checks=check_outcomes(raw, mine, app_scope=name),  # A6-T1
                            issue_count=len(own_issues),
                            gaps=gaps, selected_app_scopes=[name])
        inherited = own.status is Status.PASS and run.status is not Status.PASS
        shown = run if inherited else own
        out[name] = {
            "status": shown.status.value,
            INHERITED_FROM_RUN: inherited,
            "reasonCode": shown.reason_code,
            "reasonCodes": list(shown.reason_codes),
            "checkedFiles": [f.path for f in files if f.checked and f.path in mine],
            "unsupportedFiles": [u["file"] for u in raw.get("unsupportedFiles", []) if u["file"] in mine],
            "issues": own_issues,
            EXCLUDED_FILE_COUNT: (raw.get(EXCLUDED_FILE_COUNTS) or {}).get(name, 0),  # Story 6.2
        }
    return out


def place_excluded_file_count(envelope: dict[str, Any]) -> None:
    """Story 6.2 (AD-9): `excludedFileCount` after every earlier field (null when the run stopped before its files
    were selected): File UI left out by `excludeGlobs`/`generatedRoots` and Framework test/story files not read."""
    envelope[EXCLUDED_FILE_COUNT] = envelope.pop(EXCLUDED_FILE_COUNT, None)
