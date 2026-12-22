"""Recovery of a Journal an alpha.1 CLI left behind (no `schemaVersion`; Story 2.7 guard, Story 2.8 owns the rest).

An alpha.1 Journal has none of the `schemaVersion` 2 safeguards, so it is trusted less (AD-7):
- Guard (else `UNTRUSTED_JOURNAL`, exit 4, nothing touched): `txId` of alpha.1's form, every `touchedFiles` path in
  the fixed Framework zone (`zone.framework_zone`), no symlink component, every preimage present a regular file,
  `vendor-pre-<txId>/` a real directory.
- `PREPARED`: alpha.1 had written no file yet (it may have moved the Runtime): the Runtime is put back, files are
  not touched, then clean up.
- Later states: preimage bytes put back in one step (`restore.restore_file`, never `shutil.copy2`), only
  where `recovery_policy.restore_decision` allows it (a file the Framework recorded; else `kept`). A
  listed file without a preimage is deleted only when its bytes equal the hash the Framework recorded for it in the
  Ownership manifest (read before any preimage is restored); otherwise it is kept and listed in `kept`.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any, Collection

from ..kernel import ConflictError, UxuiError, safe_inside, sha256_file
from .atomic_write import remove_write_temp
from .filestate import tree_file_hashes
from .kept_preimages import keep_preimage
from .layout import VENDOR_REL, legacy_runtime_pre_rel, preimage_dir_rel
from .ownership import load_managed_manifest
from .ownership_class import MANAGED, classify
from .recovery_policy import export_only, restore_decision
from .recovery_proof import read_ownership_proof, runtime_rel_trusted, trusted_digests
from .runtime_files import keep_foreign_files
from .restore import read_regular_file, regular_file, restore_file
from .zone import FrameworkZone

LEGACY_JOURNAL_SCHEMA_VERSION = 1
# alpha.1 Journal state written before any file (the Runtime may already have been moved).
LEGACY_PREPARED = "PREPARED"
# alpha.1 `txId`: `uuid4().hex[:12]`.
LEGACY_TX_ID_RE = re.compile(r"^[0-9a-f]{12}$")


def check_legacy_trusted(root: Path, journal: Any, zone: FrameworkZone) -> list[str]:
    """The `touchedFiles` of a trusted alpha.1 Journal; else `UNTRUSTED_JOURNAL`. Reads only (Story 2.8: `doctor`)."""
    if not isinstance(journal, dict) or not LEGACY_TX_ID_RE.match(str(journal.get("txId", ""))):
        raise ConflictError("Untrusted Transaction Journal: not an alpha.1 Journal (no schemaVersion, bad txId); "
                            "nothing was recovered", reason_code="UNTRUSTED_JOURNAL")
    touched = journal.get("touchedFiles", [])
    if not isinstance(touched, list) or not all(isinstance(rel, str) for rel in touched):
        raise ConflictError("Untrusted Transaction Journal: touchedFiles is not a list of paths; nothing was recovered",
                            reason_code="UNTRUSTED_JOURNAL")
    bad = zone.outside(touched)
    for rel in touched:
        try:
            safe_inside(root, rel)
        except UxuiError:
            bad.append(rel)
    if bad:
        raise ConflictError("Untrusted Transaction Journal: it lists paths outside the Framework zone: "
                            + ", ".join(sorted(set(bad))) + "; nothing was recovered",
                            reason_code="UNTRUSTED_JOURNAL", paths=sorted(set(bad)))
    unsafe = []
    for rel in touched:
        try:
            regular_file(root, f"{preimage_dir_rel(journal['txId'])}/{rel}")
        except (UxuiError, OSError):
            unsafe.append(rel)
    try:
        backup = safe_inside(root, legacy_runtime_pre_rel(journal["txId"]))
        if backup.exists() and not backup.is_dir():
            unsafe.append(legacy_runtime_pre_rel(journal["txId"]))
    except UxuiError:
        unsafe.append(legacy_runtime_pre_rel(journal["txId"]))
    if unsafe:
        raise ConflictError("Untrusted Transaction Journal: a preimage is a symlink or not a regular file: "
                            + ", ".join(sorted(unsafe)) + "; nothing was recovered",
                            reason_code="UNTRUSTED_JOURNAL", paths=sorted(unsafe))
    return touched


def _recorded_manifest(root: Path) -> dict[str, Any]:
    """The Ownership manifest on disk (what the Framework recorded writing); empty when unreadable."""
    try:
        manifest = load_managed_manifest(root)
    except (UxuiError, OSError, UnicodeDecodeError):
        return {}  # nothing proven: every file without a preimage is kept
    files = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files, dict) or not all(isinstance(e, dict) and "sha256" in e for e in files.values()):
        return {}
    return manifest


def recover_legacy(root: Path, active_path: Path, journal: Any, zone: FrameworkZone,
                   digests: Collection[str] = ()) -> dict[str, Any] | None:
    touched = check_legacy_trusted(root, journal, zone)
    if journal.get("state") == "COMMITTED":
        active_path.unlink(missing_ok=True)
        return None

    tx_id = journal["txId"]
    preimage_dir = safe_inside(root, preimage_dir_rel(tx_id))
    report: dict[str, Any] = {"recoveredTxId": tx_id, "previousState": journal.get("state"), "restored": [],
                              "removed": [], "kept": [], "direction": "backward",
                              "journalSchemaVersion": LEGACY_JOURNAL_SCHEMA_VERSION}
    trusted = trusted_digests(digests)
    if journal.get("state") != LEGACY_PREPARED:
        _restore_legacy_files(root, tx_id, touched, report, trusted)
    if runtime_rel_trusted(root, legacy_runtime_pre_rel(tx_id), trusted) or not safe_inside(
            root, legacy_runtime_pre_rel(tx_id)).is_dir():
        _restore_legacy_runtime(root, tx_id, journal, report)
    else:  # a planted `vendor-pre-` never replaces the installed Runtime (security review of HIGH 1)
        report.setdefault("ignored", []).append(legacy_runtime_pre_rel(tx_id))
        keep_foreign_files(root, tx_id, legacy_runtime_pre_rel(tx_id), report,
                           known=tree_file_hashes(safe_inside(root, VENDOR_REL)))
        shutil.rmtree(safe_inside(root, legacy_runtime_pre_rel(tx_id)))
    if preimage_dir.is_dir():
        shutil.rmtree(preimage_dir, ignore_errors=True)
    active_path.unlink(missing_ok=True)
    return report


def _restore_legacy_files(root: Path, tx_id: str, touched: list[str], report: dict[str, Any],
                          digests: Collection[str]) -> None:
    manifest = _recorded_manifest(root)
    proof = read_ownership_proof(root, (VENDOR_REL, legacy_runtime_pre_rel(tx_id)), digests=digests)  # before moves
    for rel in touched:
        remove_write_temp(root, rel, tx_id)  # left by an earlier recovery that was killed
        target = safe_inside(root, rel)
        pre = regular_file(root, f"{preimage_dir_rel(tx_id)}/{rel}")  # no symlink component, regular file only
        if pre is not None:
            data = read_regular_file(pre)
            current = read_regular_file(target) if regular_file(root, rel) is not None else None
            if restore_decision(rel, current, data, proof):  # HIGH 1: only files the Framework recorded
                restore_file(target, data, tx_id)
                report["restored"].append(rel)
            else:
                keep_preimage(root, tx_id, rel, data, report)
                report["kept"].append(rel)
        elif target.is_file():
            # Story 6.8 follow-up: alpha.1 never exported tokens, so a file the zone admits by name alone is kept.
            if not export_only(rel) and classify(rel, sha256_file(target), manifest, ()) == MANAGED:
                target.unlink()
                report["removed"].append(rel)
            else:
                report["kept"].append(rel)  # the Framework cannot prove it wrote these bytes


def _restore_legacy_runtime(root: Path, tx_id: str, journal: dict[str, Any], report: dict[str, Any]) -> None:
    vendor_backup = safe_inside(root, legacy_runtime_pre_rel(tx_id))
    vendor_target = safe_inside(root, VENDOR_REL)
    if vendor_backup.is_dir():
        if vendor_target.exists():
            keep_foreign_files(root, tx_id, VENDOR_REL, report, known=tree_file_hashes(vendor_backup))
            shutil.rmtree(vendor_target)
        vendor_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(vendor_backup), str(vendor_target))
        report["restored"].append(VENDOR_REL)
    elif journal.get("vendorTouched") and not journal.get("hadPriorVendor") and vendor_target.exists():
        keep_foreign_files(root, tx_id, VENDOR_REL, report, known={})
        shutil.rmtree(vendor_target)
        report["removed"].append(VENDOR_REL)
