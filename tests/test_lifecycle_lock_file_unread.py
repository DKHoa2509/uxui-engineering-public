"""Windows CI fix: a write command never reads the bytes of the Transaction lock file.

On Windows `project_lock` holds a mandatory `msvcrt.locking` byte-range lock on `.uxui/transactions/.lock`; any other
handle that reads it gets `PermissionError` (the re-plan under the lock of the same process, and a second process
planning before it reaches `CONCURRENT_LOCK`). The snapshot captures that file by presence only. Here every read of
the lock file raises on every OS, standing in for the Windows lock.
"""
from __future__ import annotations

import errno
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.frameworkdata.trust import trusting
from uxui_cli.context import detect_stack, seed_config
from uxui_cli.lifecycle import init_project, update_project

# alpha.1 path of the Transaction lock file (`lifecycle/layout.py` TX_LOCK_REL; tests reach lifecycle via its barrel).
TX_LOCK_REL = ".uxui/transactions/.lock"


def _lock_reads_fail(monkeypatch: pytest.MonkeyPatch, lock_file: Path) -> None:
    real = Path.read_bytes

    def read_bytes(self: Path) -> bytes:
        if self.name == lock_file.name and self.resolve() == lock_file.resolve():
            raise PermissionError(errno.EACCES, "Permission denied")  # what Windows returns for a locked byte
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)


def _args(rel: dict[str, Any], key: str) -> dict[str, Any]:
    zip_path = Path(rel[key]["consumerZip"])
    return {"artifact_zip": zip_path, "trust_catalog": trusting(zip_path), "artifact_sha256": rel[key]["consumerZipSha256"]}


def test_init_and_update_apply_without_reading_the_lock_file(
        tmp_path: Path, two_releases: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _make_sample_web_repo(tmp_path)
    _lock_reads_fail(monkeypatch, repo / TX_LOCK_REL)
    stack = detect_stack(repo)
    init_project(repo, detected_stack=stack, config_seed=seed_config(stack), hosts=["claude"], apply=True,
                 **_args(two_releases, "r1"))
    assert (repo / TX_LOCK_REL).is_file()  # the second command plans with the lock file present
    env = update_project(repo, target_version=two_releases["r2"]["version"], apply=True, **_args(two_releases, "r2"))
    assert env["transaction"]["state"] == "COMMITTED", env
