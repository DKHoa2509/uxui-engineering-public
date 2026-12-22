"""Journaled commit of a lifecycle Transaction (AD-6, AD-7; Story 2.7: Journal `schemaVersion` 2).

States in order, each written atomically by `kernel.write_json` (temp file, fsync, rename, directory fsync):
`PREPARED` (Journal lists created and replaced files) → preimages copied, `pre-<txId>/.complete` written →
`PREIMAGES_SAVED` → new Runtime copied to `runtime-new-<txId>/`, old one moved to `runtime-pre-<txId>/`, new one
renamed into place (or the Runtime moved away on uninstall) → `RUNTIME_SWAPPED` → files written and deleted →
`FILES_WRITTEN` → Ownership manifest, postconditions (Story 2.6b), Lock (the commit marker) → `LOCK_WRITTEN` →
Backup slot published and older slots pruned (Story 2.9, AD-6: only after the Lock; forward recovery redoes it) →
`COMMITTED` → `recovery.clean_up` removes the Journal, then the work directories. A failure before `LOCK_WRITTEN` rolls
back to the preimages (`recovery`). Every path the Transaction touches must lie in the Framework zone.
"""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Any

from ..frameworkdata import LOCK_REL, delete_lock, lock_file, open_journal_file, write_lock
from ..kernel import UxuiError, dump_json, now_utc, safe_inside, sha256_bytes, write_json
from .atomic_write import replace_file
from .backup import publish_slot
from .journal_format import (
    COMMITTED,
    FILES_WRITTEN,
    LOCK_WRITTEN,
    PREIMAGES_SAVED,
    PREPARED,
    RUNTIME_INSTALL,
    RUNTIME_NONE,
    RUNTIME_REMOVE,
    RUNTIME_REPLACE,
    RUNTIME_SWAPPED,
    new_journal,
    write_preimage_marker,
)
from .layout import VENDOR_REL, preimage_dir_rel, runtime_new_rel, runtime_pre_rel
from .ownership import MANAGED_MANIFEST_REL, save_managed_manifest
from .postcondition import check_postconditions
from .recovery import clean_up, recover_incomplete_transaction
from .zone import framework_zone

# Test hook (`inject_crash_stage`): a state name stops the process right after the Journal reaches it; this value
# stops it while the new Runtime is being copied (after its first file).
CRASH_MID_RUNTIME_COPY = "RUNTIME_COPY"


class InjectedCrash(RuntimeError):
    """Raised by the test hook; the Journal is left as a killed process would leave it."""


def _crash_if(inject: str | None, stage: str) -> None:
    if inject == stage:
        raise InjectedCrash(f"Injected crash at {stage}")


def _parents_missing(root: Path, rel: str) -> list[str]:
    parts = rel.split("/")[:-1]
    return ["/".join(parts[:i]) for i in range(1, len(parts) + 1) if not safe_inside(root, "/".join(parts[:i])).is_dir()]


def _planned_bytes(rel: str, writes: dict[str, bytes], managed: dict[str, Any] | None,
                   lock: dict[str, Any] | None) -> bytes:
    """The bytes the commit will write at `rel` (`kernel.write_json` writes `dump_json` as UTF-8, LF)."""
    if rel in writes:
        return writes[rel]
    doc = managed if rel == MANAGED_MANIFEST_REL else lock
    return dump_json(doc).encode("utf-8")


def _runtime_action(tx_kind: str, staged_vendor: Path | None, had_prior: bool) -> str:
    if staged_vendor is not None:
        return RUNTIME_REPLACE if had_prior else RUNTIME_INSTALL
    return RUNTIME_REMOVE if tx_kind == "uninstall" and had_prior else RUNTIME_NONE


def _copy_runtime(staged: Path, dest: Path, inject: str | None) -> None:
    def copy(src: str, dst: str) -> Any:
        result = shutil.copy2(src, dst)
        _crash_if(inject, CRASH_MID_RUNTIME_COPY)
        return result

    shutil.copytree(staged, dest, copy_function=copy)


def commit_transaction(
    project_root: Path,
    *,
    tx_kind: str,
    staged_vendor: Path | None,
    file_writes: dict[str, bytes],
    file_deletes: list[str],
    new_lock: dict[str, Any] | None,
    new_managed: dict[str, Any] | None,
    backup_slot: dict[str, Any] | None = None,
    inject_crash_stage: str | None = None,
) -> dict[str, Any]:
    """Journaled multi-file commit; the Lock is written LAST as the commit marker (AD-7).

    `backup_slot` (`{name, retention}`, Story 2.9): a slot already built in `slot-new-<name>/`; the Journal names it
    and it is published (then older slots pruned) only after `LOCK_WRITTEN`.
    """
    root = project_root
    tx_id = uuid.uuid4().hex[:12]
    will_write = set(file_writes) | ({MANAGED_MANIFEST_REL} if new_managed is not None else set()) | (
        {LOCK_REL} if new_lock is not None else set())
    touched = sorted(will_write | set(file_deletes) | {MANAGED_MANIFEST_REL, LOCK_REL})
    replaced = [rel for rel in touched if safe_inside(root, rel).is_file()]
    created = {rel: sha256_bytes(_planned_bytes(rel, file_writes, new_managed, new_lock))
               for rel in touched if rel in will_write and rel not in replaced}
    vendor = safe_inside(root, VENDOR_REL)
    had_prior = vendor.is_dir()
    action = _runtime_action(tx_kind, staged_vendor, had_prior)
    created_dirs = {d for rel in created for d in _parents_missing(root, rel)}
    if action == RUNTIME_INSTALL:
        created_dirs |= set(_parents_missing(root, VENDOR_REL))
    outside = framework_zone().outside([*created, *replaced])
    if outside:
        raise UxuiError("Refusing to commit: the plan touches paths outside the Framework zone: " + ", ".join(outside),
                        reason_code="INTERNAL_ERROR", paths=outside)

    active = open_journal_file(root)
    journal = new_journal(tx_id, tx_kind, now_utc(), created=created, replaced=replaced,
                          created_dirs=sorted(created_dirs), runtime_action=action, runtime_had_prior=had_prior,
                          backup_slot=backup_slot)

    def advance(state: str, **extra: Any) -> None:
        journal.update(state=state, **extra)
        write_json(active, journal)
        _crash_if(inject_crash_stage, state)

    committed = {"txId": tx_id, "state": COMMITTED, "filesWritten": sorted(file_writes.keys()),
                 "filesDeleted": sorted(file_deletes)}
    locked = False

    try:
        advance(PREPARED)
        pre_dir = safe_inside(root, preimage_dir_rel(tx_id))
        pre_dir.mkdir(parents=True, exist_ok=True)
        hashes: dict[str, str] = {}
        for rel in replaced:
            data = safe_inside(root, rel).read_bytes()
            dst = pre_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            hashes[rel] = sha256_bytes(data)
        write_preimage_marker(root, tx_id, hashes)  # before PREIMAGES_SAVED (AD-7)
        advance(PREIMAGES_SAVED)

        _swap_runtime(root, tx_id, staged_vendor, action, inject_crash_stage)
        advance(RUNTIME_SWAPPED)

        for rel, data in sorted(file_writes.items()):
            p = safe_inside(root, rel)
            replace_file(p, data, tx_id)  # one step: a killed process never leaves half a file
        for rel in file_deletes:
            p = safe_inside(root, rel)
            if p.is_file():
                p.unlink()
        advance(FILES_WRITTEN)

        if new_managed is not None:
            save_managed_manifest(root, new_managed)
        # Story 2.6b (AD-6, LC-03): the Lock pins only what is on disk; a failure rolls back below (old Lock kept).
        check_postconditions(root, new_lock=new_lock, new_managed=new_managed, written=file_writes.keys())
        lock_path = lock_file(root)
        if new_lock is not None:
            write_lock(lock_path, new_lock)
        elif tx_kind == "uninstall":
            delete_lock(lock_path)
        advance(LOCK_WRITTEN)
        locked = True
        if backup_slot is not None:
            publish_slot(root, backup_slot["name"], backup_slot["retention"])
        advance(COMMITTED, committedAt=now_utc())
        clean_up(root, tx_id)
        return committed
    except BaseException as exc:
        if inject_crash_stage:
            raise  # a killed process recovers nothing; the next write command does, under the lock
        _recover_after(root, exc, tx_id)
        if locked and isinstance(exc, Exception):
            return committed  # Epic 2 review LOW 2: after the Lock, forward recovery finished the commit
        raise


def _swap_runtime(root: Path, tx_id: str, staged: Path | None, action: str, inject: str | None) -> None:
    vendor = safe_inside(root, VENDOR_REL)
    if action in (RUNTIME_INSTALL, RUNTIME_REPLACE):
        assert staged is not None
        new_copy = safe_inside(root, runtime_new_rel(tx_id))
        _copy_runtime(staged, new_copy, inject)
        if action == RUNTIME_REPLACE:
            vendor.replace(safe_inside(root, runtime_pre_rel(tx_id)))
        vendor.parent.mkdir(parents=True, exist_ok=True)
        new_copy.replace(vendor)
    elif action == RUNTIME_REMOVE:
        vendor.replace(safe_inside(root, runtime_pre_rel(tx_id)))


def _recover_after(root: Path, exc: BaseException, tx_id: str) -> None:
    """Roll the failed Transaction back now (its own Journal: lists followed as written); a recovery that cannot
    finish is the error the caller sees."""
    try:
        recover_incomplete_transaction(root, own_tx_id=tx_id)
    except UxuiError as rec_err:
        raise rec_err from exc
