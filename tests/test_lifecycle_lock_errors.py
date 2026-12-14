"""Story 2.6c (FR-9; AD-5; LC-19): tell lock contention from lock system errors.

The `msvcrt` tests install a stand-in `msvcrt` module in `sys.modules`, so the Windows lock path of
`project_lock` runs on every OS, and run the write command in-process (`uxui_cli.main.main`). Setup and the
real two-process test use the CLI child (`tests.ledger.cli`) and the fake Release artifact of
`tests/lifecycle_guards/consumer.py`; on the Windows CI job the second process meets a real `msvcrt` lock.
"""
from __future__ import annotations

import errno
import json
import subprocess
import sys
import time
import types
from pathlib import Path
from typing import Any, Callable

import pytest

from tests.lifecycle_guards.consumer import (
    Release,
    build_release,
    init,
    ok,
    outside_transactions,
    refused,
    tree_state,
    uninstall,
)
from uxui_cli.kernel import ReasonCode
from uxui_cli.main import main

R1 = "4.0.0-alpha.1"
REPO_ROOT = Path(__file__).resolve().parents[1]
# alpha.1 lock wait (`lifecycle/lock.py` LOCK_TIMEOUT_SEC): a contention run lasts at least this long.
LOCK_TIMEOUT_SEC = 5.0
# Bound for the holder child to report that it holds the lock (process start + `uxui_cli` import).
HOLDER_READY_TIMEOUT_SEC = 60.0
# `msvcrt` constants (CPython `PC/msvcrtmodule.c`); the stand-in only records them.
LK_UNLCK, LK_NBLCK = 0, 2
# Story 2.6c: "stops at once" means well below the lock wait.
NO_RETRY_BOUND_SEC = LOCK_TIMEOUT_SEC / 2
HOLDER_CODE = (
    "import sys\nfrom pathlib import Path\nfrom uxui_cli.lifecycle import project_lock\n"
    "with project_lock(Path(sys.argv[1])):\n    print('held', flush=True)\n    sys.stdin.read()\n"
)


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Release:
    return build_release(tmp_path_factory.mktemp("lock-errors-release"), R1, new_skill=False)


def _project(tmp_path: Path, release: Release) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, release))
    return project


def _fake_module(name: str, **attrs: Any) -> types.ModuleType:
    mod = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(mod, key, value)
    return mod


def _raising(err: int, calls: list[tuple[int, int]]) -> Callable[..., None]:
    def lock_call(fd: int, mode: int, *rest: int) -> None:
        calls.append((fd, mode))
        raise OSError(err, f"injected {errno.errorcode[err]}")
    return lock_call


def _uninstall_in_process(capsys: pytest.CaptureFixture[str], project: Path) -> tuple[int, dict[str, Any], float]:
    capsys.readouterr()
    start = time.monotonic()
    code = main(["uninstall", "--project", str(project), "--apply", "--json"])
    return code, json.loads(capsys.readouterr().out), time.monotonic() - start


@pytest.mark.parametrize("err", [errno.EIO, errno.EBADF], ids=["EIO", "EBADF"])
def test_lc_19_msvcrt_system_error_stops_at_once_with_lock_system_error(
        tmp_path: Path, release: Release, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        err: int) -> None:
    project = _project(tmp_path, release)
    before = tree_state(project)
    calls: list[tuple[int, int]] = []
    monkeypatch.setitem(sys.modules, "msvcrt", _fake_module(
        "msvcrt", LK_NBLCK=LK_NBLCK, LK_UNLCK=LK_UNLCK, locking=_raising(err, calls)))
    code, env, elapsed = _uninstall_in_process(capsys, project)
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (5, "ERROR", "LOCK_SYSTEM_ERROR", 5), env
    assert env["reasonCode"] != "CONCURRENT_LOCK"
    assert (env["errno"], env["errnoName"]) == (err, errno.errorcode[err]), env
    assert f"errno {err}" in env["error"], env
    assert [mode for _, mode in calls] == [LK_NBLCK], "no retry after a system error"
    assert elapsed < NO_RETRY_BOUND_SEC
    assert outside_transactions(tree_state(project)) == outside_transactions(before)
    rc = ReasonCode.LOCK_SYSTEM_ERROR
    assert (rc.level.value, rc.status.value if rc.status else None, rc.exit_code) == ("run", "ERROR", 5)


@pytest.mark.parametrize("err", [errno.EACCES, errno.EDEADLK], ids=["EACCES", "EDEADLK"])
def test_msvcrt_contention_retries_until_timeout_then_concurrent_lock(
        tmp_path: Path, release: Release, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
        err: int) -> None:
    project = _project(tmp_path, release)
    before = tree_state(project)
    calls: list[tuple[int, int]] = []
    monkeypatch.setitem(sys.modules, "msvcrt", _fake_module(
        "msvcrt", LK_NBLCK=LK_NBLCK, LK_UNLCK=LK_UNLCK, locking=_raising(err, calls)))
    code, env, elapsed = _uninstall_in_process(capsys, project)
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (4, "ERROR", "CONCURRENT_LOCK", 4), env
    assert len(calls) > 1 and {mode for _, mode in calls} == {LK_NBLCK}
    assert elapsed >= LOCK_TIMEOUT_SEC
    assert outside_transactions(tree_state(project)) == outside_transactions(before)


def test_flock_system_error_is_lock_system_error_not_concurrent_lock(
        tmp_path: Path, release: Release, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """POSIX path: an `flock` errno other than EWOULDBLOCK/EAGAIN gets the same code (Story 2.6c decision)."""
    project = _project(tmp_path, release)
    calls: list[tuple[int, int]] = []
    monkeypatch.setitem(sys.modules, "msvcrt", None)  # `import msvcrt` raises ImportError, also on Windows
    monkeypatch.setitem(sys.modules, "fcntl", _fake_module(
        "fcntl", LOCK_EX=2, LOCK_NB=4, LOCK_UN=8, flock=_raising(errno.ENOLCK, calls)))
    code, env, _ = _uninstall_in_process(capsys, project)
    assert (code, env["reasonCode"], env["errno"]) == (5, "LOCK_SYSTEM_ERROR", errno.ENOLCK), env
    assert len(calls) == 1


def test_second_process_gets_concurrent_lock_while_a_real_lock_is_held(tmp_path: Path, release: Release) -> None:
    """Two real processes, no stand-in: `msvcrt` on the Windows CI job, `flock` elsewhere."""
    project = _project(tmp_path, release)
    before = tree_state(project)
    holder = subprocess.Popen([sys.executable, "-c", HOLDER_CODE, str(project)], cwd=str(REPO_ROOT),
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              encoding="utf-8")
    try:
        assert holder.stdout is not None and holder.stdout.readline().strip() == "held", "holder did not take the lock"
        env = refused(uninstall(project), "CONCURRENT_LOCK")
        assert env["exitCode"] == 4
    finally:
        _, err = holder.communicate(input="", timeout=HOLDER_READY_TIMEOUT_SEC)
    assert holder.returncode == 0, err
    assert outside_transactions(tree_state(project)) == outside_transactions(before)
