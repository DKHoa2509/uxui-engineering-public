"""`init` and `install` (FR-01, FR-13, L-01..L-03, L-15) through the AD-6 pipeline (Story 2.2).

snapshot -> `plan_init_config` -> stage the Runtime -> capture its paths -> `plan_init` -> dry-run Envelope,
or `run_write` (lock, recover, re-snapshot, commit; Story 2.6a: the Runtime is staged once and reused by a re-plan). Stack detection lives in `context`: the caller passes `detected_stack` (AD-6).
"""
from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Any, Mapping

from ...config import load_schemas
from ...frameworkdata import (PAYLOAD_ASSET_NAME, TrustCatalog, bundled_artifact_manifest, bundled_runtime_digest,
                             installed_runtime_digest, lock_commit_sha, manifest_sha256)
from ...hosts import HOST_SKILL_DIRS, plan_runtime_projection, read_runtime_skill_catalog
from ...kernel import VERSION, InvalidError, git_check_ignore, require
from ..artifact import stage_consumer_from_payload, validate_and_extract_zip
from ..backup import new_slot_name
from ..filestate import tree_file_hashes
from ..ownership import seeded_paths
from ..zone import is_normal_rel
from ..recovery_proof import ExportProof
from ..planner import (
    CONFIG_REL,
    InitOptions,
    Snapshot,
    StagedRuntime,
    TrustPolicy,
    WritePlan,
    init_capture_paths,
    installed_version,
    plan_init,
    plan_init_config,
    run_write,
    take_snapshot,
    with_backup_slots,
    with_dirs,
    with_import_targets,
    with_paths,
    with_runtime_presence,
)


def _stage_runtime(tmp_dir: Path, artifact_zip: Path | None, artifact_sha256: str | None,
                   target_version: str) -> tuple[StagedRuntime, str | None]:
    """Verified Runtime tree outside the Consumer repo (the given Release ZIP, else the bundled payload) and the Lock
    `commitSha` its Artifact manifest names (Story 2.10a, LC-13: no git call, no made-up asset digest)."""
    if artifact_zip is not None:
        require(bool(artifact_sha256), "--sha256 is required when --artifact is provided", exc_cls=InvalidError)
        staged_vendor, pkg_manifest = validate_and_extract_zip(artifact_zip, tmp_dir / "pkg", expected_sha256=artifact_sha256 or "")
        asset_name, asset_sha, commit = artifact_zip.name, artifact_sha256 or "", lock_commit_sha(pkg_manifest)
    else:
        staged_vendor, pkg_manifest = stage_consumer_from_payload(tmp_dir / "pkg", target_version)
        asset_name, asset_sha, commit = PAYLOAD_ASSET_NAME, None, lock_commit_sha(bundled_artifact_manifest())
    return StagedRuntime(version=pkg_manifest["version"], manifest_sha256=manifest_sha256(staged_vendor),
                         runtime_digest=installed_runtime_digest(staged_vendor),
                         asset_name=asset_name, asset_sha256=asset_sha, vendor_dir=staged_vendor,
                         files=tree_file_hashes(staged_vendor), local_build=artifact_zip is None,
                         skill_catalog=read_runtime_skill_catalog(staged_vendor)), commit


def init_project(
    project_root: Path,
    *,
    hosts: list[str] | None,
    detected_stack: dict[str, Any],
    config_seed: dict[str, Any],
    profile: str | None = None,
    tier: str = "standard",
    owner: str | None = None,
    product: str | None = None,
    artifact_zip: Path | None = None,
    artifact_sha256: str | None = None,
    target_version: str | None = None,
    channel: str | None = None,
    mcp_enabled: bool = False,
    apply: bool = False,
    inject_crash_stage: str | None = None,
    trust_catalog: TrustCatalog | None = None,
    allow_untrusted_runtime: bool = False,
    command: str = "init",
    export_proof: ExportProof | None = None,
    seed_documents: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Initialize fresh or legacy v3 project with dry-run default (FR-01, FR-13, L-01..L-03, L-15).

    `detected_stack` is `context.detect_stack(project_root)`, computed by the caller (AD-6, Story 2.1c), and
    `config_seed` is `context.seed_config(detected_stack)` (Story 5.3): the stack-derived keys of a fresh config.
    `trust_catalog` (Story 2.10b, AD-4): the catalog the console entry point loaded; None trusts only this CLI's
    own payload. An untrusted Runtime stops with `UNTRUSTED_RUNTIME` unless `allow_untrusted_runtime`.
    `target_version` (Story 2.10a): `--version` as given; None installs the payload's (or the ZIP's) version.
    `hosts` / `channel` (Story 2.12, AD-9): `--agents` / `--channel` as given, None when not given. They only seed a
    fresh config; once `design.config.json` exists it is the source (`CONFIG_IS_SOURCE`).
    `seed_documents` (Story 7.1a): `paths` key -> seeded document drafted when absent (the Token bridge, which
    `tokens` owns: the caller passes `tokens.seed_token_bridge()`).
    """
    root = Path(project_root).resolve()
    require(root.is_dir(), f"Project directory does not exist: {root}")
    for h in hosts or ():
        require(h in HOST_SKILL_DIRS, f"Unsupported host: {h}")
    opts = InitOptions(hosts=hosts, detected_stack=detected_stack, config_seed=config_seed, profile=profile, tier=tier, owner=owner,
                       product=product, target_version=target_version or VERSION, channel=channel,
                       mcp_enabled=mcp_enabled, apply=apply,
                       trust=TrustPolicy(trust_catalog or TrustCatalog(()), bundled_runtime_digest(), allow_untrusted_runtime),
                       requested_version=target_version, from_payload=artifact_zip is None, command=command,
                       seed_documents=dict(seed_documents or {}))

    schemas = load_schemas()
    with tempfile.TemporaryDirectory(prefix="uxui-init-") as tmp:
        staged: list[tuple[StagedRuntime, str | None]] = []

        def build() -> tuple[Snapshot, WritePlan]:
            snap = take_snapshot(root)
            cfg_plan = plan_init_config(snap, opts, schemas)
            if not staged:
                staged.append(_stage_runtime(Path(tmp), artifact_zip, artifact_sha256, opts.target_version))
            runtime, commit_sha = staged[0]
            new_cfg = cfg_plan.config
            projection = plan_runtime_projection(cfg_plan.hosts, runtime.vendor_dir)  # Story 8.4: smallest cover
            runtime = replace(runtime, projected=projection.files, skill_projection=projection.cover.report())
            snap = with_runtime_presence(with_paths(snap, init_capture_paths(new_cfg, runtime, cfg_plan.hosts,
                                                                               snap.manifest.get("files", {}))))
            snap = with_import_targets(snap)  # Story 8.7: a file `CLAUDE.md` imports may get the block
            snap = with_backup_slots(with_dirs(snap, new_cfg["sourceRoots"]))
            installed = installed_version(snap)  # Story 2.10a: slot name chosen before planning, as `update` does
            # Story 5.6 (TR-18): which planned paths git ignores, asked of git itself (never parsed here). Every captured
            # path is asked, Story 8.7 import targets included; only paths the plan writes get a warning.
            ignored = git_check_ignore(root, sorted({p for p in (*snap.files, CONFIG_REL) if is_normal_rel(p)})) or ()
            return snap, plan_init(snap, opts, cfg_plan, new_cfg, runtime, seeded=seeded_paths(snap.manifest),
                                   commit_sha=commit_sha, backup_slot=new_slot_name(installed) if installed else None,
                                   ignored=ignored)

        return run_write(root, build, apply=apply, inject_crash_stage=inject_crash_stage,
                         digests=opts.trust.catalog.digests, export_proof=export_proof)
