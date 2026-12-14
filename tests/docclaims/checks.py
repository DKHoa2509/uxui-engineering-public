"""Doc status-claim checks of Story 1.10 (FR-58, AD-19; audit DOC-01, DOC-02, DOC-03, DOC-05).

Pure functions over text; every checker returns a list of error strings (empty = clean).
Standard library only.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable

# Status words a disproved claim must not carry (Story 1.10 AC 1).
STATUS_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])(?:MANIFEST_PASS|ADAPTER_GENERATED|ADAPTER_VALIDATED|PASS)(?![A-Za-z0-9])")
# Words that mark a claim as not verified; the Vietnamese text is the label the story names.
UNVERIFIED_LABEL = "chưa xác minh"
# A GitHub Actions run id written as «CI run `<id>`»; run ids have far more than 6 digits.
CI_RUN_RE = re.compile(r"CI run `\d{6,}`")
# A reproduce command: a backticked span holding a program and at least one argument.
COMMAND_RE = re.compile(r"`[^`\s]+ [^`]+`")
# Story 1.10 AC 2: also catches the Markdown bold form `strictly **read-only`.
STRICTLY_READ_ONLY_RE = re.compile(r"strictly\s+\*{0,2}read-only", re.IGNORECASE)
ID_CLAIM_RE = re.compile(r"^([A-Z][A-Z0-9]*)-(\d+)$")
# Separators of an ID range such as `L-01..L-16` or `LC-01…LC-04`.
RANGE_SEPARATORS = r"(?:\.\.\.?|…|–)"

# Files whose status lines Story 1.10 governs.
REPORT_DOC = "docs/v4-verification-report.md"
COMPAT_DOC = "docs/compatibility.md"
STATUS_DOCS = (REPORT_DOC, COMPAT_DOC)
READ_ONLY_DOCS = ("README.md", "adapters/mcp/README.md", COMPAT_DOC)
SUPERSEDED_DOCS = ("docs/SPEC.md", "docs/PLAN.md")
PRD_PATH = "_bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md"
SUPERSEDED_LABEL = "SUPERSEDED"
# The ledger entry whose open status forbids the words «strictly read-only» (FR-58, FR-10).
READ_ONLY_FINDING = "MV-01"


def _id_numbers(line: str, prefix: str) -> Iterable[int]:
    """Every number the line gives for `prefix`, ranges expanded (`L-01..L-16` → 1…16)."""
    pattern = re.compile(
        rf"(?<![\w-]){re.escape(prefix)}-(\d+)(?:\s*{RANGE_SEPARATORS}\s*(?:{re.escape(prefix)}-)?(\d+))?(?!\w)"
    )
    for match in pattern.finditer(line):
        first = int(match.group(1))
        last = int(match.group(2)) if match.group(2) else first
        yield from range(first, last + 1)


def first_table_cell(line: str) -> str | None:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    cell = stripped.strip("|").split("|", 1)[0].strip().strip("*").strip()
    return None if set(cell) <= set("-: ") else cell


def mentions(line: str, claim: str) -> bool:
    """True when the line states `claim`: an ID (also inside a range) or a table row's first cell."""
    id_match = ID_CLAIM_RE.match(claim)
    if id_match:
        return int(id_match.group(2)) in set(_id_numbers(line, id_match.group(1)))
    return first_table_cell(line) == claim


def open_claim_errors(entries: dict[str, dict[str, Any]], root: Path) -> list[str]:
    """AC 1: a line stating a claim of an open entry has no status word, says «chưa xác minh» and the ID."""
    errors: list[str] = []
    for entry_id in sorted(entries):
        entry = entries[entry_id]
        if entry.get("status") != "open":
            continue
        for item in entry.get("docClaims") or []:
            lines = (root / item["doc"]).read_text(encoding="utf-8").splitlines()
            for number, line in enumerate(lines, start=1):
                if not mentions(line, item["claim"]):
                    continue
                where = f"{item['doc']}:{number} ({entry_id} disproves {item['claim']!r})"
                if STATUS_TOKEN_RE.search(line):
                    errors.append(f"{where}: carries {STATUS_TOKEN_RE.search(line).group(0)}")
                if UNVERIFIED_LABEL not in line or not mentions(line, entry_id):
                    errors.append(f"{where}: must say «{UNVERIFIED_LABEL}» with {entry_id}")
    return errors


def unmatched_claims(entries: dict[str, dict[str, Any]], root: Path) -> list[str]:
    """docClaims naming a missing doc or a claim no line states (typos would make AC 1 vacuous)."""
    errors: list[str] = []
    for entry_id in sorted(entries):
        for item in entries[entry_id].get("docClaims") or []:
            path = root / item["doc"]
            if not path.is_file():
                errors.append(f"{entry_id}: docClaims doc {item['doc']} does not exist")
                continue
            if not any(mentions(line, item["claim"]) for line in path.read_text(encoding="utf-8").splitlines()):
                errors.append(f"{entry_id}: no line of {item['doc']} states {item['claim']!r}")
    return errors


def evidence_errors(text: str, doc: str) -> list[str]:
    """AC 4: every line with a status word names a reproduce command and a CI run id."""
    errors: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not STATUS_TOKEN_RE.search(line):
            continue
        if not CI_RUN_RE.search(line):
            errors.append(f"{doc}:{number}: status line has no CI run id (write «{UNVERIFIED_LABEL}» instead)")
        if not COMMAND_RE.search(CI_RUN_RE.sub("", line)):
            errors.append(f"{doc}:{number}: status line has no reproduce command")
    return errors


def read_only_matches(text: str, doc: str) -> list[str]:
    """AC 2: «strictly read-only» in any spelling, Markdown bold included."""
    return [
        f"{doc}:{number}: {match.group(0)!r}"
        for number, line in enumerate(text.splitlines(), start=1)
        for match in STRICTLY_READ_ONLY_RE.finditer(line)
    ]


def superseded_label_errors(text: str, doc: str) -> list[str]:
    """AC 3: the first line marks the doc as superseded and points to the PRD."""
    first = text.splitlines()[0] if text else ""
    if SUPERSEDED_LABEL in first and PRD_PATH in first:
        return []
    return [f"{doc}: first line must carry {SUPERSEDED_LABEL!r} and point to {PRD_PATH}"]
