"""A verify Envelope in a few KB: what decided the run, how much there is of everything, the first Issues (alpha.13). Pure.

`uxui verify --format summary` and MCP `uxui_verify` give it. It decides nothing: `status`, codes and exit code are the
Envelope's own. Every list is short and what was left out is counted in `cut`, under the name of the list to ask for
(`envelope_pages.LIST_PARTS`), so a short answer is never mistaken for a clean one. The Envelope of `--package` is returned whole:
it is the result of the Framework's own checks and holds no list of files.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

from ..kernel import dump_json
from .consistency_signals import CONSISTENCY_SIGNALS_FIELD
from .outcome import PACKAGE_ENVELOPE_MODE
from .release_blockers import RELEASE_BLOCKERS_FIELD
from .unread_markup import NOT_READ

# The size a summary keeps for any project: an agent can read it whole beside its own work.
SUMMARY_MAX_BYTES = 12_000
FIRST_ISSUES = 20
MAX_GROUPS = 10  # folders, codes, App scopes, gaps, warnings: the largest ones; the rest is counted
MAX_TEXT = 200  # characters of a message; the page of the list has it whole
CUT = "cut"
_KEPT = ("mode", "status", "reasonCode", "reasonCodes", "exitCode", "error", "scope", "release", "certifiesFullRepo", "appScope",
         "base", "changedFilesOutsideAppScope", "uncoveredUiFileCount", "baselinedIssueCount", "invalidException", "configPaths",
         "projectRoot", "runtimeVersion", "runtimeTrust")
_ISSUE_KEYS = ("ruleId", "checkId", "file", "line", "message", "value")
_ELLIPSIS = "..."


def _short(value: Any) -> Any:
    if isinstance(value, str) and len(value) > MAX_TEXT:
        return value[:MAX_TEXT - len(_ELLIPSIS)] + _ELLIPSIS
    if isinstance(value, Mapping):
        return {k: _short(v) for k, v in value.items()}
    return [_short(v) for v in value[:MAX_GROUPS]] if isinstance(value, list) else value


def _largest(names: Iterable[str]) -> tuple[dict[str, int], int]:
    """The `MAX_GROUPS` most frequent names with their counts, and how many names were left out."""
    counts = sorted(Counter(names).items(), key=lambda item: (-item[1], item[0]))
    return dict(counts[:MAX_GROUPS]), max(0, len(counts) - MAX_GROUPS)


def _folder(entry: Mapping[str, Any]) -> str:
    return str(PurePosixPath(entry["file"]).parent) if entry.get("file") else "-"


def _files(entries: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    codes = [str(c) for e in entries for c in (e.get("reasonCodes") or [e.get("reasonCode")])]
    named, _ = _largest(what for e in entries for what in e.get(NOT_READ, ()))
    suffixes, _ = _largest(PurePosixPath(str(e.get("file"))).suffix.lower() for e in entries)
    return {"total": len(entries), "byReason": _largest(codes)[0], "bySuffix": suffixes, **({NOT_READ: named} if named else {})}


def _app_scopes(envelope: Mapping[str, Any]) -> dict[str, Any]:
    scopes = envelope.get("appScopes") or {}
    return {name: {"status": s.get("status"), "issues": len(s.get("issues") or ())}
            for name, s in list(scopes.items())[:MAX_GROUPS] if isinstance(s, Mapping)}


def _within_budget(out: dict[str, Any], issues: int) -> dict[str, Any]:
    """Long paths can still make it large: the last Issues go first, then the folders."""
    while len(dump_json(out).encode()) > SUMMARY_MAX_BYTES and out["issues"]:
        out["issues"].pop()
        out[CUT]["issues"] = issues - len(out["issues"])
    if len(dump_json(out).encode()) > SUMMARY_MAX_BYTES and out["issuesByFolder"]:
        out[CUT]["issueFolders"] = out[CUT].get("issueFolders", 0) + len(out["issuesByFolder"])
        out["issuesByFolder"] = {}
    return out


def envelope_summary(envelope: dict[str, Any]) -> dict[str, Any]:
    if envelope.get("mode") == PACKAGE_ENVELOPE_MODE:
        return envelope
    issues = envelope.get("issues") or []
    folders, more_folders = _largest(map(_folder, issues))
    signals = {name: len(places) for name, places in (envelope.get(CONSISTENCY_SIGNALS_FIELD) or {}).items() if places}
    lists = {key: envelope.get(key) or [] for key in ("conformanceGaps", "warnings", RELEASE_BLOCKERS_FIELD)}
    cut = {"issues": len(issues) - FIRST_ISSUES, "issueFolders": more_folders,
           "appScopes": len(envelope.get("appScopes") or {}) - MAX_GROUPS,
           **{key: len(envelope.get(key) or []) for key in ("partialFiles", "unsupportedFiles", "notRunFiles")},
           CONSISTENCY_SIGNALS_FIELD: sum(signals.values()),
           **{key: len(entries) - MAX_GROUPS for key, entries in lists.items()}}
    out = {**{key: _short(envelope[key]) for key in _KEPT if key in envelope},
           **{key: _short(entries) for key, entries in lists.items() if entries or key != RELEASE_BLOCKERS_FIELD},
           "appScopes": _app_scopes(envelope), "checkedFileCount": len(envelope.get("checkedFiles") or []),
           "issueCount": len(issues), "issuesByCheck": dict(sorted(Counter(str(i.get("checkId")) for i in issues).items())),
           "issuesByFolder": folders,
           "issues": [{k: _short(i[k]) for k in _ISSUE_KEYS if i.get(k) is not None} for i in issues[:FIRST_ISSUES]],
           **{key: _files(envelope.get(key) or []) for key in ("partialFiles", "unsupportedFiles", "notRunFiles")},
           "notes": signals, CUT: {name: n for name, n in cut.items() if n > 0}}
    return _within_budget(out, len(issues))
