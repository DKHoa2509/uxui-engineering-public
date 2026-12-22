"""Read-only snapshot of a Consumer repo taken before a write command plans (AD-6, Story 2.2).

The readers here are the only IO of the snapshot step; they never write. A pure planner gets the
resulting `Snapshot` and looks paths up with `Snapshot.file`, which fails for a path never captured.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Iterable, Mapping

from ...config import ensure_config_object
from ...frameworkdata import LOCK_REL, lock_file, read_lock
from ...kernel import load_json, safe_inside
from ..backup import slot_versions
from ..filestate import FileState, file_state_of, read_file_state, read_presence_state, tree_file_hashes
from ..layout import ACTIVE_TX_REL, BACKUPS_DIR_REL, TX_IGNORE_REL, TX_LOCK_REL, VENDOR_REL
from ..relpath import is_safe_rel
from ..runtime_files import RuntimeTree, pinned_file_hashes, read_runtime_tree
from ..ownership import MANAGED_MANIFEST_REL, empty_managed_manifest, load_managed_manifest
from .manifest_guard import require_valid_manifest
from .instruction_links import INSTRUCTION_FILE_RELS, read_instruction_link

CONFIG_REL = "design.config.json"
# Files every apply may change besides the plan's own writes: Lock, Ownership manifest, Transaction lock file and
# (Story 2.8) the Transaction directory's ignore file.
TX_FILE_RELS = (LOCK_REL, MANAGED_MANIFEST_REL, TX_LOCK_REL, TX_IGNORE_REL)
# Captured by presence only, never read: on Windows `project_lock` holds a mandatory `msvcrt.locking` byte-range lock
# on this file, so another handle (this process re-planning under the lock, or a second process) cannot read it.
# Its byte is a placeholder; planning needs only whether it exists (`plan_operations`).
PRESENCE_ONLY_RELS = frozenset({TX_LOCK_REL})


@dataclass(frozen=True)
class Snapshot:
    """Lock, config, Ownership manifest and the captured paths of one project root."""

    root: Path
    config_state: FileState = field(default_factory=lambda: file_state_of(CONFIG_REL, None))
    config: dict[str, Any] | None = None
    lock: dict[str, Any] | None = None
    manifest: dict[str, Any] = field(default_factory=empty_managed_manifest)
    files: Mapping[str, FileState] = field(default_factory=dict)
    runtime_present: bool = False
    # Story 2.2 follow-up: Runtime files (path under `vendor/rulebook/` -> SHA-256) and Backup slots
    # (slot directory name -> project-relative files), for the `planOperations` Envelope field.
    runtime_files: Mapping[str, str] = field(default_factory=dict)
    # The same tree with what its descriptor lists and the entries that are no regular file (`collisions`).
    runtime_tree: RuntimeTree = field(default_factory=RuntimeTree)
    backup_slots: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    # Story 2.9: the version each Backup slot's descriptor names (None: unreadable), for the slots `update` prunes.
    backup_slot_versions: Mapping[str, str | None] = field(default_factory=dict)
    # Story 2.3: whether each directory above a captured path exists (for the manifest's `directories`).
    dirs: Mapping[str, bool] = field(default_factory=dict)
    # AD-6: the snapshot records an open Journal; dry-run cites it as an `INCOMPLETE_TRANSACTION` warning (Story 2.6a).
    open_journal: bool = False
    # Story 2.6a: which optional parts were read, so the fingerprint re-reads exactly those under the lock.
    config_captured: bool = False
    runtime_captured: bool = False
    slots_captured: bool = False
    # Story 2.13 (LC-18): Host instruction file -> the instruction file its accepted symlink points at. The link is
    # never captured as a file (a planner asking for it fails), its target is.
    instruction_links: Mapping[str, str] = field(default_factory=dict)
    # Story 2.13 (LC-10): names inside each listed directory (None: missing, not a directory, or under a symlink).
    dir_entries: Mapping[str, tuple[str, ...] | None] = field(default_factory=dict)
    # Story 6.8 follow-up: SHA-256 of the exports rebuilt from the trusted installed Runtime (`export_trust`).
    export_hashes: frozenset[str] = frozenset()

    def file(self, rel: str) -> FileState:
        """Captured state of `rel`; a planner asking for a path the command did not capture is a bug."""
        try:
            return self.files[rel]
        except KeyError as e:
            raise LookupError(f"{rel} was not captured in the snapshot") from e

    def dir_exists(self, rel: str) -> bool:
        """Whether directory `rel` existed; asking for a directory the command did not capture is a bug."""
        try:
            return self.dirs[rel]
        except KeyError as e:
            raise LookupError(f"directory {rel} was not captured in the snapshot") from e


def parent_dirs(rel: str) -> list[str]:
    """Every directory above `rel`, outermost first (`a/b/c.md` -> `a`, `a/b`)."""
    parts = rel.split("/")[:-1]
    return ["/".join(parts[:i]) for i in range(1, len(parts) + 1)]


def take_snapshot(root: Path, *, lock: bool = False, config: bool = True, manifest: bool = True) -> Snapshot:
    """Read the Lock (when asked), the config and the Ownership manifest, in alpha.1 read order."""
    lock_obj = read_lock(lock_file(root), rel=LOCK_REL) if lock else None
    cfg_state = file_state_of(CONFIG_REL, None)
    cfg_obj = None
    if config:
        cfg_path = safe_inside(root, CONFIG_REL)
        if cfg_path.is_file():
            cfg_obj = ensure_config_object(load_json(cfg_path, rel=CONFIG_REL))  # Story 2.12 (LC-14): `CONFIG_INVALID`, exit 2
            cfg_state = file_state_of(CONFIG_REL, cfg_path.read_bytes())
    snap = Snapshot(root=root, config_state=cfg_state, config=cfg_obj, lock=lock_obj,
                    open_journal=(root / ACTIVE_TX_REL).is_file(), config_captured=config)
    snap = with_paths(snap, TX_FILE_RELS)
    if lock:
        # Alpha.6 R2: the plan's Lock is never older than the bytes the fingerprint compares, so a commit between the
        # two reads makes the plan stale; with the first read alone it went unseen and an update could downgrade.
        snap = replace(snap, lock=read_lock(lock_file(root), rel=LOCK_REL))
    return with_manifest(snap) if manifest else snap


def with_manifest(snap: Snapshot) -> Snapshot:
    """Story 2.13: the repo-editable manifest is checked before any write command plans from it (both snapshots of
    `init`, `update`, `rollback`, `uninstall`): schema and safe paths, else `MALFORMED_MANIFEST`."""
    manifest = load_managed_manifest(snap.root)
    require_valid_manifest(manifest)
    return replace(snap, manifest=manifest)


def with_paths(snap: Snapshot, paths: Iterable[str]) -> Snapshot:
    """Capture `paths` (in order; one read per path) into the snapshot."""
    files = dict(snap.files)
    links = dict(snap.instruction_links)
    rels = list(paths)
    for rel in rels:
        if rel in files or rel in links:
            continue
        target = read_instruction_link(snap.root, rel) if rel in INSTRUCTION_FILE_RELS else None
        if target is not None:
            links[rel] = target
            if target not in files:
                files[target] = read_file_state(snap.root, target)
            continue
        files[rel] = read_presence_state(snap.root, rel) if rel in PRESENCE_ONLY_RELS else read_file_state(snap.root, rel)
    return with_dirs(replace(snap, files=files, instruction_links=links), [d for rel in rels for d in parent_dirs(rel)])


def with_dirs(snap: Snapshot, dirs: Iterable[str]) -> Snapshot:
    """Capture whether each of `dirs` (and every directory above it) exists."""
    known = dict(snap.dirs)
    for d in dirs:
        for rel in [*parent_dirs(d), d]:
            if rel not in known:
                known[rel] = safe_inside(snap.root, rel).is_dir()
    return replace(snap, dirs=known)


def with_runtime_presence(snap: Snapshot) -> Snapshot:
    """Whether the Runtime directory exists, and the hash of every file in it."""
    vendor = safe_inside(snap.root, VENDOR_REL)
    tree = read_runtime_tree(vendor)
    snap = with_dirs(snap, [VENDOR_REL])
    return replace(snap, runtime_present=vendor.is_dir(), runtime_tree=tree, runtime_captured=True,
                   runtime_files=pinned_file_hashes(vendor, tree.files, snap.lock))


def with_backup_slots(snap: Snapshot) -> Snapshot:
    """Every Backup slot directory and its files (project-relative), for the slots `update` prunes."""
    backups = safe_inside(snap.root, BACKUPS_DIR_REL)
    slots: dict[str, tuple[str, ...]] = {}
    if backups.is_dir():
        for d in sorted(c for c in backups.iterdir() if c.is_dir()):
            slots[d.name] = tuple(f"{BACKUPS_DIR_REL}/{d.name}/{rel}" for rel in tree_file_hashes(d))
    return replace(snap, backup_slots=slots, backup_slot_versions=slot_versions(snap.root), slots_captured=True)


def _real_dir_entries(root: Path, rel: str) -> tuple[str, ...] | None:
    """Sorted names in directory `rel`; None when it is unsafe (`is_safe_rel`), missing, not a directory or reached
    through a symlink."""
    if not is_safe_rel(rel):
        return None
    cur = root
    for part in rel.split("/"):
        cur = cur / part
        if cur.is_symlink() or not cur.is_dir():
            return None
    return tuple(sorted(c.name for c in cur.iterdir()))


def with_dir_entries(snap: Snapshot, dirs: Iterable[str]) -> Snapshot:
    """Story 2.13: the names inside each of `dirs` (what `uninstall` needs to tell which ones end up empty)."""
    known = dict(snap.dir_entries)
    for d in dirs:
        if d not in known:
            known[d] = _real_dir_entries(snap.root, d)
    return replace(snap, dir_entries=known)
