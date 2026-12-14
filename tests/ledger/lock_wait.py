"""Hold the project lock from a test and see a `uxui` child wait on it (Story 2.6a, LC-03).

Standard library only (runs under the baseline interpreter at a1e18fb). The lock file sits where alpha.1
puts it: `.uxui/transactions/.lock`, locked with `flock(LOCK_EX)` (POSIX only). A child process has
planned and is waiting for the lock once it holds an fd on the lock file: alpha.1 and the new code open
that file only inside `project_lock`, after planning. Linux reads `/proc/<pid>/fd`; macOS (local runs of
the non-ledger tests only) asks `lsof`.
"""
from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Iterator

# alpha.1 `uxui_cli/lifecycle.py` TX_DIR_REL / TX_LOCK_REL (kept by the new code, `lifecycle/layout.py`).
TX_DIR_REL = ".uxui/transactions"
TX_LOCK_REL = ".uxui/transactions/.lock"
# Story 2.6a AC: a child that does not reach the lock within 3 s is a fixture error, not a test failure.
SIGNAL_TIMEOUT_SEC = 3.0
# Poll interval while waiting for the child's lock fd.
POLL_SEC = 0.02
LSOF_TIMEOUT_SEC = 5.0


def can_watch_fds() -> bool:
    """Whether `child_holds_open` works on this platform."""
    return sys.platform.startswith("linux") or (sys.platform == "darwin" and shutil.which("lsof") is not None)


@contextlib.contextmanager
def hold_project_lock(project: Path) -> Iterator[Path]:
    """Create `.uxui/transactions/.lock` (as alpha.1 does) and hold `flock(LOCK_EX)` on it until exit."""
    import fcntl

    lock = project / TX_LOCK_REL
    lock.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield lock
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def _open_paths(pid: int) -> set[str]:
    if sys.platform.startswith("linux"):
        out: set[str] = set()
        fd_dir = Path(f"/proc/{pid}/fd")
        try:
            names = list(os.listdir(fd_dir))
        except FileNotFoundError:
            return out
        for name in names:
            try:
                out.add(os.path.realpath(os.readlink(fd_dir / name)))
            except OSError:
                continue  # fd closed between listdir and readlink
        return out
    proc = subprocess.run(["lsof", "-a", "-p", str(pid), "-Fn"], capture_output=True, encoding="utf-8",
                          timeout=LSOF_TIMEOUT_SEC)
    return {os.path.realpath(line[1:]) for line in proc.stdout.splitlines() if line.startswith("n/")}


def child_holds_open(pid: int, path: Path) -> bool:
    return os.path.realpath(path) in _open_paths(pid)


def wait_until_child_opens(pid: int, path: Path, timeout: float = SIGNAL_TIMEOUT_SEC) -> bool:
    """True once process `pid` holds an fd on `path`; False after `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if child_holds_open(pid, path):
            return True
        time.sleep(POLL_SEC)
    return False


def copy_repo_state(src: Path, dst: Path) -> None:
    """Copy every file of `src` over `dst`, except the Transaction directory (`.uxui/transactions/`)."""
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src).as_posix()
        if rel == TX_DIR_REL or rel.startswith(TX_DIR_REL + "/") or not p.is_file():
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
