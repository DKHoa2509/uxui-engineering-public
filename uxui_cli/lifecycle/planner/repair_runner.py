"""AD-6 pipeline of `uxui repair` (Story 2.8; FR-5; AD-6, AD-7, AD-8; LC-09).

Snapshot + plan (`build`, reads only) → dry-run returns the plan's Envelope, 0 bytes. Apply: take the project lock
(plus the Transaction directory's ignore file), `build` again and compare with the first plan (`STALE_PLAN` on any
difference), then commit. Mode `recover` runs the recovery every write command runs. Mode `rebuild` writes, in this
order: the Runtime (from the matching Runtime directory), each preimage (one step per file; one not put back is saved for the user), the removal of created
files, then the damaged Journal, then the sweep of the Transaction directory. It keeps no Journal of its own: each
step is idempotent and its inputs (the damaged Journal, the preimages, the Lock) stay until the last steps, so a
repair killed midway is finished by the next `repair --apply`. The Runtime is checked against the Pin last; when it
still differs the command ends with `PIN_MISMATCH` (the Journal is gone, so `update` can reinstall it).
"""
from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path
from typing import Any, Callable, Collection

from ...frameworkdata import LOCK_REL, lock_file, open_journal_file, read_lock, verify_locked_runtime
from ...kernel import ConflictError, UxuiError, fsync_dir, safe_inside
from ..atomic_write import sweep_write_temps
from ..filestate import tree_file_hashes
from ..kept_preimages import keep_preimage
from ..layout import VENDOR_REL
from ..lock import project_lock
from ..recovery import recover_incomplete_transaction, sweep_orphans
from ..restore import restore_file
from ..runtime_files import keep_foreign_files
from ..recovery_proof import ExportProof
from ..txdir import ensure_tx_ignore
from ..write_errors import coded_write_errors
from ..zone import framework_zone
from .repair_plan import MODE_RECOVER, RepairPlan
from .repair_snapshot import RepairSnapshot
from .repair_unlocked import moved_away_tx_id

BuildRepair = Callable[[], tuple[RepairSnapshot, RepairPlan]]


def run_repair(root: Path, build: BuildRepair, *, apply: bool, digests: Collection[str] = (),
               export_proof: ExportProof | None = None) -> dict[str, Any]:
    _, plan = build()
    if not apply:
        return plan.envelope
    with coded_write_errors(root), project_lock(root):
        ensure_tx_ignore(root)
        _, fresh = build()
        if fresh.fingerprint() != plan.fingerprint():
            raise ConflictError("Repair plan is stale: .uxui/transactions/ or the Lock changed between planning and taking "
                                "the lock; run the command again", reason_code="STALE_PLAN")
        envelope = dict(plan.envelope)
        if plan.mode == MODE_RECOVER:
            envelope["recovery"] = recover_incomplete_transaction(root, digests=digests, export_proof=export_proof)
        else:
            kept = _rebuild(root, plan)
            envelope["repair"] = {**envelope["repair"], **kept}
        if not lock_file(root).is_file():
            return envelope  # nothing is installed (any more): there is no Pin to check
        ok, why = verify_locked_runtime(safe_inside(root, VENDOR_REL), read_lock(lock_file(root), rel=LOCK_REL))
        if not ok:
            raise ConflictError(f"Repair finished but the Runtime does not match the Pin ({why}) and no saved Runtime "
                                "matches it; reinstall it with `uxui update --to <version> --artifact ... --apply`",
                                reason_code="PIN_MISMATCH", fields={"repair": envelope["repair"]})
        return envelope


def _rebuild(root: Path, plan: RepairPlan) -> dict[str, Any]:
    """Apply mode `rebuild`; returns the added `repair` fields (files moved out of the replaced Runtime)."""
    zone = framework_zone()
    outside = zone.outside([*plan.restore, *plan.delete])
    if outside:  # the planner only lists zone paths; a bug here must never write outside it
        raise UxuiError("Refusing to repair paths outside the Framework zone: " + ", ".join(outside),
                        reason_code="INTERNAL_ERROR", paths=outside)
    errors: list[dict[str, str]] = []
    kept: dict[str, Any] = {}
    if plan.runtime_source is not None:
        try:
            vendor = safe_inside(root, VENDOR_REL)
            if vendor.exists():
                keep_foreign_files(root, plan.tx_id or uuid.uuid4().hex[:12], VENDOR_REL, kept,
                                   known=tree_file_hashes(safe_inside(root, plan.runtime_source)))
                shutil.rmtree(vendor)
            vendor.parent.mkdir(parents=True, exist_ok=True)
            os.replace(safe_inside(root, plan.runtime_source), vendor)
        except (OSError, UxuiError) as e:
            errors.append({"path": VENDOR_REL, "error": f"{type(e).__name__}: {e}"})
    try:  # the damaged Journal cannot name the temporary files of the killed process
        sweep_write_temps(root, [*zone.files, *plan.restore, *plan.delete, *plan.keep_preimages])
    except (OSError, UxuiError) as e:
        errors.append({"path": getattr(e, "filename", None) or ".", "error": f"{type(e).__name__}: {e}"})
    for rel, data in sorted(plan.keep_preimages.items()):
        try:
            keep_preimage(root, plan.tx_id, rel, data, {})  # the plan's Envelope already names the paths
        except (OSError, UxuiError) as e:
            errors.append({"path": rel, "error": f"{type(e).__name__}: {e}"})
    for saved in plan.saved:
        try:
            keep_preimage(root, saved.tx_id, saved.rel, saved.data, {})
        except (OSError, UxuiError) as e:
            errors.append({"path": saved.rel, "error": f"{type(e).__name__}: {e}"})
    for moved in plan.moved_away:
        try:
            keep_foreign_files(root, moved_away_tx_id(moved), moved, kept, known={})
        except (OSError, UxuiError) as e:
            errors.append({"path": moved, "error": f"{type(e).__name__}: {e}"})
    for rel, data in sorted(plan.restore.items()):
        try:
            restore_file(safe_inside(root, rel), data, plan.tx_id)
        except (OSError, UxuiError) as e:
            errors.append({"path": rel, "error": f"{type(e).__name__}: {e}"})
    for rel in plan.delete:
        try:
            safe_inside(root, rel).unlink(missing_ok=True)
        except (OSError, UxuiError) as e:
            errors.append({"path": rel, "error": f"{type(e).__name__}: {e}"})
    if errors:  # the damaged Journal and the preimages stay: fix the paths and run `repair --apply` again
        raise UxuiError("Repair could not restore every file; fix the listed paths (for example make them writable) "
                        "and run `uxui repair --apply` again", reason_code="INCOMPLETE_TRANSACTION",
                        paths=sorted({e["path"] for e in errors}), fields={"recoveryErrors": errors})
    active = open_journal_file(root)
    active.unlink(missing_ok=True)
    fsync_dir(active.parent)
    sweep_orphans(root)
    return kept
