"""The one safe reader of a project file in the work tree (Story 6.7, shared by Story 6.9b; AD-2, AD-10).

`read_project_file` gives the bytes of `<root>/<rel>` only when the path stays inside the resolved project root, no
component of it is a symlink, the file opened without following a final symlink and without blocking (a FIFO) is a
regular file, and it holds at most `max_bytes`. Otherwise `data` is None and `refused` says why (None: the file is
missing or unreadable, nothing to refuse). Callers decide what a refusal means: a Tailwind config candidate is
unresolved (`tailwind_config.run_setup`), a swept file is `NOT_RUN` (`sweep.run`), never read as clean.
"""
from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

SYMLINK_REASON = "refused: a symlink (project files are read only as regular files inside the project)"
OUTSIDE_REASON = "refused: resolves outside the project root"
NOT_REGULAR_REASON = "refused: not a regular file"
# Open flags: never follow a final symlink, never block on a FIFO (absent on Windows: 0).
NO_FOLLOW = getattr(os, "O_NOFOLLOW", 0)
NON_BLOCK = getattr(os, "O_NONBLOCK", 0)


def too_large_reason(max_bytes: int) -> str:
    return f"refused: larger than {max_bytes} bytes"


@dataclass(frozen=True)
class SafeRead:
    data: bytes | None = None
    refused: str | None = None


def read_project_file(root: Path, rel: str, max_bytes: int) -> SafeRead:
    """Bytes of the project file `rel`; see the module text."""
    if rel.startswith("..") or PurePosixPath(rel).is_absolute():
        return SafeRead(refused=OUTSIDE_REASON)
    base = root.resolve()
    path = base / rel
    try:
        real = path.resolve(strict=True)
    except (OSError, RuntimeError):  # missing, or a symlink loop
        return SafeRead(refused=SYMLINK_REASON if path.is_symlink() else None)
    if real != Path(os.path.normpath(path)):
        return SafeRead(refused=SYMLINK_REASON if real.is_relative_to(base) else OUTSIDE_REASON)
    try:  # no symlink swapped in since the check, no FIFO to block on: the opened file itself is checked
        fd = os.open(real, os.O_RDONLY | NO_FOLLOW | NON_BLOCK)
    except OSError:
        return SafeRead(refused=SYMLINK_REASON if os.path.islink(real) else None)  # else gone since listed
    try:
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode):
                return SafeRead(refused=NOT_REGULAR_REASON)  # a folder, a FIFO or a device: no content
            if info.st_size > max_bytes:
                return SafeRead(refused=too_large_reason(max_bytes))
            data = handle.read(max_bytes + 1)
    except OSError:
        return SafeRead()  # unreadable since listed
    return SafeRead(refused=too_large_reason(max_bytes)) if len(data) > max_bytes else SafeRead(data=data)
