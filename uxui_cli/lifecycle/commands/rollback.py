"""`rollback` to a retained Backup slot (L-12) through the AD-6 pipeline (Story 2.2; `run_write`, Story 2.6a;
Backup slot integrity, Story 2.6b; Story 2.9: `--to` a full SemVer, the slot found by its descriptor's `version`;
Story 2.12: the config is never written, the slot's copy is read only for `configDiff`; Story 6.8 follow-up: the
token exports the Lock keeps are rendered from the slot's Runtime by `render_exports`, which `cli` binds to `tokens`)."""
from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import Any, Callable, Mapping

from ...config import load_schemas
from ...frameworkdata import TrustCatalog, installed_runtime_digest, lock_file
from ...hosts import plan_runtime_projection, read_runtime_skill_catalog
from ...kernel import ConflictError, require, safe_inside
from ..backup import SLOT_VENDOR_DIR, find_backup_for_version, slot_runtime_problem
from ..slot_descriptor import descriptor_errors, read_descriptor
from ..slot_documents import read_slot_documents
from ..filestate import tree_file_hashes
from ..ownership import manifest_paths
from ..recovery_proof import ExportProof
from .tokens_export import ExportRender
from ..planner import (
    CONFIG_REL,
    BackupSlot,
    Snapshot,
    WritePlan,
    guard_backup_integrity,
    guard_rollback_target,
    instruction_files,
    plan_rollback,
    require_installed_root,
    retired_dir_candidates,
    rollback_exports,
    rollback_hosts,
    run_write,
    take_snapshot,
    with_dir_entries,
    with_manifest,
    with_import_targets,
    with_export_hashes,
    with_paths,
    with_runtime_presence,
)


def rollback_project(
    project_root: Path,
    *,
    to_version: str,
    apply: bool = False,
    trust_catalog: TrustCatalog | None = None,
    render_exports: Callable[[Path], ExportRender] | None = None,
    export_proof: ExportProof | None = None,
) -> dict[str, Any]:
    """Restore exact retained prior release (L-12); the user's config stays as it is (Story 2.12, AD-9).
    `trust_catalog` (AD-4, from the console entry point): Runtimes recovery counts as proof (`recovery_proof`).
    `render_exports` (Story 6.8 follow-up): a Runtime tree -> its `tokens export` renderer; None leaves the token
    exports and their Lock record as they are. `export_proof`: as `run_write`."""
    guard_rollback_target(to_version)  # Story 2.9 (LC-15): before anything is read
    root = require_installed_root(project_root, "roll back")  # Story 2.13 (LC-17): no parent search
    schemas = load_schemas()
    digests = trust_catalog.digests if trust_catalog else ()

    def build() -> tuple[Snapshot, WritePlan]:
        require(lock_file(root).is_file() and safe_inside(root, CONFIG_REL).is_file(), "Project not initialized")
        snap = take_snapshot(root, lock=True, manifest=False)
        slot_dir = find_backup_for_version(root, to_version)
        require(slot_dir is not None, f"No retained backup found for version {to_version}", exc_cls=ConflictError,
                reason_code="BACKUP_NOT_FOUND")
        assert slot_dir is not None
        docs, slot_vendor = read_slot_documents(slot_dir), slot_dir / SLOT_VENDOR_DIR  # MEDIUM 3: never exit 5
        problem = "; ".join(docs.problems) or slot_runtime_problem(slot_vendor, docs.lock)
        bad_descriptor = descriptor_errors(read_descriptor(slot_dir))
        slot = BackupSlot(lock=docs.lock, config=docs.config, vendor_dir=slot_vendor,
                          vendor_files=tree_file_hashes(slot_vendor), runtime_problem=problem,
                          runtime_digest="" if problem else installed_runtime_digest(slot_vendor),
                          descriptor_problem="; ".join(bad_descriptor[:5]) or None,
                          skill_catalog=read_runtime_skill_catalog(slot_vendor))  # Story 8.7
        guard_backup_integrity(slot, to_version)  # Story 2.6b (LC-03): a slot that is not version X is never used

        snap = with_manifest(snap)
        hosts = rollback_hosts(snap, schemas)
        projection = plan_runtime_projection(hosts, slot.vendor_dir)  # Story 8.4: the slot's Skills, smallest cover
        projected = projection.files
        exports = _render(rollback_exports(snap.lock, slot.lock), render_exports, slot)  # Story 6.8 follow-up
        export_rels = [rel for out in (exports or {}).values() for rel in out]
        snap = with_paths(snap, [*instruction_files(hosts), *projected, *manifest_paths(snap.manifest), *export_rels])
        snap = with_import_targets(snap)  # Story 8.7
        snap = with_dir_entries(with_runtime_presence(snap), retired_dir_candidates(snap, projected))
        snap = with_export_hashes(snap, digests=digests, export_proof=export_proof)  # Story 6.8 follow-up
        return snap, plan_rollback(snap, slot, projected, apply=apply, schemas=schemas,
                                   skill_projection=projection.cover.report(), export_files=exports)

    return run_write(root, build, apply=apply, digests=digests, export_proof=export_proof)


def _render(exports: Mapping[str, str], render_exports: Callable[[Path], ExportRender] | None,
            slot: BackupSlot) -> dict[str, dict[str, str]] | None:
    """The exports the Lock keeps, rendered from the slot's Runtime (verified by `guard_backup_integrity`)."""
    if render_exports is None or not exports:
        return None
    render = render_exports(slot.vendor_dir)
    return {fmt: dict(render(fmt, str(PurePosixPath(path).parent))) for fmt, path in exports.items()}
