"""`update` (L-06..L-11, L-14) through the AD-6 pipeline (Story 2.2).

snapshot -> `guard_update` -> stage the Release ZIP -> capture instruction files -> `plan_update` ->
dry-run Envelope, or `run_write` (lock, recover, re-snapshot, then commit; keeps a Backup slot of the
installed Runtime first). Story 2.6a: the ZIP is staged once; a re-plan under the lock reuses it.
"""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from ...config import load_schemas
from ...frameworkdata import TrustCatalog, bundled_runtime_digest, installed_runtime_digest, lock_file, manifest_sha256
from ...hosts import plan_runtime_projection, read_runtime_skill_catalog
from ...kernel import require, safe_inside
from ..artifact import validate_and_extract_zip
from ..backup import new_slot_name
from ..filestate import tree_file_hashes
from ..ownership import manifest_paths
from ..recovery_proof import ExportProof
from ..planner import (
    CONFIG_REL,
    Snapshot,
    StagedRuntime,
    TrustPolicy,
    UpdateOptions,
    WritePlan,
    guard_update,
    guard_update_flags,
    instruction_files,
    plan_update,
    require_installed_root,
    retired_dir_candidates,
    run_write,
    take_snapshot,
    update_hosts,
    with_backup_slots,
    with_dir_entries,
    with_import_targets,
    with_export_hashes,
    with_paths,
    with_runtime_presence,
)


def update_project(
    project_root: Path,
    *,
    artifact_zip: Path,
    artifact_sha256: str,
    target_version: str | None = None,
    allow_major: bool = False,
    allow_downgrade: bool = False,
    channel: str | None = None,
    apply: bool = False,
    inject_crash_stage: str | None = None,
    trust_catalog: TrustCatalog | None = None,
    allow_untrusted_runtime: bool = False,
    export_proof: ExportProof | None = None,
) -> dict[str, Any]:
    """Update an initialized project to a verified artifact with channel/major guards & backup retention (L-06..L-11, L-14).

    `trust_catalog` / `allow_untrusted_runtime`: as `init_project` (Story 2.10b, AD-4). `export_proof`: as `run_write`.
    """
    root = require_installed_root(project_root, "update")  # Story 2.13 (LC-17): no parent search
    trust = TrustPolicy(trust_catalog or TrustCatalog(()), bundled_runtime_digest(), allow_untrusted_runtime)
    with tempfile.TemporaryDirectory(prefix="uxui-update-") as tmp:
        staged: dict[str, Any] = {}

        def build() -> tuple[Snapshot, WritePlan]:
            guard_update_flags(channel)  # Story 2.12 (AD-9): before anything is read
            require(lock_file(root).is_file() and safe_inside(root, CONFIG_REL).is_file(),
                    "Project not initialized; run `uxui init` first")
            snap = take_snapshot(root, lock=True)
            snap = with_paths(snap, manifest_paths(snap.manifest))
            guard_update(snap)  # L-11, before the artifact is read (alpha.1 order)
            opts = UpdateOptions(target_version=target_version, allow_major=allow_major, allow_downgrade=allow_downgrade,
                                 channel=channel, apply=apply,
                                 backup_slot=new_slot_name((snap.lock or {})["runtimeVersion"]), trust=trust)
            if "vendor" not in staged:
                staged["vendor"], staged["manifest"] = validate_and_extract_zip(
                    artifact_zip, Path(tmp) / "pkg", expected_sha256=artifact_sha256)
            staged_vendor: Path = staged["vendor"]
            hosts = update_hosts(snap)
            projection = plan_runtime_projection(hosts, staged_vendor)  # Story 8.4: smallest set of directories
            runtime = StagedRuntime(version=staged["manifest"]["version"], manifest_sha256=manifest_sha256(staged_vendor),
                                    runtime_digest=installed_runtime_digest(staged_vendor),
                                    asset_name=artifact_zip.name, asset_sha256=artifact_sha256, vendor_dir=staged_vendor,
                                    projected=projection.files, skill_projection=projection.cover.report(),
                                    files=tree_file_hashes(staged_vendor),
                                    skill_catalog=read_runtime_skill_catalog(staged_vendor))  # Story 8.7
            snap = with_paths(snap, [*instruction_files(hosts), *runtime.projected])
            snap = with_import_targets(snap)  # Story 8.7
            snap = with_backup_slots(with_runtime_presence(snap))
            snap = with_dir_entries(snap, retired_dir_candidates(snap, runtime.projected))
            snap = with_export_hashes(snap, digests=trust.catalog.digests, export_proof=export_proof)  # 6.8 follow-up
            return snap, plan_update(snap, runtime, opts, load_schemas())

        return run_write(root, build, apply=apply, inject_crash_stage=inject_crash_stage,
                         digests=trust.catalog.digests, export_proof=export_proof)
