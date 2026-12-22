"""OS errors of an apply as a coded error (AD-5): the path, what the system said and what to do.

A read-only file or directory, a full disk or a file another program holds open is no defect of the CLI, so it is not
an `INTERNAL_ERROR`. By the time the error arrives here the Transaction has rolled back (`journal.commit_transaction`);
a rollback that could not finish raises `INCOMPLETE_TRANSACTION` itself and passes through.
"""
from __future__ import annotations

import contextlib
import errno
from pathlib import Path
from typing import Iterator

from ..kernel import ConflictError


def _project_rel(root: Path, name: object) -> str | None:
    """`name` relative to `root`, None when the error names no path of the project."""
    if not isinstance(name, (str, bytes)):
        return None
    try:
        path = Path(name.decode("utf-8", errors="surrogateescape") if isinstance(name, bytes) else name)
        return path.relative_to(root).as_posix()
    except ValueError:
        return None


@contextlib.contextmanager
def coded_write_errors(root: Path) -> Iterator[None]:
    """Turn an `OSError` of the block into `WRITE_FAILED` with `paths`, `errno` and `errnoName`."""
    try:
        yield
    except OSError as e:
        rel = _project_rel(root, e.filename) or _project_rel(root, e.filename2)
        name = errno.errorcode.get(e.errno, "unknown") if e.errno is not None else "unknown"
        raise ConflictError(
            f"Could not write {rel if rel not in (None, '.') else 'the project directory'}: {e.strerror or e} ({name}). "
            "Changes this command had started were rolled back. Check the permissions of the file and its directory, "
            "that the disk is not read-only or full and that no other program holds the file open, then run the "
            "command again",
            reason_code="WRITE_FAILED", paths=[rel] if rel is not None else [],
            fields={"errno": e.errno, "errnoName": name}) from e
