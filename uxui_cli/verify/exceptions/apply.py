"""Applying the live exception register to the raw Issues of one file, and what the run reports (Story 6.9; FR-25;
AD-5, AD-10).

Order (AD-10): raw Issues -> live exceptions (here, per file, before the Scope filter and any Baseline) -> Baseline.
An accepted Issue leaves `issues` for `acceptedRisks` with its `exceptionId`, as in alpha.1. Every live entry
matching a file in the check set of an App scope is the gap `EXCEPTIONS_ACTIVE` of that App scope, whatever the Scope
file: `count` = places accepted there (at least 1), `detail` = the entry IDs sorted, comma, no space. An expired entry
is one run-level Issue (`EXCEPTION_EXPIRED`, no file, so no Scope filter drops it).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from ...config import path_matches
from ..checks import LITERAL_FIELD
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..file_kinds import CSS_EXT
from .register import EXCEPTION_EXPIRED, ExceptionEntry, Register

EXCEPTION_ID_FIELD = "exceptionId"
# The alpha.1 form accepts raw-length Issues only (alpha.1 `tools/lint_consumer.py`, message kept verbatim).
LEGACY_MESSAGE_PREFIX = "Raw design length"
EXPIRED_MESSAGE = "Expired exception {id} (expires {expires}); renew it after review or fix the Issues it accepted"
EXPIRED_SNIPPET = "exception: {id}"
GAP_DETAIL_SEPARATOR = ","
# Report keys: `EXCEPTIONS_ACTIVE` per App scope ({appScope, count, detail}), places accepted per entry (Envelope
# `exceptionsApplied`) and IDs of the expired entries (run code `EXCEPTION_EXPIRED`).
EXCEPTION_GAPS = "exceptionGaps"
EXCEPTIONS_APPLIED = "exceptionsApplied"
EXPIRED_EXCEPTIONS = "expiredExceptions"
UNUSED_EXCEPTIONS = "unusedExceptions"
MISSING_TICKET_EXCEPTIONS = "missingTicketExceptions"


def _matches(entry: ExceptionEntry, issue: Mapping[str, Any], rel: str, suffix: str) -> bool:
    if entry.legacy:
        return (suffix == CSS_EXT and entry.file == rel and entry.prop == issue.get("property")
                and entry.legacy_value == issue.get("value")
                and str(issue.get("message", "")).startswith(LEGACY_MESSAGE_PREFIX))
    return (issue.get(CHECK_ID_FIELD) == entry.check_id and issue.get("ruleId") == entry.rule_id
            and entry.glob is not None and path_matches(rel, entry.glob)
            and (entry.values is None or issue.get(LITERAL_FIELD) in entry.values))


def apply_exceptions(issues: Iterable[dict[str, Any]], live: Sequence[ExceptionEntry], rel: str,
                     suffix: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(Issues left, accepted Issues with `exceptionId`) of one file; the first matching entry in register order."""
    kept: list[dict[str, Any]] = []
    accepted: list[dict[str, Any]] = []
    for issue in issues:
        entry = next((e for e in live if _matches(e, issue, rel, suffix)), None)
        if entry is None:
            kept.append(issue)
        else:
            accepted.append({**issue, EXCEPTION_ID_FIELD: entry.id})
    return kept, accepted


def expired_issues(register: Register, check_rules: Mapping[str, Sequence[str]]) -> list[dict[str, Any]]:
    """One run-level Issue per expired entry (fingerprinted by the caller), naming the entry."""
    def check_of(entry: ExceptionEntry) -> str:
        return entry.check_id or next(c for c, rules in check_rules.items() if entry.rule_id in rules)
    out: list[dict[str, Any]] = []
    for e in register.expired:
        # A run-level Issue has no Source fact: its fact is the register entry (like the strict-tier Issue's config).
        expired_snippet = EXPIRED_SNIPPET.format(id=e.id)
        out.append({"ruleId": e.rule_id, "message": EXPIRED_MESSAGE.format(id=e.id, expires=e.expires.isoformat()),
                    CHECK_ID_FIELD: check_of(e), SNIPPET_FIELD: expired_snippet, EXCEPTION_ID_FIELD: e.id,
                    "reasonCode": EXCEPTION_EXPIRED})
    return out


def _entry_files(entry: ExceptionEntry, files: Sequence[str]) -> list[str]:
    if entry.legacy:
        return [entry.file] if entry.file is not None else []
    return [f for f in files if entry.glob is not None and path_matches(f, entry.glob)]


def exception_report(register: Register, accepted: Sequence[Mapping[str, Any]], files: Sequence[str],
                     scope_of: Callable[[str], str | None], *, full_scope: bool = True) -> dict[str, Any]:
    """Report keys of the register: gaps by App scope (None: no App scope in scope reads the file, or the entry
    matches no file; counts for every one), places accepted per live entry (sorted by ID), expired entry IDs,
    unused live entry IDs (full-scope runs only), and live entries missing an EXC-002 `ticket`.
    `files`: every File UI and scanned file of the project (`scope_of` gives the App scope reading each)."""
    ids: dict[str | None, set[str]] = {}
    places: dict[str | None, int] = {}
    for entry in register.live:
        matched = _entry_files(entry, files)
        for f in matched or [None]:  # review C-1: a live entry matching no file still counts, for every App scope
            ids.setdefault(scope_of(f) if f is not None else None, set()).add(entry.id)
    for a in accepted:
        owner = scope_of(str(a.get("file", "")))
        ids.setdefault(owner, set()).add(str(a[EXCEPTION_ID_FIELD]))
        places[owner] = places.get(owner, 0) + 1
    gaps = [{"appScope": owner, "count": max(places.get(owner, 0), 1), "detail": GAP_DETAIL_SEPARATOR.join(sorted(v))}
            for owner, v in ids.items()]
    used = [str(a[EXCEPTION_ID_FIELD]) for a in accepted]
    applied = [{"id": e.id, "count": used.count(e.id)} for e in sorted(register.live, key=lambda e: e.id)]
    return {EXCEPTION_GAPS: gaps,
            EXCEPTIONS_APPLIED: applied,
            EXPIRED_EXCEPTIONS: sorted(e.id for e in register.expired),
            UNUSED_EXCEPTIONS: [row["id"] for row in applied if row["count"] == 0] if full_scope else [],
            MISSING_TICKET_EXCEPTIONS: sorted(e.id for e in register.live if not e.ticket)}
