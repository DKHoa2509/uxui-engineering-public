"""SARIF 2.1.0 of a verify Envelope (Story 3.7; FR-12, AD-5, AD-12): what `uxui verify --format sarif` prints.

A pure conversion of the Envelope the engine already decided: nothing here decides a status. AD-5: «0 results» is never
`PASS` by itself, so `runs[0].invocations[0].properties` carries the run's `status`, `reasonCode` and `conformanceGaps`
exactly as in the Envelope, and every file not or only partly checked is a tool execution notification with its
path and Reason code. AD-12: each result carries the Issue's `fingerprint` under the versioned key
`uxuiFingerprint/v1` in `partialFingerprints`; no line number is part of it.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

from ..kernel import VERSION, Status
from .fingerprint import CHECK_ID_FIELD, FINGERPRINT_FIELD, FINGERPRINT_KEY, SNIPPET_FIELD

SARIF_VERSION = "2.1.0"
# OASIS SARIF 2.1.0 (errata 01) schema; the test suite keeps a copy (`tests/schemas/`) and never downloads it.
SARIF_SCHEMA_URI = "https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/schemas/sarif-schema-2.1.0.json"
TOOL_NAME = "uxui"
# Base of every artifact URI: the project root (paths in the Envelope are relative to it, POSIX).
PROJECT_ROOT_BASE_ID = "%SRCROOT%"
# tinycss2, html.parser and the JSX adapter count columns in Unicode code points.
COLUMN_KIND = "unicodeCodePoints"
# Every Issue makes the run FAIL.
RESULT_LEVEL = "error"
FILE_NOTIFICATION_LEVEL = "warning"
ERROR_NOTIFICATION_LEVEL = "error"
# Envelope fields copied verbatim into `invocations[0].properties` (AD-5): always these three, plus `reasonCodes`.
RUN_PROPERTY_FIELDS = ("status", "reasonCode", "conformanceGaps")
OPTIONAL_RUN_PROPERTY_FIELDS = ("reasonCodes",)
# Envelope lists of files not or only partly checked: items `{file, reasonCode, ...}` (Story 6.3: `partialFiles`,
# `notRunFiles`; `partiallyCheckedFiles` is their count, AD-11).
FILE_NOTIFICATION_FIELDS = ("unsupportedFiles", "partialFiles", "notRunFiles")
# Statuses of a run whose check executed; `NOT_RUN`, `BLOCKED` and `ERROR` stopped before or instead of checking.
_EXECUTED = frozenset({Status.PASS.value, Status.FAIL.value, Status.NO_NEW_ISSUES.value, Status.PARTIAL.value,
                       Status.NA.value})


def _location(path: str, region: dict[str, Any] | None = None) -> dict[str, Any]:
    physical: dict[str, Any] = {"artifactLocation": {"uri": quote(path, safe="/"), "uriBaseId": PROJECT_ROOT_BASE_ID}}
    if region:
        physical["region"] = region
    return {"physicalLocation": physical}


def _result(issue: Mapping[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {"ruleId": issue["ruleId"], "level": RESULT_LEVEL, "message": {"text": issue["message"]}}
    if issue.get("file"):
        region: dict[str, Any] = {}
        if issue.get("line"):
            region["startLine"] = issue["line"]
            if issue.get("column"):
                region["startColumn"] = issue["column"]
            if issue.get(SNIPPET_FIELD):
                region["snippet"] = {"text": issue[SNIPPET_FIELD]}
        result["locations"] = [_location(issue["file"], region)]
    if issue.get(FINGERPRINT_FIELD):
        result["partialFingerprints"] = {FINGERPRINT_KEY: issue[FINGERPRINT_FIELD]}
    properties = {k: issue[k] for k in (CHECK_ID_FIELD, SNIPPET_FIELD, "appScope") if k in issue}
    if properties:
        result["properties"] = properties
    return result


def _notifications(envelope: Mapping[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if envelope.get("error"):
        note: dict[str, Any] = {"level": ERROR_NOTIFICATION_LEVEL, "message": {"text": str(envelope["error"])}}
        if envelope.get("reasonCode"):
            note["descriptor"] = {"id": envelope["reasonCode"]}
        out.append(note)
    for field in FILE_NOTIFICATION_FIELDS:
        for item in envelope.get(field) or []:
            path, code = item["file"], item["reasonCode"]
            out.append({"level": FILE_NOTIFICATION_LEVEL, "message": {"text": f"{path}: {code}"},
                        "descriptor": {"id": code}, "locations": [_location(path)],
                        "properties": {"file": path, "reasonCode": code, "list": field}})
    return out


def envelope_to_sarif(envelope: Mapping[str, Any], exit_code: int) -> dict[str, Any]:
    """The SARIF 2.1.0 log of one verify Envelope (any status, error Envelopes included)."""
    issues = [i for i in envelope.get("issues") or [] if isinstance(i, Mapping)]
    results = [_result(i) for i in issues]
    rule_ids = sorted({r["ruleId"] for r in results})
    invocation: dict[str, Any] = {
        "executionSuccessful": envelope.get("status") in _EXECUTED,
        "exitCode": exit_code,
        "toolExecutionNotifications": _notifications(envelope),
        "properties": {**{k: envelope.get(k) for k in RUN_PROPERTY_FIELDS},
                       **{k: envelope[k] for k in OPTIONAL_RUN_PROPERTY_FIELDS if k in envelope}},
    }
    run: dict[str, Any] = {
        "tool": {"driver": {"name": TOOL_NAME, "version": VERSION, "rules": [{"id": rid} for rid in rule_ids]}},
        "invocations": [invocation],
        "columnKind": COLUMN_KIND,
        "results": results,
    }
    return {"$schema": SARIF_SCHEMA_URI, "version": SARIF_VERSION, "runs": [run]}
