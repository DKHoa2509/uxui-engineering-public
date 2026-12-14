"""What `uninstall` removes after its commit, under the project lock (Story 2.13; FR-8; AD-8; LC-10).

`remove_empty_dirs`: the directories the plan found empty once the Transaction's files are gone, deepest first.
Each is removed only while it is still an empty real directory (`os.rmdir` never removes content); one that got a
file since the plan, or became a symlink, is kept and left out of the result. `purge_backup_slots`
(`--purge-backups`): each Backup slot leaves `backups/` in one rename to `slot-old-<name>/`, as `update` prunes one,
then is deleted (leftovers of a crash are swept with the other work directories); `backups/` goes when empty.
The Transaction directory itself (lock file, ignore file) stays: the lock is held while this runs.
"""
from __future__ import annotations

import errno
import os
import shutil
from pathlib import Path

from .layout import BACKUPS_DIR_REL, slot_old_rel
from .relpath import is_safe_rel

# `os.rmdir` errnos meaning "the directory is not empty" (POSIX ENOTEMPTY; some systems report EEXIST).
_NOT_EMPTY = frozenset({errno.ENOTEMPTY, errno.EEXIST})


def _real_dir(root: Path, rel: str) -> Path | None:
    """`rel` under `root` when it is a safe relative path and every component is a real directory (no symlink);
    else None. Checked again here, not only at plan time: the plan's directories come from a repo-editable file."""
    if not is_safe_rel(rel):
        return None
    cur = root
    for part in rel.split("/"):
        cur = cur / part
        if cur.is_symlink() or not cur.is_dir():
            return None
    return cur if cur.resolve().is_relative_to(root.resolve()) else None


def remove_empty_dirs(root: Path, rels: tuple[str, ...]) -> list[str]:
    """Remove each still-empty directory of `rels` (deepest first); return the ones removed, sorted."""
    removed: list[str] = []
    for rel in sorted(rels, key=lambda r: (-r.count("/"), r)):
        path = _real_dir(root, rel)
        if path is None:
            continue
        try:
            os.rmdir(path)
        except OSError as exc:
            if exc.errno not in _NOT_EMPTY:
                raise
            continue  # a file appeared since the plan: the directory is the user's now, kept
        removed.append(rel)
    return sorted(removed)


def purge_backup_slots(root: Path) -> list[str]:
    """Delete every Backup slot; return the slot names removed, sorted."""
    backups = _real_dir(root, BACKUPS_DIR_REL)
    if backups is None:
        return []
    names = sorted(c.name for c in backups.iterdir() if c.is_dir() and not c.is_symlink())
    for name in names:
        doomed = root / slot_old_rel(name)
        os.replace(backups / name, doomed)
        shutil.rmtree(doomed)
    if not any(backups.iterdir()):
        backups.rmdir()
    return names
