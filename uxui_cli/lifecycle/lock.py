"""Per-project exclusive lock of a lifecycle write (L-10).

alpha.1 code moved in Story 2.1c. Story 2.6c (FR-9, LC-19): only lock contention is retried and reported as
`CONCURRENT_LOCK`; any other OS error of the lock call stops at once with `LOCK_SYSTEM_ERROR` (exit 5) and its errno.
"""
from __future__ import annotations

import contextlib
import errno
import importlib
import os
import time
from pathlib import Path
from types import ModuleType
from typing import Callable, Iterator

from ..kernel import ConflictError, UxuiError, safe_inside
from .layout import TX_DIR_REL, TX_LOCK_REL

# Wait for another lifecycle write before `CONCURRENT_LOCK` (alpha.1 value, unchanged).
LOCK_TIMEOUT_SEC = 5.0
# Pause between two lock attempts while another process holds the lock (alpha.1 value, unchanged).
LOCK_RETRY_SEC = 0.05
# Errnos `msvcrt.locking` raises when another process holds the byte range: EACCES for a non-blocking
# attempt, EDEADLK (EDEADLOCK) when its own retries ran out. Every other errno is a system error.
MSVCRT_CONTENTION_ERRNOS = frozenset({errno.EACCES, errno.EDEADLK})
# `fcntl.flock(LOCK_NB)` on a held lock: BlockingIOError (EWOULDBLOCK, equal to EAGAIN on Linux and macOS).
FLOCK_CONTENTION_ERRNOS = frozenset({errno.EAGAIN, errno.EWOULDBLOCK})


def _module(name: str) -> ModuleType | None:
    """The platform lock module if this interpreter has it (`msvcrt` on Windows, `fcntl` elsewhere)."""
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


def _lock_system_error(project_root: Path, exc: OSError) -> UxuiError:
    code = exc.errno
    name = errno.errorcode.get(code, "unknown") if code is not None else "unknown"
    return UxuiError(
        f"Lock system error on {project_root}: errno {code} ({name}): {exc.strerror or exc}. "
        "This is not another UXUI process holding the lock; fix the file system or permissions, then retry.",
        reason_code="LOCK_SYSTEM_ERROR",
        fields={"errno": code, "errnoName": name},
    )


def _acquire(project_root: Path, attempt: Callable[[], None], contention: frozenset[int], timeout_sec: float) -> None:
    """Call `attempt` until it succeeds; retry only contention errnos, until the deadline."""
    deadline = time.monotonic() + timeout_sec
    while True:
        try:
            attempt()
            return
        except OSError as exc:
            if exc.errno not in contention:
                raise _lock_system_error(project_root, exc) from exc
            if time.monotonic() >= deadline:
                raise ConflictError(
                    f"Concurrent UXUI lifecycle operation holds lock on {project_root}",
                    reason_code="CONCURRENT_LOCK",
                ) from exc
            time.sleep(LOCK_RETRY_SEC)


@contextlib.contextmanager
def project_lock(project_root: Path, timeout_sec: float | None = None) -> Iterator[Path]:
    """Cross-platform per-project exclusive lock with bounded timeout (L-10)."""
    timeout = LOCK_TIMEOUT_SEC if timeout_sec is None else timeout_sec
    tx_dir = safe_inside(project_root, TX_DIR_REL)
    tx_dir.mkdir(parents=True, exist_ok=True)
    lock_file = safe_inside(project_root, TX_LOCK_REL)
    fd = os.open(str(lock_file), os.O_CREAT | os.O_RDWR, 0o600)
    # Story 2.6c: the platform is told by which lock module this interpreter has; a test that installs a
    # stand-in `msvcrt` in `sys.modules` runs the Windows path on any OS.
    msvcrt = _module("msvcrt")
    fcntl = importlib.import_module("fcntl") if msvcrt is None else None
    acquired = False
    try:
        if fcntl is None:
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"0")

            def attempt() -> None:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)

            _acquire(project_root, attempt, MSVCRT_CONTENTION_ERRNOS, timeout)
        else:
            _acquire(project_root, lambda: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB),
                     FLOCK_CONTENTION_ERRNOS, timeout)
        acquired = True
        yield lock_file
    finally:
        if acquired:
            if fcntl is None:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
