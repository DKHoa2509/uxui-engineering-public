"""`planOperations`: every path an apply creates, replaces or deletes (Story 2.2 follow-up, AC1 of Story 2.2).

Pure: computed from the `Snapshot` and the `WritePlan` only. Covers the plan's file writes and deletes (and, Story
5.6, the seeded drafts created after the commit),
the Lock, the Ownership manifest, the Runtime files under `vendor/rulebook/`, the Backup slot `update`
keeps (and the old slots it prunes) and the Transaction lock file. Journal files are not listed: the
commit creates and removes them. A path is `replace` only when its bytes change. The lists describe the
snapshot the plan was made from; an open Journal the apply recovers first is reported in `recovery`.
"""
from __future__ import annotations

from typing import Any

from ...frameworkdata import LOCK_REL
from ...kernel import dump_json, sha256_bytes
from ..backup import SLOT_CONFIG, SLOT_LOCK, SLOT_META, SLOT_VENDOR_DIR, slots_to_prune
from ..layout import BACKUPS_DIR_REL, TX_IGNORE_REL, TX_LOCK_REL, VENDOR_REL
from ..ownership import MANAGED_MANIFEST_REL
from ..txdir import TX_IGNORE_TEXT
from .snapshot import CONFIG_REL, Snapshot
from .write_plan import WritePlan

# Content decided at commit time (Backup slot `meta.json` carries `savedAt`): always a change.
COMMIT_TIME_CONTENT = "<commit-time>"
OPERATION_KEYS = ("create", "replace", "delete")


def _json_sha(obj: Any) -> str:
    return sha256_bytes(dump_json(obj).encode("utf-8"))


def _prior(snap: Snapshot, rel: str) -> str | None:
    """SHA-256 of `rel` in the snapshot, or None when no regular file is there."""
    if rel == CONFIG_REL:
        return snap.config_state.sha256
    if rel.startswith(VENDOR_REL + "/"):
        return snap.runtime_files.get(rel[len(VENDOR_REL) + 1:])
    if rel.startswith(BACKUPS_DIR_REL + "/"):
        slot = rel[len(BACKUPS_DIR_REL) + 1:].split("/", 1)[0]
        return COMMIT_TIME_CONTENT if rel in snap.backup_slots.get(slot, ()) else None
    return snap.file(rel).sha256


def _backup_targets(snap: Snapshot, plan: WritePlan) -> dict[str, str | None]:
    """New Backup slot files (only when a Runtime is installed) and the files of the slots pruned after it."""
    out: dict[str, str | None] = {}
    if plan.backup is None or not snap.runtime_present:
        return out
    slot = f"{BACKUPS_DIR_REL}/{plan.backup.slot_name}"
    for rel, sha in snap.runtime_files.items():
        out[f"{slot}/{SLOT_VENDOR_DIR}/{rel}"] = sha
    out[f"{slot}/{SLOT_LOCK}"] = _json_sha(plan.backup.old_lock)
    if plan.backup.old_cfg_bytes is not None:
        out[f"{slot}/{SLOT_CONFIG}"] = sha256_bytes(plan.backup.old_cfg_bytes)
    out[f"{slot}/{SLOT_META}"] = COMMIT_TIME_CONTENT
    versions = {**snap.backup_slot_versions, plan.backup.slot_name: plan.backup.old_lock.get("runtimeVersion")}
    for name in slots_to_prune(versions, plan.backup.retention):  # Story 2.9: retention from config, one per version
        for rel in snap.backup_slots.get(name, ()):
            out[rel] = None
    return out


def plan_operations(snap: Snapshot, plan: WritePlan) -> dict[str, list[str]]:
    """`{create, replace, delete}`: sorted project-relative POSIX paths the commit of `plan` changes."""
    target: dict[str, str | None] = {}
    for rel in plan.file_deletes:
        target[rel] = None
    for rel, data in {**plan.file_writes, **plan.seeded_drafts}.items():  # Story 5.6: drafts after the commit
        target[rel] = sha256_bytes(data)
    if plan.new_managed is not None:
        target[MANAGED_MANIFEST_REL] = _json_sha(plan.new_managed)
    if plan.new_lock is not None:
        target[LOCK_REL] = _json_sha(plan.new_lock)
    elif plan.tx_kind == "uninstall":
        target[LOCK_REL] = None
    if plan.staged_files is not None:
        for rel in snap.runtime_files:
            target[f"{VENDOR_REL}/{rel}"] = None
        for rel, sha in plan.staged_files.items():
            target[f"{VENDOR_REL}/{rel}"] = sha
    elif plan.tx_kind == "uninstall":
        for rel in snap.runtime_files:
            target[f"{VENDOR_REL}/{rel}"] = None
    target.update(_backup_targets(snap, plan))
    if plan.purge_backups:  # Story 2.13: `uninstall --purge-backups` deletes every Backup slot
        for files in snap.backup_slots.values():
            target.update(dict.fromkeys(files))
    if not snap.file(TX_LOCK_REL).exists:
        target[TX_LOCK_REL] = COMMIT_TIME_CONTENT  # `project_lock` creates it and leaves it in place
    target[TX_IGNORE_REL] = sha256_bytes(TX_IGNORE_TEXT.encode("utf-8"))  # Story 2.8: written under the lock

    ops: dict[str, list[str]] = {k: [] for k in OPERATION_KEYS}
    for rel in sorted(target):
        new, old = target[rel], _prior(snap, rel)
        if new is None:
            if old is not None:
                ops["delete"].append(rel)
        elif old is None:
            ops["create"].append(rel)
        elif new == COMMIT_TIME_CONTENT or new != old:
            ops["replace"].append(rel)
    return ops


def is_noop(snap: Snapshot, plan: WritePlan) -> bool:
    """Story 2.10a: the plan changes no path, needs no directory and no open Journal waits: an apply writes nothing
    (e.g. `init --apply` again with the installed version and Pin)."""
    ops = plan.envelope.get("planOperations") or plan_operations(snap, plan)
    return (not snap.open_journal and not any(ops[k] for k in OPERATION_KEYS)
            and all(snap.dir_exists(d) for d in plan.ensure_dirs))


def with_operations(snap: Snapshot, plan: WritePlan) -> WritePlan:
    """`plan` with `planOperations` appended to its Envelope (an added field, AD-5)."""
    envelope = {**plan.envelope, "planOperations": plan_operations(snap, plan)}
    return WritePlan(**{**plan.__dict__, "envelope": envelope})
