"""Files a verify run checked only in part or not at all because of their Source adapter (Story 6.3; AD-5, AD-11).

A JS/TS file whose facts carry a `recovered-parse-error` diagnostic is `PARSE_ERROR_RECOVERED`; one with at least one
`unanalyzed-expression` is `CLASS_EXPRESSION_UNANALYZED` (file status `PARTIAL` for both); a file whose parser cannot
be loaded is `ADAPTER_DEPENDENCY_MISSING` (file status `NOT_RUN`). The scan lists them (`partialFiles`,
`notRunFiles`) and counts them (`partiallyCheckedFiles`, `unanalyzedClassExpressions`); `file_outcomes` hands every
checked file with its codes to the engine, so such a run is never `PASS`.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import PurePosixPath
from typing import Any, Protocol

from ..kernel import ReasonCode, Status
from .engine import FileOutcome
from .facts import RECOVERED_PARSE_ERROR, UNANALYZED_EXPRESSION, SourceFacts
from .unread_markup import NOT_READ, not_read_messages

PARTIAL_FILES = "partialFiles"
NOT_RUN_FILES = "notRunFiles"
PARTIALLY_CHECKED_FILES = "partiallyCheckedFiles"
UNANALYZED_CLASS_EXPRESSIONS = "unanalyzedClassExpressions"
# Feedback on alpha.10, point 14: where the unread expressions of a `partialFiles` item are. A file with more lines than
# the cap is not one a reader goes through line by line; `unanalyzedClassExpressions` has the full count.
LINES = "lines"
MAX_PARTIAL_LINES = 50
# Story 6.9b: scan report key (never in the Envelope) of the Scope files of a narrow run only the sweep read.
SWEPT_ONLY_FILES = "sweptOnlyFiles"
# In this order: the first code of a file is its `reasonCode`.
_CODE_BY_DIAGNOSTIC = ((RECOVERED_PARSE_ERROR, ReasonCode.PARSE_ERROR_RECOVERED.code),
                       (UNANALYZED_EXPRESSION, ReasonCode.CLASS_EXPRESSION_UNANALYZED.code))


def partial_entry(rel: str, source: SourceFacts) -> dict[str, Any] | None:
    """`partialFiles` item of one checked file, None when it was fully checked."""
    codes = [code for kind, code in _CODE_BY_DIAGNOSTIC if source.diagnostics_of(kind)]
    if not codes:
        return None
    named = not_read_messages(source.diagnostics)
    return {"file": rel, "status": Status.PARTIAL.value, "reasonCode": codes[0], "reasonCodes": codes,
            UNANALYZED_CLASS_EXPRESSIONS: len(source.diagnostics_of(UNANALYZED_EXPRESSION)),
            LINES: partial_lines(d.line for d in source.diagnostics_of(UNANALYZED_EXPRESSION)),
            **({NOT_READ: named} if named else {})}


def partial_lines(lines: Iterable[int]) -> list[int]:
    """The lines a file was not read at: each once, in order, at most `MAX_PARTIAL_LINES`."""
    return sorted(set(lines))[:MAX_PARTIAL_LINES]


def not_run_entry(rel: str) -> dict[str, Any]:
    """`notRunFiles` item of a file whose Source adapter's parser could not be loaded."""
    return {"file": rel, "status": Status.NOT_RUN.value, "reasonCode": ReasonCode.ADAPTER_DEPENDENCY_MISSING.code}


class _Work(Protocol):
    rel: str
    refused: bool


def refused_entries(refused: Iterable[str], works: Iterable[_Work]) -> list[dict[str, Any]]:
    """Story 6.9b: `notRunFiles` items of the files refused before any reader (`SweepRun.refused`: symlink, outside,
    not regular, too large, a name or content that is not UTF-8) or by one (`source_limits`: nested too deeply)."""
    return [{"file": rel, "status": Status.NOT_RUN.value, "reasonCode": ReasonCode.SOURCE_FILE_REFUSED.code}
            for rel in sorted({*refused, *(w.rel for w in works if w.refused)})]


def file_result_fields(partial: Sequence[dict[str, Any]], not_run: Sequence[dict[str, Any]],
                       swept_only: Sequence[str] = ()) -> dict[str, Any]:
    """The scan report fields (copied into the Envelope by `run`, `sweptOnlyFiles` excepted)."""
    return {PARTIALLY_CHECKED_FILES: len(partial),
            UNANALYZED_CLASS_EXPRESSIONS: sum(p[UNANALYZED_CLASS_EXPRESSIONS] for p in partial),
            PARTIAL_FILES: list(partial), NOT_RUN_FILES: list(not_run), SWEPT_ONLY_FILES: list(swept_only)}


def envelope_file_fields(raw: dict[str, Any]) -> dict[str, Any]:
    """The four fields in every scan Envelope (zero and empty for a run that stopped before the scan)."""
    return {PARTIALLY_CHECKED_FILES: raw.get(PARTIALLY_CHECKED_FILES, 0),
            UNANALYZED_CLASS_EXPRESSIONS: raw.get(UNANALYZED_CLASS_EXPRESSIONS, 0),
            PARTIAL_FILES: raw.get(PARTIAL_FILES, []), NOT_RUN_FILES: raw.get(NOT_RUN_FILES, [])}


def put_file_fields_last(envelope: dict[str, Any]) -> None:
    """Story 6.3 adds its four fields after every earlier field, `runtimeTrust` included (AD-5: only adds)."""
    fields = envelope_file_fields(envelope)
    for key in fields:
        envelope.pop(key, None)
    envelope.update(fields)


def file_outcomes(raw: dict[str, Any], adapter_suffixes: Sequence[str]) -> list[FileOutcome]:
    """Engine input: every checked file (suffix in `adapter_suffixes`) with its `file` codes, every file not run
    (`ADAPTER_DEPENDENCY_MISSING`) and every unsupported file."""
    partial = {p["file"]: p["reasonCodes"] for p in raw.get(PARTIAL_FILES, [])}
    files = [FileOutcome(rel, checked=True, reason_code=partial[rel][0] if rel in partial else None,
                         more_reason_codes=tuple(partial[rel][1:]) if rel in partial else ())
             for rel in raw.get("files", []) if PurePosixPath(rel).suffix.lower() in adapter_suffixes]
    # Story 6.9b: a file only `raw-literal-sweep` read in part is a checked file with its codes (never `PASS`).
    listed = {f.path for f in files} | {u["file"] for u in raw.get("unsupportedFiles", [])}
    files += [FileOutcome(rel, checked=True, reason_code=codes[0], more_reason_codes=tuple(codes[1:]))
              for rel, codes in partial.items() if rel not in listed]
    listed |= set(partial)
    files += [FileOutcome(rel, checked=True) for rel in raw.get(SWEPT_ONLY_FILES, []) if rel not in listed]
    files += [FileOutcome(n["file"], checked=False, reason_code=n["reasonCode"]) for n in raw.get(NOT_RUN_FILES, [])]
    files += [FileOutcome(u["file"], checked=False, reason_code=u["reasonCode"]) for u in raw.get("unsupportedFiles", [])]
    return files
