"""SA-05 regression (Story 8.9, FR-29; audit DOC-02): Host adapter rows of `docs/compatibility.md` match the result file.

alpha.1 wrote Claude Code `MANIFEST_PASS`, Codex `ADAPTER_GENERATED` and Antigravity `ADAPTER_VALIDATED`, statuses no
real install backed, and had no Host adapter result file. Since Story 8.9 every Host adapter row carries only the
status of its check in `docs/status/host-adapters.json` (PASS / SCHEMA_ONLY / NOT_RUN / FAIL), a PASS row names the CI
run id and its install run lists every Skill the CLI lists, and the Antigravity row (no Host adapter) has no status.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`skills list --project --json`);
the doc and the result file are read from `framework_root()`. No `uxui_cli` import.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from tests.ledger.cli import framework_root, run_cli
from tests.ledger.constants import finding_marker

SA05 = finding_marker("SA-05")
COMPAT_DOC = "docs/compatibility.md"
STATUS_FILE = "docs/status/host-adapters.json"
# Every Host row of the compatibility table the audit named (Antigravity: no Host adapter since Story 8.9).
HOST_ROWS = ("Claude Code", "Codex CLI", "Gemini CLI", "Antigravity")
NO_ADAPTER_ROWS = ("Antigravity",)
HOST_ADAPTER_STATUSES = frozenset({"PASS", "SCHEMA_ONLY", "NOT_RUN", "FAIL"})
# Status-like words: upper-case snake words (`MANIFEST_PASS`, `NOT_RUN`) and the bare `PASS` / `FAIL`.
STATUS_WORD_RE = re.compile(r"(?<![A-Za-z0-9_-])(?:[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|PASS|FAIL)(?![A-Za-z0-9_-])")
STATUS_COLUMN = 2


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _rows(text: str) -> dict[str, list[str]]:
    """First cell -> cells of every table row of the doc."""
    return {cells[0].strip("*").strip(): cells for line in text.splitlines()
            if line.lstrip().startswith("|") and len(cells := _cells(line)) > STATUS_COLUMN}


def _row_for(rows: dict[str, list[str]], host_name: str) -> list[str] | None:
    """The row of a Host: first cell equal to its name or to the name plus a word (`Codex` -> `Codex CLI`)."""
    hits = [cells for first, cells in rows.items() if first == host_name or first.startswith(host_name + " ")]
    return hits[0] if len(hits) == 1 else None


def _skill_count(tmp_path: Path) -> int:
    project = tmp_path / "consumer"
    project.mkdir()
    proc = run_cli("skills", "list", "--project", project, "--json")
    assert proc.returncode == 0, proc.stdout[-500:] + proc.stderr[-500:]
    names = json.loads(proc.stdout)["skills"]
    assert names, proc.stdout[-500:]
    return len(names)


def test_sa05_compatibility_host_adapter_rows_match_the_result_file(tmp_path: Path) -> None:
    skill_count = _skill_count(tmp_path)
    root = framework_root()
    rows = _rows((root / COMPAT_DOC).read_text(encoding="utf-8"))
    for name in HOST_ROWS:
        assert name in rows, f"{SA05} {COMPAT_DOC} has no row {name!r}"
        words = STATUS_WORD_RE.findall(rows[name][STATUS_COLUMN])
        bad = [w for w in words if w not in HOST_ADAPTER_STATUSES]
        assert bad == [], f"{SA05} {name!r} row carries statuses outside {sorted(HOST_ADAPTER_STATUSES)}: {bad}"
    status_path = root / STATUS_FILE
    assert status_path.is_file(), f"{SA05} no Host adapter result file {STATUS_FILE}"
    doc = json.loads(status_path.read_text(encoding="utf-8"))
    checks = doc.get("checks")
    assert isinstance(checks, list) and checks, f"{SA05} {STATUS_FILE} has no checks"
    for check in checks:
        row = _row_for(rows, check["hostName"])
        assert row is not None, f"{SA05} {COMPAT_DOC} has no single row for {check['hostName']!r}"
        words = STATUS_WORD_RE.findall(row[STATUS_COLUMN])
        assert words == [check["status"]], \
            f"{SA05} {check['hostName']!r} row says {words}, {STATUS_FILE} says {check['status']!r}"
        if check["status"] == "PASS":
            run = check.get("installRun") or {}
            assert check.get("runId") and f"CI run `{check['runId']}`" in "|".join(row), \
                f"{SA05} {check['hostName']!r} PASS row does not name CI run {check.get('runId')!r}"
            assert run.get("status") == "PASS" and run.get("skillCount") == skill_count, \
                f"{SA05} {check['hostName']!r} PASS without an install run listing {skill_count} Skills: {run}"
    covered = {check["hostName"] for check in checks}
    for name in NO_ADAPTER_ROWS:
        assert not any(name == c or name.startswith(c + " ") for c in covered), f"{SA05} {name!r} has a Host adapter check"
        assert STATUS_WORD_RE.findall(rows[name][STATUS_COLUMN]) == [], f"{SA05} {name!r} (no Host adapter) has a status"
