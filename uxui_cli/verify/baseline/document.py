"""The Baseline file: entries, their order and their bytes (Story 7.4; FR-52; AD-12, AD-22).

An entry keeps every input of the one Issue fingerprint function (`fingerprint.issue_fingerprint`: Rule ID, Check ID,
`file`, `snippet`, occurrence), the formula version (`FINGERPRINT_KEY`) and the fingerprint itself; the file holds no
run time, so the same Issues always give the same bytes (spine JSON convention: `kernel.dump_json`). Only an Issue with
a `file` can be recorded: the run-level Issues (`EXCEPTION_EXPIRED`, the strict-tier Issue) have none, so they never
enter a Baseline and no entry can match them.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from ...kernel import dump_json
from ..fingerprint import (CHECK_ID_FIELD, FINGERPRINT_FIELD, FINGERPRINT_KEY, FIRST_OCCURRENCE, SNIPPET_FIELD,
                           issue_fingerprint, posix_nfc_path)

BASELINE_SCHEMA_VERSION = 1
BASELINE_SCHEMA_NAME = "baseline.schema.json"
ENTRIES_FIELD = "entries"
RULE_ID_FIELD = "ruleId"
FILE_FIELD = "file"
OCCURRENCE_FIELD = "occurrence"
FORMULA_FIELD = "formula"


@dataclass(frozen=True, order=True)
class BaselineEntry:
    """One recorded Issue. Field order is the sort order of the file (path first)."""

    file: str
    rule_id: str
    check_id: str
    snippet: str
    occurrence: int
    fingerprint: str
    formula: str = FINGERPRINT_KEY

    def computed(self) -> str:
        """The fingerprint recomputed from the stored inputs (Story 7.5a compares it with `fingerprint`)."""
        return issue_fingerprint(self.rule_id, self.check_id, self.file, self.snippet, self.occurrence)

    def as_json(self) -> dict[str, Any]:
        return {RULE_ID_FIELD: self.rule_id, CHECK_ID_FIELD: self.check_id, FILE_FIELD: self.file,
                SNIPPET_FIELD: self.snippet, OCCURRENCE_FIELD: self.occurrence, FORMULA_FIELD: self.formula,
                FINGERPRINT_FIELD: self.fingerprint}


def recordable(issue: Mapping[str, Any]) -> bool:
    """An Issue a Baseline may hold: one with a file (never a run-level Issue)."""
    return bool(issue.get(FILE_FIELD))


def occurrence_of(issue: Mapping[str, Any], limit: int) -> int | None:
    """The occurrence number the scan gave `issue` (fingerprints are taken per file before exceptions drop Issues, so
    it is found from the fingerprint, never recounted): the first n in 1..`limit` whose fingerprint matches."""
    key = (issue[RULE_ID_FIELD], issue[CHECK_ID_FIELD], issue[FILE_FIELD], issue[SNIPPET_FIELD])
    for n in range(FIRST_OCCURRENCE, limit + 1):
        if issue_fingerprint(*key, n) == issue[FINGERPRINT_FIELD]:
            return n
    return None


def entries_of(issues: Iterable[Mapping[str, Any]], limit: int) -> list[BaselineEntry]:
    """Entries of the recordable `issues`, sorted. `limit`: the highest occurrence searched (the number of Issues
    and accepted places of the run bounds every occurrence). An Issue whose fingerprint no occurrence gives is a defect."""
    out: set[BaselineEntry] = set()
    for issue in issues:
        if not recordable(issue):
            continue
        n = occurrence_of(issue, limit)
        if n is None:
            raise ValueError(f"No occurrence gives the fingerprint of an Issue in {issue[FILE_FIELD]}")
        out.add(BaselineEntry(file=posix_nfc_path(issue[FILE_FIELD]), rule_id=issue[RULE_ID_FIELD],
                              check_id=issue[CHECK_ID_FIELD], snippet=issue[SNIPPET_FIELD], occurrence=n,
                              fingerprint=issue[FINGERPRINT_FIELD]))
    return sorted(out)


def baseline_text(entries: Iterable[BaselineEntry]) -> str:
    """Bytes (as text) of the Baseline file holding `entries`, in sorted order."""
    return dump_json({"schemaVersion": BASELINE_SCHEMA_VERSION, ENTRIES_FIELD: [e.as_json() for e in sorted(entries)]})
