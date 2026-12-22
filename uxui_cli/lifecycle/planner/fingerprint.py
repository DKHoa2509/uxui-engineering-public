"""Fingerprint check of a plan's snapshot, re-read under the project lock (AD-6, Story 2.6a, LC-03).

`stale_paths` re-reads every part the snapshot captured (paths, directories, config, Runtime tree,
Backup slots) and returns the project-relative paths whose state differs. The Transaction directory
itself is skipped: taking the lock creates it and its lock file, and the Journal is handled by recovery.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from ...frameworkdata import LOCK_REL
from ...kernel import safe_inside
from ..filestate import read_file_state, tree_file_hashes
from ..layout import ACTIVE_TX_REL, BACKUPS_DIR_REL, TX_DIR_REL, VENDOR_REL
from ..runtime_files import read_runtime_tree
from .instruction_links import read_instruction_link
from .snapshot import CONFIG_REL, Snapshot, parent_dirs


def _lock_owned(rel: str) -> bool:
    """Paths `project_lock` creates or recovery owns: the Transaction directory and the directories above it."""
    return rel == TX_DIR_REL or rel.startswith(TX_DIR_REL + "/") or rel in parent_dirs(TX_DIR_REL + "/x")


def _changed_tree(prefix: str, before: dict[str, str], after: dict[str, str]) -> list[str]:
    return [f"{prefix}/{rel}" for rel in sorted(before.keys() | after.keys()) if before.get(rel) != after.get(rel)]


def stale_paths(snap: Snapshot) -> list[str]:
    """Sorted paths whose state on disk differs from `snap`; empty when the plan is still current."""
    root = snap.root
    changed: set[str] = set()
    for rel, state in snap.files.items():
        if not _lock_owned(rel) and read_file_state(root, rel) != state:
            changed.add(rel)
    for rel, target in snap.instruction_links.items():  # Story 2.13: an accepted instruction-file symlink
        if not (root / rel).is_symlink() or read_instruction_link(root, rel) != target:
            changed.add(rel)
    for rel, existed in snap.dirs.items():
        if not _lock_owned(rel) and safe_inside(root, rel).is_dir() != existed:
            changed.add(rel)
    if snap.config_captured and read_file_state(root, CONFIG_REL) != snap.config_state:
        changed.add(CONFIG_REL)
    if snap.runtime_captured:
        vendor = safe_inside(root, VENDOR_REL)
        if vendor.is_dir() != snap.runtime_present:
            changed.add(VENDOR_REL)
        now_tree = read_runtime_tree(vendor)
        changed.update(_changed_tree(VENDOR_REL, dict(snap.runtime_tree.files), dict(now_tree.files)))
        changed.update(f"{VENDOR_REL}/{rel}".rstrip("/") for rel in {*now_tree.others} ^ {*snap.runtime_tree.others})
    if snap.slots_captured:
        backups = safe_inside(root, BACKUPS_DIR_REL)
        now = {d.name: tuple(f"{BACKUPS_DIR_REL}/{d.name}/{rel}" for rel in tree_file_hashes(d))
               for d in sorted(c for c in backups.iterdir() if c.is_dir())} if backups.is_dir() else {}
        for name in sorted(now.keys() | snap.backup_slots.keys()):
            if now.get(name) != snap.backup_slots.get(name):
                changed.add(f"{BACKUPS_DIR_REL}/{name}")
    return sorted(changed)


@dataclass(frozen=True)
class WriterMarker:
    """What a concurrent Transaction always changes: the open Journal exists, or the Lock is replaced; and
    `backups/` (a Backup slot published or pruned: one rename each, `backup.publish_slot`, Story 2.9)."""

    journal_open: bool
    lock_stat: tuple[int, int, int] | None
    backups_stat: tuple[int, int, int] | None


def _stat(path: Path) -> tuple[int, int, int] | None:
    """(inode, size, mtime) of `path`, None when it is missing."""
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return None
    return (st.st_ino, st.st_size, st.st_mtime_ns)


def writer_marker(root: Path) -> WriterMarker:
    """Read without writing: open Journal present, (inode, size, mtime) of the Lock file and of `backups/`."""
    return WriterMarker((root / ACTIVE_TX_REL).is_file(), _stat(root / LOCK_REL), _stat(root / BACKUPS_DIR_REL))


def writer_overlapped(before: WriterMarker, after: WriterMarker) -> bool:
    """Whether another Transaction may have run while this command took its snapshot."""
    return (before.journal_open or after.journal_open or before.lock_stat != after.lock_stat
            or before.backups_stat != after.backups_stat)
