"""Story 3.8 (FR-10; AD-1, AD-5, AD-21, AD-22): an open Journal stops the commands that read Runtime data.

`.uxui/transactions/active.json` exists only while a Transaction has not committed. `frameworkdata.open_runtime`
refuses when it exists, whatever it holds (a valid Journal or bytes that are not JSON): verify is `BLOCKED` and
`context` is `ERROR` (a command other than verify, AD-5), both `INCOMPLETE_TRANSACTION`, exit 4 from the enum.
`status` and `doctor` still report it as alpha.1 did. `frameworkdata` only tests that the file exists.
"""
from __future__ import annotations

import ast
import builtins
import io
import os
from pathlib import Path
from typing import Any

import pytest

from tests.architecture import SPINE_EDGES, TEMP_EDGES, collect_edges
from tests.ledger.cli import run_cli
from tests.runtime_trust.project import JOURNAL_REL, envelope, init_local, sample_repo
from uxui_cli.frameworkdata import TrustCatalog, open_runtime
from uxui_cli.kernel import ConflictError, ReasonCode, exit_code

ROOT = Path(__file__).resolve().parents[1]
INCOMPLETE = "INCOMPLETE_TRANSACTION"
JOURNALS = {
    "valid-journal": b'{"schemaVersion": 1, "transactionId": "t-1", "operations": []}\n',
    "not-json": b"\x00\xff this is not JSON {",
}
# Packages that read Runtime data and must not know `lifecycle` (AD-1, AD-21).
READERS = ("uxui_cli/frameworkdata/", "uxui_cli/verify/")
LIFECYCLE_PREFIX = "uxui_cli/lifecycle/"


def _repo_with_open_journal(tmp_path: Path, name: str, data: bytes) -> Path:
    repo = sample_repo(tmp_path, name)
    init_local(repo)
    journal = repo / JOURNAL_REL
    journal.parent.mkdir(parents=True, exist_ok=True)
    journal.write_bytes(data)
    return repo


def _run(command: str, repo: Path) -> tuple[int, dict[str, Any]]:
    proc = run_cli(command, "--project", repo, "--json")
    return proc.returncode, envelope(proc)


@pytest.mark.parametrize("journal", sorted(JOURNALS))
def test_story_3_8_open_journal_blocks_verify_and_context_with_the_enum_exit(tmp_path: Path, journal: str) -> None:
    repo = _repo_with_open_journal(tmp_path, journal, JOURNALS[journal])
    run_exit = exit_code(ReasonCode.INCOMPLETE_TRANSACTION.status, INCOMPLETE)
    assert run_exit == 4 and ReasonCode.INCOMPLETE_TRANSACTION.level.value == "run"

    code, env = _run("verify", repo)
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (run_exit, "BLOCKED", INCOMPLETE, run_exit), env
    code, env = _run("context", repo)
    assert (code, env["status"], env["reasonCode"]) == (run_exit, "ERROR", INCOMPLETE), env


@pytest.mark.parametrize("journal", sorted(JOURNALS))
def test_story_3_8_status_and_doctor_still_report_the_open_journal(tmp_path: Path, journal: str) -> None:
    repo = _repo_with_open_journal(tmp_path, journal, JOURNALS[journal])
    code, st = _run("status", repo)
    assert code == 0 and st["incompleteTransaction"] is True, st
    code, doc = _run("doctor", repo)
    # A finding cites the code without its BLOCKED status or exit 4 (AD-5): doctor keeps its alpha.1 exit 1.
    assert code == 1 and any(f["code"] == INCOMPLETE for f in doc["findings"]), doc
    assert doc.get("status") != "BLOCKED" and doc.get("reasonCode") != INCOMPLETE, doc


def test_story_3_8_open_runtime_tests_the_journal_exists_without_opening_it(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _repo_with_open_journal(tmp_path, "unopened", JOURNALS["valid-journal"])
    journal = str((repo / JOURNAL_REL).resolve())
    opened: list[str] = []

    def guard(fn: Any) -> Any:
        def wrapped(file: Any, *args: Any, **kw: Any) -> Any:
            if isinstance(file, (str, os.PathLike)) and os.path.realpath(os.fspath(file)) == journal:
                opened.append(os.fspath(file))
                raise AssertionError(f"open_runtime opened the Journal: {file}")
            return fn(file, *args, **kw)
        return wrapped

    monkeypatch.setattr(builtins, "open", guard(builtins.open))
    monkeypatch.setattr(io, "open", guard(io.open))  # `Path.open` / `read_bytes` / `read_text`
    monkeypatch.setattr(os, "open", guard(os.open))
    with pytest.raises(ConflictError) as e:
        open_runtime(repo, TrustCatalog(()))
    monkeypatch.undo()
    assert e.value.reason_code == INCOMPLETE and opened == []


def test_story_3_8_frameworkdata_and_verify_import_no_lifecycle() -> None:
    edges = [e for e in collect_edges(ROOT) if e.src.startswith(READERS)]
    assert edges, "no import edge collected from frameworkdata or verify"
    assert [e for e in edges if e.tgt.startswith(LIFECYCLE_PREFIX)] == []
    assert not SPINE_EDGES["verify"] & {"lifecycle", "inspect"} and not SPINE_EDGES["frameworkdata"]
    assert [t for t in TEMP_EDGES if t[0].startswith(READERS) and LIFECYCLE_PREFIX in t[1]] == []


def test_story_3_8_lifecycle_never_calls_open_runtime() -> None:
    """AD-21: the write pipeline does not read Runtime data through the read-only gate."""
    calls = []
    for path in sorted((ROOT / LIFECYCLE_PREFIX).rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Name) and node.id == "open_runtime":
                calls.append(f"{path.relative_to(ROOT)}:{node.lineno}")
            elif isinstance(node, ast.alias) and node.name == "open_runtime":
                calls.append(f"{path.relative_to(ROOT)}:import")
    assert calls == []
