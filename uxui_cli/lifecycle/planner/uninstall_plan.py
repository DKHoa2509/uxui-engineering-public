"""Pure planner of `uninstall` (L-13; AD-6, AD-8; Story 2.2).

alpha.1 logic of `uninstall_project`: remove ONLY unchanged managed files/blocks and the Runtime; keep
user config, user files, modified files and evidence. Ownership of each file comes from `classify`.
Story 2.13 (FR-8, LC-10): the directories the Framework created that are empty once those files are gone are
removed too (`directoriesToRemove`); Backup slots stay unless `--purge-backups` (`backupSlotsToRemove`).
Story 6.8 follow-up: a file the zone admits by its export file name alone is removed only when its bytes equal an
export rebuilt from the trusted Runtime (`export_trust`); else it is kept and listed in `retainedModifiedFiles`.
"""
from __future__ import annotations

from typing import Any, Collection, Mapping

from ...frameworkdata import LOCK_REL
from ..ownership_class import MANAGED, MODIFIED_MANAGED, classify
from ..managed_block import remove_managed_block
from ..relpath import is_safe_rel
from ..layout import TX_LOCK_REL, VENDOR_REL
from ..ownership import MANAGED_MANIFEST_REL, SOURCE_RUNTIME, is_legacy_managed_manifest
from .blocks import blocks_through_links, guard_instruction_files
from .export_trust import unproven_exports
from .operations import with_operations
from .collisions import guard_foreign_runtime_files
from .snapshot import Snapshot, parent_dirs
from .write_plan import WritePlan

# alpha.1 `retainedCustomerData` list, in its Envelope order.
RETAINED_CUSTOMER_PATHS = (
    "design.config.json",
    ".uxui/project-context.md",
    "governance/exceptions.json",
    "testing/performance-budget.json",
    "testing/support-matrix.json",
)


def uninstall_capture_paths(snap: Snapshot) -> list[str]:
    """Paths `plan_uninstall` reads, in alpha.1 read order."""
    m = snap.manifest
    return [*sorted(m.get("files", {})), *sorted(m.get("managedBlocks", {})), *RETAINED_CUSTOMER_PATHS]


def uninstall_dir_candidates(snap: Snapshot) -> list[str]:
    """Directories the Framework created (AD-8): the Ownership manifest's `directories`, and every directory above
    a Runtime Projection the manifest lists. An alpha.1 manifest records no directories: then the directories above
    its Projections and above the Runtime count (LC-10). `.uxui/` and the Transaction directory never do: the lock
    file of the apply lives there."""
    m = snap.manifest
    found = set(m.get("directories", []))
    for rel, meta in m.get("files", {}).items():
        if meta.get("source", SOURCE_RUNTIME) == SOURCE_RUNTIME:
            found.update(parent_dirs(rel))
    if is_legacy_managed_manifest(m):
        found.update(parent_dirs(VENDOR_REL))
    kept = set(parent_dirs(TX_LOCK_REL))
    return sorted(d for d in found if is_safe_rel(d) and d != VENDOR_REL
                  and not any(d == k or d.startswith(k + "/") for k in kept))


def _empty_after(snap: Snapshot, gone: set[str]) -> list[str]:
    """Candidate directories holding nothing but `gone` paths and other such directories, deepest first."""
    removable: list[str] = []
    for d in sorted(snap.dir_entries, key=lambda r: (-r.count("/"), r)):
        names = snap.dir_entries[d]
        if names is not None and all(f"{d}/{n}" in gone for n in names):
            gone.add(d)
            removable.append(d)
    return removable


def _nothing_installed(snap: Snapshot, *, apply: bool, purge_backups: bool) -> WritePlan:
    """The plan without a Lock (an interrupted Transaction is open, or was just recovered): nothing records what the
    Framework installed, so nothing is planned for removal. The apply recovers first, then plans again."""
    slots = sorted(snap.backup_slots) if purge_backups else []
    envelope: dict[str, Any] = {
        "action": "uninstall", "applied": apply, "projectRoot": str(snap.root), "managedFilesToRemove": [],
        "managedBlocksToStrip": [], "vendorRemoved": False, "retainedModifiedFiles": [],
        "retainedCustomerData": [rel for rel in RETAINED_CUSTOMER_PATHS if snap.file(rel).exists],
        "directoriesToRemove": [], "backupSlotsToRemove": slots,
        "planOperations": {"create": [], "replace": [], "delete": [f for s in slots for f in sorted(snap.backup_slots[s])]},
        "note": ("There is no Lock: an interrupted Transaction is recovered first. If that brings the installation back, "
                 "it is then uninstalled; otherwise nothing is installed any more"),
    }
    return WritePlan(tx_kind="uninstall", envelope=envelope, staged_vendor=None, file_writes={}, file_deletes=[],
                     new_lock=None, new_managed=None, purge_backups=purge_backups, nothing_installed=True)


def plan_uninstall(snap: Snapshot, *, seeded: Collection[str], apply: bool, purge_backups: bool = False,
                   payload_files: Mapping[str, str] | None = None) -> WritePlan:
    """`payload_files`: files of the CLI's own Runtime, which name the Framework's when the installed descriptor cannot."""
    if snap.lock is None and not snap.file(LOCK_REL).exists:
        return _nothing_installed(snap, apply=apply, purge_backups=purge_backups)
    managed = snap.manifest
    # Story 2.4: an instruction file that is not UTF-8 or has ambiguous markers stops uninstall; no block is
    # removed in part.
    guard_instruction_files(snap, managed.get("managedBlocks", {}))
    guard_foreign_runtime_files(snap, payload_files or {})
    to_delete: list[str] = []
    retained_modified: list[str] = []
    block_updates: dict[str, bytes] = {}
    block_deletes: list[str] = []

    for rel in sorted(managed.get("files", {})):
        st = snap.file(rel)
        if not st.is_file:
            continue
        cls = classify(rel, st.sha256, managed, seeded, data=st.data)  # Story 8.7: line endings only is unchanged
        if cls == MANAGED and not unproven_exports(snap, [rel]):  # Story 6.8 follow-up: hash alone proves nothing
            to_delete.append(rel)
        elif cls == MANAGED:
            retained_modified.append(rel)
        elif cls == MODIFIED_MANAGED:
            retained_modified.append(rel)

    for rel, meta in sorted(blocks_through_links(managed.get("managedBlocks", {}), snap.instruction_links).items()):
        data = snap.file(rel).data
        if data is None:
            continue
        new_bytes, removed = remove_managed_block(data, rel=rel, marker_id=meta["markerId"],
                                                expected_block_sha=meta["blockSha256"])
        if not removed:
            retained_modified.append(f"{rel}#{meta['markerId']}")
        elif new_bytes is None:
            block_deletes.append(rel)
        else:
            block_updates[rel] = new_bytes

    retained_customer = [rel for rel in RETAINED_CUSTOMER_PATHS if snap.file(rel).exists]
    file_deletes = to_delete + block_deletes + [MANAGED_MANIFEST_REL]
    gone = {*file_deletes, LOCK_REL, *([VENDOR_REL] if snap.runtime_present else [])}
    remove_dirs = _empty_after(snap, gone)
    envelope: dict[str, Any] = {
        "action": "uninstall",
        "applied": apply,
        "projectRoot": str(snap.root),
        "managedFilesToRemove": sorted(to_delete + block_deletes),
        "managedBlocksToStrip": sorted(block_updates.keys()),
        "vendorRemoved": snap.runtime_present,
        "retainedModifiedFiles": sorted(retained_modified),
        "retainedCustomerData": retained_customer,
        "directoriesToRemove": sorted(remove_dirs),
        "backupSlotsToRemove": sorted(snap.backup_slots) if purge_backups else [],
    }
    return with_operations(snap, WritePlan(
        tx_kind="uninstall", envelope=envelope, staged_vendor=None, file_writes=block_updates,
        file_deletes=file_deletes, new_lock=None, new_managed=None, remove_dirs=tuple(remove_dirs),
        purge_backups=purge_backups))
