"""`uninstall` (L-13) through the AD-6 pipeline (Story 2.2): remove only unchanged managed files/blocks
and the Runtime; keep user config, user files, modified files and evidence.

Story 2.13 (FR-8; LC-10, LC-17): works on `--project` exactly (no Lock there: `UNINITIALIZED`, nothing created),
removes the Framework-created directories left empty, and deletes the Backup slots only with `purge_backups`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...frameworkdata import TrustCatalog, bundled_artifact_manifest
from ..ownership import seeded_paths
from ..recovery_proof import ExportProof
from ..planner import (
    Snapshot,
    WritePlan,
    plan_uninstall,
    require_installed_root,
    run_write,
    take_snapshot,
    uninstall_capture_paths,
    uninstall_dir_candidates,
    with_backup_slots,
    with_dir_entries,
    with_export_hashes,
    with_paths,
    with_runtime_presence,
)


def uninstall_project(project_root: Path, *, apply: bool = False, purge_backups: bool = False,
                      inject_crash_stage: str | None = None, trust_catalog: TrustCatalog | None = None,
                      export_proof: ExportProof | None = None) -> dict[str, Any]:
    """Remove ONLY unchanged managed files/blocks and vendor runtime; preserve customer config, modified files & evidence (L-13).
    `trust_catalog` (AD-4, from the console entry point): Runtimes recovery counts as proof (`recovery_proof`)."""
    root = require_installed_root(project_root, "uninstall", open_journal=True)
    digests = trust_catalog.digests if trust_catalog else ()

    def build() -> tuple[Snapshot, WritePlan]:
        snap = take_snapshot(root, config=False)
        snap = with_runtime_presence(with_paths(snap, uninstall_capture_paths(snap)))
        snap = with_dir_entries(snap, uninstall_dir_candidates(snap))
        snap = with_export_hashes(snap, digests=digests, export_proof=export_proof)  # Story 6.8 follow-up
        if purge_backups:
            snap = with_backup_slots(snap)
        # Read only for a damaged Runtime: `uninstall` must not need the CLI payload otherwise.
        payload = bundled_artifact_manifest()["files"] if snap.runtime_present and snap.runtime_tree.listed is None else {}
        return snap, plan_uninstall(snap, seeded=seeded_paths(snap.manifest), apply=apply, purge_backups=purge_backups,
                                    payload_files=payload)

    return run_write(root, build, apply=apply, inject_crash_stage=inject_crash_stage,
                     digests=digests, export_proof=export_proof)
