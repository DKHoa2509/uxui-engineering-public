"""File-level steps of recovery (Story 2.7): read a preimage that must be a regular file, write bytes back in place.

A preimage is read only through `kernel.safe_inside` (no symlink component), `lstat` must show a regular file and
the read opens it with `O_NOFOLLOW` where the platform has it, so a symlink planted in `.uxui/transactions/` can
never copy another file into the repo.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path

from ..kernel import safe_inside

# Not every platform defines O_NOFOLLOW (Windows); 0 leaves the open flags unchanged there.
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_BINARY = getattr(os, "O_BINARY", 0)


def regular_file(root: Path, rel: str) -> Path | None:
    """`rel` resolved without symlink components when it is a regular file; None when nothing is there.

    Raises `kernel` `ConflictError` (symlink component, traversal) or `OSError` for anything else at the path."""
    path = safe_inside(root, rel)
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise IsADirectoryError(f"not a regular file: {rel}")
    return path


def read_regular_file(path: Path) -> bytes:
    """Bytes of `path`, refusing to follow a symlink swapped in after the check."""
    fd = os.open(path, os.O_RDONLY | _NOFOLLOW | _BINARY)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise IsADirectoryError(f"not a regular file: {path}")
        return f.read()


def restore_file(target: Path, data: bytes) -> None:
    """Put `data` into `target` without taking permissions from the preimage: an existing file is rewritten in place
    (mode, owner and inode stay; a read-only file fails), a missing one is created with the default mode."""
    if target.is_file():
        if target.read_bytes() == data:
            return
        with target.open("r+b") as f:
            f.write(data)
            f.truncate()
            f.flush()
            os.fsync(f.fileno())
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
