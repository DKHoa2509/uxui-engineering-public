"""`rollback` to a retained Backup slot (L-12) through the AD-6 pipeline (Story 2.2; `run_write`, Story 2.6a;
Backup slot integrity, Story 2.6b; Story 2.9: `--to` a full SemVer, the slot found by its descriptor's `version`;
Story 2.12: the config is never written, the slot's copy is read only for `configDiff`; Story 6.8 follow-up: the
token exports the Lock keeps are rendered from the slot's Runtime by `export_variants`, which `cli` binds to `tokens`;
A6-R1: in the visual preset each one has now, `export_preset`)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from ...config import load_schemas
from ...frameworkdata import TrustCatalog, installed_runtime_digest, lock_file, lock_tokens_exports
from ...hosts import plan_runtime_projection, read_runtime_skill_catalog
from ...kernel import ConflictError, require, safe_inside
from ..backup import SLOT_VENDOR_DIR, find_backup_for_version, slot_runtime_problem, slot_runtimes
from ..export_preset import ExportVariants, slot_export_text
from ..layout import VENDOR_REL
from ..slot_descriptor import descriptor_errors, read_descriptor
from ..slot_documents import read_slot_documents
from ..filestate import tree_file_hashes
from ..ownership import manifest_paths
from ..ownership_class import recorded_hash
from ..recovery_proof import ExportProof
from ..runtime_files import pinned_file_hashes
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
    export_variants: ExportVariants | None = None,
    export_proof: ExportProof | None = None,
) -> dict[str, Any]:
    """Restore exact retained prior release (L-12); the user's config stays as it is (Story 2.12, AD-9).
    `trust_catalog` (AD-4, from the console entry point): Runtimes recovery counts as proof (`recovery_proof`).
    `export_variants` (Story 6.8 follow-up): a Runtime tree -> its `tokens export` per preset; None leaves the token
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
                          runtime_problem=problem,
                          vendor_files=pinned_file_hashes(slot_vendor, tree_file_hashes(slot_vendor), docs.lock),
                          runtime_digest="" if problem else installed_runtime_digest(slot_vendor),
                          descriptor_problem="; ".join(bad_descriptor[:5]) or None,
                          skill_catalog=read_runtime_skill_catalog(slot_vendor))  # Story 8.7
        guard_backup_integrity(slot, to_version)  # Story 2.6b (LC-03): a slot that is not version X is never used

        snap = with_manifest(snap)
        hosts = rollback_hosts(snap, schemas)
        projection = plan_runtime_projection(hosts, slot.vendor_dir)  # Story 8.4: the slot's Skills, smallest cover
        projected = projection.files
        snap = with_paths(snap, lock_tokens_exports(snap.lock).values())  # A6-R1: their bytes tell the preset
        exports = _render(snap, slot, export_variants)  # Story 6.8 follow-up
        export_rels = [rel for out in (exports or {}).values() for rel in out]
        snap = with_paths(snap, [*instruction_files(hosts), *projected, *manifest_paths(snap.manifest), *export_rels])
        snap = with_import_targets(snap)  # Story 8.7
        snap = with_dir_entries(with_runtime_presence(snap), retired_dir_candidates(snap, projected))
        snap = with_export_hashes(snap, digests=digests, export_proof=export_proof)  # Story 6.8 follow-up
        return snap, plan_rollback(snap, slot, projected, apply=apply, schemas=schemas,
                                   skill_projection=projection.cover.report(), export_files=exports)

    return run_write(root, build, apply=apply, digests=digests, export_proof=export_proof)


def _render(snap: Snapshot, slot: BackupSlot, variants: ExportVariants | None) -> dict[str, dict[str, str]] | None:
    """The exports the Lock keeps, rendered from the slot's Runtime (verified by `guard_backup_integrity`), each in the
    preset of the export it replaces (A6-R1)."""
    exports = rollback_exports(snap.lock, slot.lock)
    if variants is None or not exports:
        return None
    current = lock_tokens_exports(snap.lock)
    trees = [safe_inside(snap.root, VENDOR_REL), *slot_runtimes(snap.root)]
    out: dict[str, dict[str, str]] = {}
    for fmt, path in exports.items():
        now = current.get(fmt, path)  # a format only the slot records: its own path
        hashes = [h for h in (snap.file(now).sha256, recorded_hash(now, snap.manifest)) if h]
        out[fmt] = {path: slot_export_text(fmt, now, hashes, slot_vendor=slot.vendor_dir, trees=trees, variants=variants)}
    return out
