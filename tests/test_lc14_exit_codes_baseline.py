"""LC-14 regressions (Stories 2.4, 2.11; FR-9): input and data errors get their SPEC §7 exit code, never exit 5.

The config part (a config that is not a JSON object) is `tests/test_config_is_source_baseline.py` (Story 2.12).
This file holds the other two parts of the finding:
- a Release ZIP with a member that is both a file and a directory (`skills` and `skills/...`): alpha.1 crashed with
  `IsADirectoryError` (exit 5) or installed it; now `ARCHIVE_PATH_CONFLICT`, `BLOCKED`, exit 4, nothing written;
- a Host instruction file that is not UTF-8: alpha.1 crashed with `UnicodeDecodeError` (exit 5); now
  `NON_UTF8_FILE`, `BLOCKED`, exit 4, nothing written.

`baseline-cli` proof: only `tests.ledger` helpers, the stdlib ZIP builder of `tests/lifecycle_guards/archives.py`
and alpha.1 commands and flags (`init --project --agents --artifact --sha256 --apply --json`). No `uxui_cli` import.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.lifecycle_guards.archives import with_extra

VERSION = "4.0.0-alpha.1"
EXIT_BLOCKED = 4
MARKER = finding_marker("LC-14")
# A member named like the fake consumer's `skills/` directory, holding bytes: one path, a file and a directory.
CONFLICTING_FILE = {"skills": b"not a directory\n"}
LATIN1_CLAUDE_MD = b"# caf\xe9 latin1\n"


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout[-500:], "stderr": proc.stderr[-500:]}
    return out if isinstance(out, dict) else {"stdout": proc.stdout[-500:]}


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _refused(proc: subprocess.CompletedProcess[str], code: str, project: Path, before: dict[str, bytes]) -> None:
    env = _envelope(proc)
    seen = (proc.returncode, env.get("reasonCode"))
    assert seen == (EXIT_BLOCKED, code), f"{MARKER} expected exit 4 {code}, got {seen}: {env}"
    assert _tree(project) == before, f"{MARKER} a refused command must not change the Consumer repo"


@pytest.mark.parametrize("dirs", [(), ("skills",)], ids=["file-member", "file-and-directory-member"])
def test_LC_14_zip_member_both_file_and_directory_is_archive_path_conflict_exit_4(
        tmp_path: Path, dirs: tuple[str, ...]) -> None:
    rel = with_extra(tmp_path / "rel" / "artifact.zip", VERSION, CONFLICTING_FILE, listed=True, dirs=dirs)
    project = tmp_path / "consumer"
    project.mkdir()
    before = _tree(project)
    proc = run_cli("init", "--project", project, "--agents", "claude", "--artifact", rel.zip_path,
                   "--sha256", rel.sha256, "--apply", "--json")
    _refused(proc, "ARCHIVE_PATH_CONFLICT", project, before)


def test_LC_14_non_utf8_instruction_file_is_non_utf8_file_exit_4(tmp_path: Path) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    (project / "CLAUDE.md").write_bytes(LATIN1_CLAUDE_MD)
    before = _tree(project)
    proc = run_cli("init", "--project", project, "--agents", "claude", "--apply", "--json")
    _refused(proc, "NON_UTF8_FILE", project, before)
