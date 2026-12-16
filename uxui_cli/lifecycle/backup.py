"""Backup slots kept by `update` and read by `rollback` (L-12, L-14; Story 2.6b: `slot_runtime_problem`;
Story 2.9: slots only from committed Transactions, retention from the config, one slot per version; FR-6, LC-07, LC-15).

Timing (AD-6, Story 2.9): `build_slot` copies the installed Runtime, its Lock and config into the Transaction directory
(`slot-new-<name>/`) under the project lock, before the Journal opens; the Journal names the slot (`backupSlot`).
`publish_slot` runs only after the Lock is written (`LOCK_WRITTEN`): it renames the complete slot into `backups/`,
then prunes. A failed or recovered-backward Transaction never publishes and never prunes: its `slot-new-` directory
is an orphan the sweep removes. A Transaction that died after `LOCK_WRITTEN` is finished by forward recovery, which
calls `publish_slot` again (idempotent). Each change to `backups/` is one rename (`fingerprint.writer_marker` sees it):
a published slot appears complete, a pruned one is renamed to `slot-old-<name>/` before it is deleted.
"""
from __future__ import annotations

import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Mapping

from ..frameworkdata import (
    DESCRIPTOR_NAME,
    is_legacy_lock,
    legacy_pin_holds,
    verify_installed_runtime_integrity,
    verify_locked_runtime,
    write_lock,
)
from ..kernel import fsync_dir, now_utc, safe_inside, sha256_bytes, write_json
from .layout import BACKUPS_DIR_REL, slot_new_rel, slot_old_rel
from .slot_descriptor import SLOT_META, descriptor_version, new_descriptor, read_descriptor

# Backup slot files inside a slot directory (alpha.1 names).
SLOT_VENDOR_DIR = "vendor_rulebook"
SLOT_LOCK = "lock.json"
SLOT_CONFIG = "design.config.json"

__all__ = ["SLOT_CONFIG", "SLOT_LOCK", "SLOT_META", "SLOT_VENDOR_DIR", "build_slot", "find_backup_for_version",
           "new_slot_name", "publish_slot", "slot_runtime_problem", "slot_versions", "slots_to_prune"]


def new_slot_name(version: str) -> str:
    """alpha.1 slot directory name `<time_ns>-<6 hex>-<version>` (Story 2.2 follow-up: chosen before planning)."""
    return f"{time.time_ns()}-{uuid.uuid4().hex[:6]}-{version}"


def build_slot(project_root: Path, old_lock: dict[str, Any], old_vendor: Path, old_cfg_bytes: bytes | None,
               slot_name: str) -> None:
    """Build the slot of the installed Runtime in `slot-new-<name>/` (inside the Transaction directory only)."""
    if safe_inside(project_root, f"{BACKUPS_DIR_REL}/{slot_name}").exists():
        raise FileExistsError(f"Backup slot already exists: {slot_name}")
    slot = safe_inside(project_root, slot_new_rel(slot_name))
    slot.mkdir(parents=True, exist_ok=False)
    shutil.copytree(old_vendor, slot / SLOT_VENDOR_DIR)
    write_lock(slot / SLOT_LOCK, old_lock)
    ver, cfg_sha = old_lock["runtimeVersion"], None
    if old_cfg_bytes is not None:
        (slot / SLOT_CONFIG).write_bytes(old_cfg_bytes)
        cfg_sha = sha256_bytes(old_cfg_bytes)
    write_json(slot / SLOT_META, new_descriptor(ver, cfg_sha, now_utc()))


def slots_to_prune(versions: Mapping[str, str | None], retention: int) -> list[str]:
    """Slot names to remove so that the newest `retention` slots remain, one per version (pure).

    `versions`: every slot (directory name -> descriptor `version`, None when unreadable). Names sort by age
    (`<time_ns>-…`). Newest first, a slot is kept while fewer than `retention` are kept and no newer kept slot has its
    version; a slot without a readable version never counts as a duplicate.
    """
    kept: list[str] = []
    seen: set[str] = set()
    doomed: list[str] = []
    for name in sorted(versions, reverse=True):
        ver = versions[name]
        if len(kept) >= retention or (ver is not None and ver in seen):
            doomed.append(name)
            continue
        kept.append(name)
        if ver is not None:
            seen.add(ver)
    return sorted(doomed)


def _slot_dirs(backups_root: Path) -> list[Path]:
    if not backups_root.is_dir():
        return []
    return sorted((d for d in backups_root.iterdir() if d.is_dir() and not d.is_symlink()), key=lambda d: d.name)


def slot_versions(project_root: Path) -> dict[str, str | None]:
    """Every published slot: directory name -> descriptor `version` (None when unreadable). Reads only."""
    return {d.name: descriptor_version(read_descriptor(d))
            for d in _slot_dirs(safe_inside(project_root, BACKUPS_DIR_REL))}


def publish_slot(project_root: Path, slot_name: str, retention: int) -> None:
    """Rename the built slot into `backups/` (when still pending), then prune. Only after the Lock is written."""
    backups_root = safe_inside(project_root, BACKUPS_DIR_REL)
    pending = safe_inside(project_root, slot_new_rel(slot_name))
    published = backups_root / slot_name
    if pending.is_dir() and not published.exists():
        backups_root.mkdir(parents=True, exist_ok=True)
        os.replace(pending, published)  # the complete slot appears in one rename
        fsync_dir(backups_root)
    if not published.is_dir():
        return  # nothing was built (no Runtime installed): nothing to publish, nothing pruned
    for name in slots_to_prune(slot_versions(project_root), retention):
        doomed = safe_inside(project_root, slot_old_rel(name))
        os.replace(backups_root / name, doomed)  # out of `backups/` in one rename, then deleted
        shutil.rmtree(doomed)
    fsync_dir(backups_root)


def find_backup_for_version(project_root: Path, target_version: str) -> Path | None:
    """Newest slot whose descriptor names exactly `target_version` (Story 2.9, LC-15: never the directory name)."""
    matches = [d for d in _slot_dirs(safe_inside(project_root, BACKUPS_DIR_REL))
               if descriptor_version(read_descriptor(d)) == target_version]
    return matches[-1] if matches else None


def slot_runtimes(project_root: Path) -> list[Path]:
    """Runtime tree of every retained slot, oldest first (A6-R1: they tell which preset an export was rendered with)."""
    return [d / SLOT_VENDOR_DIR for d in _slot_dirs(safe_inside(project_root, BACKUPS_DIR_REL))]


def slot_runtime_problem(vendor_dir: Path, lock: dict[str, Any]) -> str | None:
    """Why the slot's Runtime does not match the Pin of the slot's own Lock (None: it matches; Story 2.6b, LC-03).

    Reads only. `schemaVersion` 2 Lock: `verify_locked_runtime`, the one Runtime-vs-Lock check (AD-20 digest, then
    every file). alpha.1 Lock: the tree check, then its Pin `manifestSha256` must be the SHA-256 of the slot's
    `MANIFEST.json` bytes (`legacy_pin_holds`; Epic 2 review MEDIUM 4, Story 2.6b AC3).
    """
    if is_legacy_lock(lock):
        ok, why = verify_installed_runtime_integrity(vendor_dir, None)
        if ok and not legacy_pin_holds(lock, _file_sha256(vendor_dir / DESCRIPTOR_NAME)):
            ok, why = False, f"alpha.1 Pin {lock.get('manifestSha256')!r} is not the SHA-256 of {DESCRIPTOR_NAME}"
    else:
        ok, why = verify_locked_runtime(vendor_dir, lock)
    return None if ok else (why or "Runtime does not match the slot's Lock")


def _file_sha256(path: Path) -> str | None:
    """SHA-256 of a regular file's bytes (None: missing, a symlink or unreadable)."""
    if path.is_symlink() or not path.is_file():
        return None
    try:
        return sha256_bytes(path.read_bytes())
    except OSError:
        return None
