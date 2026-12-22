"""Runner of the AD-6 pipeline: snapshot + plan, then lock → recover → re-snapshot → commit (Story 2.2, 2.6a).

`run_write` gets `build`, the command's snapshot-and-plan step (reads only). Dry-run stops after it: no
lock, no recovery, no `.uxui/transactions/`, 0 bytes; an open Journal seen by the snapshot becomes the
`warnings` entry `INCOMPLETE_TRANSACTION`. Apply takes the lock, THEN recovers an open Journal (alpha.1
order: outside the lock a dead Transaction cannot be told from a running one), then re-snapshots: after a
recovery it plans again from the fresh state (the Envelope reports `recovery`), otherwise it compares the
fingerprint with the first snapshot and stops with `STALE_PLAN` (exit 4, changed paths listed) on a change.
Story 5.6: after the commit, still under the lock, the seeded drafts at repo-declared paths are created (Envelope
`seededDrafts`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Collection

from ...kernel import ConflictError, UxuiError, safe_inside, warning_entry
from ..backup import build_slot
from ..cleanup import purge_backup_slots, remove_empty_dirs
from ..journal import commit_transaction
from ..recovery import recover_incomplete_transaction, sweep_orphans
from ..recovery_proof import ExportProof
from ..layout import VENDOR_REL
from ..lock import project_lock
from ..seeded_drafts import write_seeded_drafts
from ..txdir import ensure_tx_ignore
from ..write_errors import coded_write_errors
from .fingerprint import stale_paths, writer_marker, writer_overlapped
from .operations import is_noop
from .snapshot import Snapshot
from .write_plan import WritePlan

# A command's snapshot-and-plan step: reads the Consumer repo, never writes; returns the snapshot it planned on.
BuildPlan = Callable[[], tuple[Snapshot, WritePlan]]


def dry_run_envelope(snap: Snapshot, plan: WritePlan) -> dict[str, Any]:
    """The plan's Envelope; an open Journal is cited as a warning (its status and exit code do not apply)."""
    envelope = dict(plan.envelope)
    if snap.open_journal:
        envelope["warnings"] = [warning_entry("INCOMPLETE_TRANSACTION", 1), *envelope.get("warnings", ())]
    return envelope


def run_write(root: Path, build: BuildPlan, *, apply: bool, inject_crash_stage: str | None = None,
              digests: Collection[str] = (), export_proof: ExportProof | None = None) -> dict[str, Any]:
    """Run one write command through the AD-6 pipeline; return its Envelope. `digests`: Runtime digests of the Trust
    catalog the command was given (AD-4); recovery counts those Runtime trees as proof (`recovery_proof`).
    `export_proof`: rebuilds `tokens export` outputs from a trusted Runtime tree for recovery (Story 6.8 follow-up)."""
    marker = writer_marker(root)
    planned: tuple[Snapshot, WritePlan] | None
    try:
        planned = build()
    except (UxuiError, OSError):
        # A refusal planned while another Transaction ran may come from a torn read, and so may a file vanishing
        # mid-read (Story 2.6b: the Runtime swap of the other Transaction): apply decides under the lock.
        if not apply or not writer_overlapped(marker, writer_marker(root)):
            raise
        planned = None
    if not apply:
        assert planned is not None
        return dry_run_envelope(*planned)
    if planned is not None and is_noop(*planned):
        return _unchanged_envelope(planned[1])  # Story 2.10a: nothing to change, so no lock and 0 bytes written
    with coded_write_errors(root), project_lock(root):
        ensure_tx_ignore(root)  # Story 2.8: git ignores the Transaction directory
        recovery = recover_incomplete_transaction(root, digests=digests, export_proof=export_proof)
        try:
            # An open Journal seen while planning may be gone without a report (alpha.1 `COMMITTED`): plan again too.
            if recovery is not None or planned is None or planned[0].open_journal:
                planned = build()  # re-plan from the state under the lock; a guard it hits stops the command here
            else:
                changed = stale_paths(planned[0])
                if changed:
                    raise ConflictError(
                        f"Plan is stale: {', '.join(changed)} changed between planning and taking the lock; run the command again",
                        reason_code="STALE_PLAN", paths=changed)
            if planned[1].nothing_installed:
                return _finished_uninstall(root, planned[1], recovery)
            return _commit(root, planned[1], recovery, inject_crash_stage)
        except UxuiError as e:
            if recovery is not None:  # it changed the repo, so a refusal reports it too (kept files, saved preimages)
                e.fields.setdefault("recovery", recovery)
            raise


def _unchanged_envelope(plan: WritePlan) -> dict[str, Any]:
    """Envelope of an apply that changes nothing: no Transaction (`transaction: null`), nothing recovered."""
    envelope = dict(plan.envelope)
    if plan.report_recovery:
        envelope["recovery"] = None
    envelope["transaction"] = None
    return envelope


def _finished_uninstall(root: Path, plan: WritePlan, recovery: dict[str, Any] | None) -> dict[str, Any]:
    """`uninstall` when recovering the open Journal left no Lock: an interrupted uninstall is now finished, or an
    interrupted first `init` is undone. No Transaction: without a Lock nothing says what is the Framework's."""
    return {**plan.envelope, "recovery": recovery, "transaction": None, "directoriesRemoved": [],
            "backupSlotsRemoved": purge_backup_slots(root) if plan.purge_backups else []}


def _commit(root: Path, plan: WritePlan, recovery: dict[str, Any] | None, inject_crash_stage: str | None) -> dict[str, Any]:
    """Commit `plan` (caller holds the lock); Envelope gets `recovery` (if reported or recovered) and `transaction`."""
    envelope = dict(plan.envelope)
    for rel in plan.ensure_dirs:
        p = safe_inside(root, rel)
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
    backup_slot = None
    try:
        if plan.backup is not None:
            old_vendor = safe_inside(root, VENDOR_REL)
            if old_vendor.is_dir():
                # Story 2.9 (AD-6, LC-07): built inside the Transaction directory now, published after the Lock.
                build_slot(root, plan.backup.old_lock, old_vendor, plan.backup.old_cfg_bytes, plan.backup.slot_name)
                backup_slot = {"name": plan.backup.slot_name, "retention": plan.backup.retention}
        tx = commit_transaction(
            root,
            tx_kind=plan.tx_kind,
            staged_vendor=plan.staged_vendor,
            file_writes=plan.file_writes,
            file_deletes=plan.file_deletes,
            new_lock=plan.new_lock,
            new_managed=plan.new_managed,
            backup_slot=backup_slot,
            inject_crash_stage=inject_crash_stage,
        )
    except BaseException:
        sweep_orphans(root)  # a slot built for a Transaction that never committed (no-op while a Journal is open)
        raise
    if plan.report_recovery or recovery is not None:
        envelope["recovery"] = recovery
    envelope["transaction"] = tx
    if plan.seeded_drafts:  # Story 5.6 (AD-7): repo-declared seeded paths, after the commit, never in a Journal
        envelope["seededDrafts"] = write_seeded_drafts(root, plan.seeded_drafts)
    if plan.tx_kind == "uninstall":  # Story 2.13 (LC-10): after the commit, still under the lock
        envelope["directoriesRemoved"] = remove_empty_dirs(root, plan.remove_dirs)
        envelope["backupSlotsRemoved"] = purge_backup_slots(root) if plan.purge_backups else []
    elif "directoriesToRemove" in plan.envelope:  # Story 8.4: Skill directories a Projection left (update, rollback)
        envelope["directoriesRemoved"] = remove_empty_dirs(root, plan.remove_dirs)
    return envelope
