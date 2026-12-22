"""Directional recovery of an open Journal (AD-6, AD-7; Story 2.7, LC-05, LC-09, LC-10). Caller holds the project lock.

`schemaVersion` 2 Journal, after `journal_format.check_trusted`:
- `PREPARED`: nothing outside the Transaction directory was touched yet: clean up only.
- `PREIMAGES_SAVED` … `FILES_WRITTEN`: backward. The Runtime first (the moved-away Runtime back in place, or a Runtime
  the Transaction installed removed), then every replaced file gets its preimage bytes back in one step (`atomic_write`)
  (its permissions stay those on disk; a file already equal is left alone), then created files
  (only those still holding the bytes the Transaction wrote, `createdHashes`; others are listed in `kept`) and
  created empty directories are removed. Epic 2 review HIGH 1: the Journal proves nothing (anyone can write it), so
  a file is put back or removed only where `recovery_policy` finds a Framework record (`recovery_proof`, read before
  anything moves), else kept and listed in `kept`, its preimage saved for the user (`kept_preimages`); only the Transaction this process just failed (`own_tx_id`) is
  followed as written. Every error is collected, none stops the others; with errors the Journal
  and preimages
  stay, the command stops with `INCOMPLETE_TRANSACTION` (exit 4) and the Envelope lists `recoveryErrors`.
- `LOCK_WRITTEN`, `COMMITTED`: forward: the Lock is the commit marker, so only finish and clean up: the Backup slot
  the Journal names (`backupSlot`, Story 2.9) is published and older slots pruned (`backup.publish_slot`, idempotent).
  A backward recovery never publishes or prunes a slot: its `slot-new-` directory is swept as an orphan.
Clean-up removes the Journal first, then `pre-<txId>/`, `runtime-pre-<txId>/`, `runtime-new-<txId>/`; leftovers of a
Transaction that died after its Journal was removed are swept whenever no Journal is open (under the lock).
alpha.1 Journals go to `recovery_legacy`.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Collection

from ..frameworkdata import open_journal_file
from ..kernel import InvalidError, UxuiError, fsync_dir, load_json, safe_inside, sha256_bytes
from .atomic_write import remove_write_temp, sweep_state_temps
from .backup import publish_slot
from .filestate import tree_file_hashes
from .journal_format import (
    JOURNAL_SCHEMA_VERSION,
    PREPARED,
    RUNTIME_INSTALL,
    check_trusted,
    is_forward,
    is_v2_journal,
)
from .kept_preimages import keep_preimage
from .journal_health import REPAIR_COMMAND
from .layout import ACTIVE_TX_REL, BACKUPS_DIR_REL, TX_DIR_REL, TX_WORK_PREFIXES, VENDOR_REL, preimage_dir_rel, runtime_new_rel, runtime_pre_rel
from .recovery_legacy import recover_legacy
from .recovery_policy import DELETE, KEEP, WRITE, created_decision, export_only, restore_decision
from .recovery_support import recovery_error, slot_retention
from .recovery_proof import ExportProof, read_ownership_proof, runtime_rel_trusted, trusted_digests
from .runtime_files import keep_foreign_files
from .restore import read_regular_file, regular_file, restore_file
from .zone import framework_zone

# Temp files `kernel.write_text` leaves when killed between create and rename (`.<name>.<hex>.tmp`).
_TMP_PREFIX, _TMP_SUFFIX = ".", ".tmp"


def recover_incomplete_transaction(project_root: Path, *, own_tx_id: str | None = None,
                                   digests: Collection[str] = (),
                                   export_proof: ExportProof | None = None) -> dict[str, Any] | None:
    """Recover the open Journal (if any) in its direction; None when there was none. Caller holds the lock.

    `own_tx_id`: the Transaction this process just failed (`journal.commit_transaction`); its Journal was written by
    this process, so its lists are followed as written. Any other Journal proves nothing (`recovery_policy`).
    `digests`: Runtime digests of the Trust catalog the command was given (`recovery_proof.trusted_digests`).
    `export_proof`: rebuilds `tokens export` outputs from a trusted Runtime tree (Story 6.8 follow-up; None: an
    export file the zone admits by name alone is always kept)."""
    active_path = open_journal_file(project_root)
    if not active_path.is_file():
        sweep_orphans(project_root)
        return None
    try:
        journal = load_json(active_path, rel=ACTIVE_TX_REL)
    except InvalidError as e:  # the one command that does not need the Journal's content
        raise InvalidError(f"{e}. The Transaction Journal is damaged; run `{REPAIR_COMMAND}`", reason_code=e.reason_code,
                           paths=[ACTIVE_TX_REL]) from e
    zone = framework_zone()
    if not is_v2_journal(journal):
        return recover_legacy(project_root, active_path, journal, zone, digests)
    report = _recover_v2(project_root, check_trusted(project_root, journal, zone), own_tx_id, digests, export_proof)
    sweep_orphans(project_root)
    return report


def sweep_orphans(root: Path) -> None:
    """Remove Transaction work directories and temp files no open Journal answers for (LC-10)."""
    tx_dir = safe_inside(root, TX_DIR_REL)
    if not tx_dir.is_dir() or open_journal_file(root).is_file():
        return
    sweep_state_temps(root)
    for child in tx_dir.iterdir():
        if child.is_dir() and not child.is_symlink() and child.name.startswith(TX_WORK_PREFIXES):
            shutil.rmtree(child)
        elif child.is_file() and child.name.startswith(_TMP_PREFIX) and child.name.endswith(_TMP_SUFFIX):
            child.unlink()


def _recover_v2(root: Path, journal: dict[str, Any], own_tx_id: str | None,
                digests: Collection[str], export_proof: ExportProof | None = None) -> dict[str, Any]:
    tx_id, state = journal["txId"], journal["state"]
    report: dict[str, Any] = {"recoveredTxId": tx_id, "previousState": state, "restored": [], "removed": [], "kept": [],
                              "direction": "forward" if is_forward(journal) else "backward",
                              "journalSchemaVersion": JOURNAL_SCHEMA_VERSION}
    if not is_forward(journal) and state != PREPARED:
        errors = _roll_back(root, journal, report, own=journal["txId"] == own_tx_id, digests=digests,
                            export_proof=export_proof)
        if errors:
            raise UxuiError("Recovery of the interrupted Transaction could not restore every file; fix the listed "
                            "paths (for example make them writable) and run the command again",
                            reason_code="INCOMPLETE_TRANSACTION", paths=sorted({e["path"] for e in errors}),
                            fields={"recoveryErrors": errors, "recovery": report})
    slot = journal.get("backupSlot")
    if is_forward(journal) and slot is not None:
        try:  # LOW 1: the retention of the config on disk, never the Journal's number
            publish_slot(root, slot["name"], slot_retention(root, slot["retention"]))
        except (OSError, UxuiError) as e:  # LOW 2: the Journal stays; the next run publishes the slot
            errors = [recovery_error(f"{BACKUPS_DIR_REL}/{slot['name']}", e)]
            raise UxuiError("Recovery of the committed Transaction could not publish its Backup slot; fix the listed "
                            "path and run the command again", reason_code="INCOMPLETE_TRANSACTION",
                            paths=[errors[0]["path"]], fields={"recoveryErrors": errors, "recovery": report}) from e
    clean_up(root, tx_id)
    return report


def _roll_back(root: Path, journal: dict[str, Any], report: dict[str, Any], *, own: bool,
               digests: Collection[str], export_proof: ExportProof | None = None) -> list[dict[str, str]]:
    tx_id = journal["txId"]
    errors: list[dict[str, str]] = []
    # Read before anything moves: what the Framework recorded writing (HIGH 1; the Journal itself proves nothing;
    # a Runtime tree only when trusted, security review of HIGH 1).
    # Story 6.8 follow-up: exports are rebuilt only when the Journal lists a file the zone admits by name alone.
    exports = any(export_only(rel) for rel in (*journal["replacedFiles"], *journal["createdFiles"]))
    proof = read_ownership_proof(root, (VENDOR_REL, runtime_pre_rel(tx_id), runtime_new_rel(tx_id)), digests=digests,
                                 export_proof=export_proof if exports else None)
    trusted = trusted_digests(digests)
    pre_ok = own or runtime_rel_trusted(root, runtime_pre_rel(tx_id), trusted)
    try:
        _restore_runtime(root, tx_id, journal["runtime"]["action"], report, restore_pre=pre_ok, keep=not own)
    except (OSError, UxuiError) as e:  # LOW 3: a symlinked `runtime-pre-` is SYMLINK_FORBIDDEN, collected
        errors.append(recovery_error(VENDOR_REL, e))
    for rel in (*journal["replacedFiles"], *journal["createdFiles"]):
        try:  # before the restores (same names) and before the created directories must be empty
            remove_write_temp(root, rel, tx_id)
        except (OSError, UxuiError) as e:
            errors.append(recovery_error(rel, e))
    for rel in journal["replacedFiles"]:
        try:
            pre = regular_file(root, f"{preimage_dir_rel(tx_id)}/{rel}")
            if pre is None:
                raise FileNotFoundError(f"preimage of {rel} is missing")
            data = read_regular_file(pre)
            target = safe_inside(root, rel)
            current = read_regular_file(target) if regular_file(root, rel) is not None else None
            if not own and not restore_decision(rel, current, data, proof):
                keep_preimage(root, tx_id, rel, data, report)
                report["kept"].append(rel)  # not a file the Framework recorded: never overwritten
                continue
            restore_file(target, data, tx_id)
            report["restored"].append(rel)
        except (OSError, UxuiError) as e:
            errors.append(recovery_error(rel, e))
    for rel in journal["createdFiles"]:
        try:
            target = safe_inside(root, rel)
            if not target.is_file() or target.is_symlink():
                continue
            current = read_regular_file(target)
            action, rest = (DELETE, None) if own else created_decision(rel, current, proof)
            if sha256_bytes(current) != journal["createdHashes"][rel] or action == KEEP:
                report["kept"].append(rel)  # not bytes the Framework can prove it wrote: never deleted
                continue
            if action == WRITE and rest is not None:
                restore_file(target, rest, tx_id)  # an instruction file: only its Managed block goes
                report["restored"].append(rel)
                continue
            target.unlink()
            report["removed"].append(rel)
        except (OSError, UxuiError) as e:
            errors.append(recovery_error(rel, e))
    for rel in sorted(journal["createdDirectories"], key=lambda d: d.count("/"), reverse=True):
        try:  # LOW 3: collected like every other recovery error
            d = safe_inside(root, rel)
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        except (OSError, UxuiError) as e:
            errors.append(recovery_error(rel, e))
    return errors


def _restore_runtime(root: Path, tx_id: str, action: str, report: dict[str, Any], *, restore_pre: bool,
                     keep: bool) -> None:
    """`restore_pre`: the Runtime in `runtime-pre-` is trusted; an untrusted one never replaces the installed Runtime
    (it is listed in `ignored` and removed with the work directories). `keep`: files in a Runtime about to go that are
    not its own are the user's and are moved out first (`runtime_files`); never needed for this process's own copy."""
    vendor = safe_inside(root, VENDOR_REL)
    moved_away = safe_inside(root, runtime_pre_rel(tx_id))
    if keep and vendor.exists() and (action == RUNTIME_INSTALL or moved_away.is_dir() and restore_pre):
        keep_foreign_files(root, tx_id, VENDOR_REL, report, known=tree_file_hashes(moved_away))
    if keep and moved_away.is_dir() and not restore_pre:
        keep_foreign_files(root, tx_id, runtime_pre_rel(tx_id), report, known=tree_file_hashes(vendor))
    if moved_away.is_dir() and not restore_pre:
        report.setdefault("ignored", []).append(runtime_pre_rel(tx_id))
    elif moved_away.is_dir():
        if vendor.exists():
            shutil.rmtree(vendor)
        vendor.parent.mkdir(parents=True, exist_ok=True)
        os.replace(moved_away, vendor)
        report["restored"].append(VENDOR_REL)
    elif action == RUNTIME_INSTALL and vendor.exists():
        shutil.rmtree(vendor)
        report["removed"].append(VENDOR_REL)
    new_copy = safe_inside(root, runtime_new_rel(tx_id))
    if new_copy.exists():
        shutil.rmtree(new_copy)


def clean_up(root: Path, tx_id: str) -> None:
    """Last step of a commit or recovery: remove the Journal, then the Transaction's work directories."""
    active = open_journal_file(root)
    active.unlink(missing_ok=True)
    if active.parent.is_dir():
        fsync_dir(active.parent)
    for rel in (preimage_dir_rel(tx_id), runtime_pre_rel(tx_id), runtime_new_rel(tx_id)):
        d = safe_inside(root, rel)
        if d.is_dir():
            shutil.rmtree(d)
