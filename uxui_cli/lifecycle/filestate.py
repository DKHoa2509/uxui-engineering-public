"""State of one Consumer repo path as a write-command snapshot records it (Story 2.2, AD-6)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..kernel import safe_inside, sha256_bytes


@dataclass(frozen=True)
class FileState:
    """`exists` is `Path.exists` (a directory counts); `data`/`sha256` are set only for a regular file."""

    rel: str
    exists: bool
    data: bytes | None = None
    sha256: str | None = None

    @property
    def is_file(self) -> bool:
        return self.data is not None


def file_state_of(rel: str, data: bytes | None, *, exists: bool | None = None) -> FileState:
    """In-memory `FileState` (also how tests build a snapshot without a disk)."""
    if data is None:
        return FileState(rel, bool(exists))
    return FileState(rel, True, data, sha256_bytes(data))


def tree_file_hashes(directory: Path) -> dict[str, str]:
    """SHA-256 of every regular file under `directory` (POSIX path relative to it), sorted; `{}` if absent."""
    if not directory.is_dir():
        return {}
    return {p.relative_to(directory).as_posix(): sha256_bytes(p.read_bytes())
            for p in sorted(directory.rglob("*")) if p.is_file() and not p.is_symlink()}


def read_presence_state(project_root: Path, rel: str) -> FileState:
    """Whether `rel` exists, without opening it: for a file whose bytes another handle may hold locked (the
    Transaction lock file; Windows byte-range locks are mandatory, so reading it under the lock fails)."""
    return file_state_of(rel, None, exists=safe_inside(project_root, rel).exists())


def read_file_state(project_root: Path, rel: str) -> FileState:
    """Read `rel` under `project_root` (`kernel.safe_inside`: no traversal, no symlink component)."""
    p = safe_inside(project_root, rel)
    if p.is_file():
        return file_state_of(rel, p.read_bytes())
    return file_state_of(rel, None, exists=p.exists())
