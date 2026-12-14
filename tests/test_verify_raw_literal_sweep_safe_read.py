"""Story 6.9b follow-up (AD-2, AD-10; security review): `raw-literal-sweep` reads only through the one safe reader.

- The reader (`verify.safe_read.read_project_file`, shared with Story 6.7's Tailwind candidates) refuses a symlinked
  file, a path through a symlinked directory pointing outside the root, a FIFO (without blocking) and a file over the
  cap; a regular file is read and a missing one is neither read nor refused.
- A run never reads a refused file and never counts it as clean: it is `NOT_RUN` / `SOURCE_FILE_REFUSED`
  (`notRunFiles`), so the run is not `PASS` and no Issue comes from the content behind a symlink.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.sweep_repos import sweep_issues, sweep_repo, verify, write
from uxui_cli.verify import (NOT_REGULAR_REASON, OUTSIDE_REASON, SWEEP_MAX_FILE_BYTES, SYMLINK_REASON,
                             read_project_file, too_large_reason)

CAP = 16  # a small cap for the reader tests
RAW_JS = "export const brand = '#ff0000';\n"
CLEAN_JS = "export const answer = 42;\n"
REFUSED = "SOURCE_FILE_REFUSED"
needs_fifo = pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no FIFO on this platform")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _outside(tmp_path: Path) -> Path:
    out = tmp_path / "outside"
    (out / "dir").mkdir(parents=True)
    (out / "secret.js").write_text(RAW_JS, encoding="utf-8")
    (out / "dir" / "secret.js").write_text(RAW_JS, encoding="utf-8")
    return out


def test_reader_refuses_symlinked_file_outside_and_inside(tmp_path: Path) -> None:
    root, out = tmp_path / "repo", _outside(tmp_path)
    root.mkdir()
    (root / "real.js").write_text("x", encoding="utf-8")
    (root / "out.js").symlink_to(out / "secret.js")
    (root / "in.js").symlink_to(root / "real.js")
    assert read_project_file(root, "out.js", CAP).refused == OUTSIDE_REASON
    assert read_project_file(root, "in.js", CAP).refused == SYMLINK_REASON
    assert read_project_file(root, "real.js", CAP).data == b"x"


def test_reader_refuses_path_through_symlinked_directory(tmp_path: Path) -> None:
    root, out = tmp_path / "repo", _outside(tmp_path)
    root.mkdir()
    (root / "linked").symlink_to(out / "dir", target_is_directory=True)
    got = read_project_file(root, "linked/secret.js", CAP)
    assert (got.data, got.refused) == (None, OUTSIDE_REASON)
    assert read_project_file(root, "../outside/secret.js", CAP).refused == OUTSIDE_REASON


@needs_fifo
def test_reader_refuses_fifo_without_blocking(tmp_path: Path) -> None:
    os.mkfifo(tmp_path / "pipe.js")
    got = read_project_file(tmp_path, "pipe.js", CAP)
    assert (got.data, got.refused) == (None, NOT_REGULAR_REASON)


def test_reader_refuses_oversized_file_and_ignores_missing(tmp_path: Path) -> None:
    (tmp_path / "big.js").write_bytes(b"x" * (CAP + 1))
    (tmp_path / "fit.js").write_bytes(b"x" * CAP)
    assert read_project_file(tmp_path, "big.js", CAP).refused == too_large_reason(CAP)
    assert read_project_file(tmp_path, "fit.js", CAP).data == b"x" * CAP
    missing = read_project_file(tmp_path, "gone.js", CAP)
    assert (missing.data, missing.refused) == (None, None)


def _not_run(env: dict) -> dict[str, str]:
    return {n["file"]: n["reasonCode"] for n in env["notRunFiles"]}


def test_run_regular_file_is_swept(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"misc/theme.js": RAW_JS})
    env, _ = verify(repo)
    assert env["status"] == "FAIL" and [i["file"] for i in sweep_issues(env)] == ["misc/theme.js"]
    assert "misc/theme.js" not in _not_run(env)


def test_run_symlinked_file_outside_root_is_not_run_and_not_read(enterprise: Path, tmp_path: Path) -> None:
    out = _outside(tmp_path)
    repo = sweep_repo(enterprise, tmp_path / "repo")
    (repo / "misc").mkdir()
    (repo / "misc" / "theme.js").symlink_to(out / "secret.js")
    env, _ = verify(repo)
    assert _not_run(env)["misc/theme.js"] == REFUSED
    assert sweep_issues(env) == [] and env["status"] not in ("PASS", "NO_NEW_ISSUES")


@needs_fifo
def test_run_fifo_is_not_run_and_does_not_block(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo")
    (repo / "misc").mkdir()
    os.mkfifo(repo / "misc" / "pipe.js")
    env, _ = verify(repo)
    assert _not_run(env)["misc/pipe.js"] == REFUSED and env["status"] not in ("PASS", "NO_NEW_ISSUES")


def test_run_oversized_file_is_not_run(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo")
    write(repo, {"misc/big.js": CLEAN_JS * (SWEEP_MAX_FILE_BYTES // len(CLEAN_JS) + 1)})
    env, _ = verify(repo)
    assert _not_run(env)["misc/big.js"] == REFUSED and env["status"] not in ("PASS", "NO_NEW_ISSUES")
