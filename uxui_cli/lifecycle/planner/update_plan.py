"""Pure planner of `update` (L-06..L-11, L-14; AD-6; Story 2.2; collision check Story 2.4; drift by source Story 2.5;
Backup slot retention from the config, Story 2.9).

alpha.1 logic of `update_project`. `guard_update` runs before the artifact is staged (a modified managed
file keeps its alpha.1 precedence over artifact errors); `plan_update` runs it again, then plans.
Story 2.12 (FR-8, AD-9; LC-11, LC-13): Hosts and Channel come from the config only (`--channel` is
`CONFIG_IS_SOURCE`), the config is never written, and a Host dropped from it loses its Projection and Managed block.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from ...config import backup_retention, config_channel, config_hosts, convert_config, refuse_source_flags
from ...frameworkdata import build_update_lock
from ...hosts import managed_instruction_body
from ...kernel import semver_channel, sha256_bytes
from ..layout import VENDOR_REL
from ..ownership import SOURCE_RUNTIME, build_managed_manifest, managed_entry, seeded_paths
from .blocks import guard_instruction_files, plan_dropped_blocks, plan_instruction_blocks, stray_block_warnings
from .collisions import guard_foreign_runtime_files, guard_unmanaged_writes
from .drift import guard_modified_managed, other_source_entries, runtime_entries
from .export_trust import unproven_exports
from .formats import format_upgrades, framework_dirs, guard_legacy_pin
from .instruction_files import instruction_cover
from .instruction_links import instruction_link_entries
from .operations import with_operations
from .retired_dirs import retired_dir_candidates, retired_dirs
from .snapshot import Snapshot
from .trust_guard import TrustPolicy, guard_runtime_trust
from .version_guard import UPDATE_REFUSAL, check_target_version, check_version_and_channel
from .write_plan import BackupRequest, StagedRuntime, WritePlan


@dataclass(frozen=True)
class UpdateOptions:
    target_version: str | None
    allow_major: bool
    allow_downgrade: bool
    # `--channel` as given (Story 2.12: refused, the config is the source); None when not given.
    channel: str | None
    apply: bool
    # Backup slot directory name, chosen by the command (`backup.new_slot_name`) so the plan can list it.
    backup_slot: str
    # Story 2.10b (AD-4): Trust catalog, own payload digest and `--allow-untrusted-runtime`.
    trust: TrustPolicy


def guard_update(snap: Snapshot) -> None:
    """Refuse when a managed file or block was changed locally (L-11), after the instruction file check
    (Story 2.4: not UTF-8 or ambiguous markers stop the command first)."""
    guard_instruction_files(snap, snap.manifest.get("managedBlocks", {}))
    # Story 2.5 (AD-8): only Runtime-sourced files count; alpha.1 message and block drift kept.
    guard_modified_managed(snap, "Refusing update: locally modified managed files detected: {paths}", with_blocks=True)


def guard_update_flags(channel: str | None) -> None:
    """Story 2.12 (AD-9): the config exists on every installed repo, so `update --channel` is `CONFIG_IS_SOURCE`."""
    refuse_source_flags(hosts_given=False, channel_given=channel is not None, command="update")


def update_hosts(snap: Snapshot) -> list[str]:
    """Hosts of the installed project: the config's `agentIntegration.hosts` (converted in memory; AD-9)."""
    return config_hosts(convert_config(snap.config)[0])


def _check_version_and_channel(old_ver: str, new_ver: str, opts: UpdateOptions, desired_channel: str) -> str:
    """alpha.1 checks of `update` (Story 2.10a: shared with `init`/`install` through `version_guard`)."""
    check_target_version(opts.target_version, new_ver)
    target_channel = semver_channel(new_ver)
    check_version_and_channel(old_ver, new_ver, allow_downgrade=opts.allow_downgrade, allow_major=opts.allow_major,
                              desired_channel=desired_channel, target_channel=target_channel, text=UPDATE_REFUSAL)
    return target_channel


def plan_update(snap: Snapshot, runtime: StagedRuntime, opts: UpdateOptions, schemas: Mapping[int, dict[str, Any]]) -> WritePlan:
    """Plan of `update`: new Runtime, re-projected Skills, Managed blocks, converted config, Lock."""
    guard_update_flags(opts.channel)
    guard_update(snap)
    old_lock: dict[str, Any] = snap.lock or {}
    guard_legacy_pin(old_lock, snap.runtime_files, VENDOR_REL)  # Story 2.3: before the Lock is upgraded
    cfg, migration_notes = convert_config(snap.config, schemas=schemas)  # in memory only (AD-9)
    managed = snap.manifest
    new_ver = runtime.version
    old_ver = old_lock["runtimeVersion"]
    desired_channel = config_channel(cfg)
    target_channel = _check_version_and_channel(old_ver, new_ver, opts, desired_channel)
    retention = backup_retention(cfg, schemas=schemas)  # Story 2.9 (FR-6): `lifecycle.backupRetention`, default 2
    trust_override = guard_runtime_trust(runtime, opts.trust)  # Story 2.10b (AD-4)
    guard_foreign_runtime_files(snap, runtime.files)
    guard_unmanaged_writes(snap, runtime.projected, seeded_paths(managed))  # Story 2.4, LC-01

    hosts = config_hosts(cfg)
    file_writes: dict[str, bytes] = {}
    file_deletes = sorted(set(runtime_entries(managed)) - set(runtime.projected.keys()))  # Story 2.5: own source only
    file_writes.update(runtime.projected)
    new_managed_files = {**other_source_entries(managed),
                         **{rel: managed_entry(sha256_bytes(c), SOURCE_RUNTIME) for rel, c in runtime.projected.items()}}

    body = managed_instruction_body(new_ver, hosts, cfg.get("profiles", []), runtime.skill_catalog)
    cover = instruction_cover(snap, hosts)  # Story 8.7 (FR-32): smallest set of files, imports followed
    kept_files = list(cover.files)
    block_writes, block_entries = plan_instruction_blocks(snap, kept_files, body, only_changed=False)
    file_writes.update(block_writes)
    # Story 2.12 (LC-11): the Managed block of an instruction file no configured Host reads is removed.
    dropped_writes, dropped_deletes, kept_blocks = plan_dropped_blocks(snap, kept_files)
    file_writes.update(dropped_writes)
    file_deletes = sorted({*file_deletes, *dropped_deletes})
    file_deletes = [rel for rel in file_deletes if rel not in unproven_exports(snap, file_deletes)]  # Story 6.8 f/u
    new_managed_blocks: dict[str, Any] = {**kept_blocks, **block_entries}

    new_lock = build_update_lock(old_lock, new_ver, channel=target_channel, hosts=hosts, asset_name=runtime.asset_name,
                                 asset_sha256=runtime.asset_sha256, manifest_sha256=runtime.manifest_sha256,
                                 runtime_digest=runtime.runtime_digest, runtime_trust=trust_override)
    # Story 8.4 (AD-25): a Skill directory the Projection left (alpha.1 `.gemini/skills/`) goes once it is empty.
    remove_dirs = retired_dirs(snap, file_deletes, retired_dir_candidates(snap, runtime.projected))
    new_managed = build_managed_manifest(
        new_managed_files, new_managed_blocks, seeded=seeded_paths(managed),
        directories=[d for d in framework_dirs(snap, file_writes, runtime=True) if d not in remove_dirs])
    envelope = {
        "action": "update",
        "applied": opts.apply,
        "fromVersion": old_ver,
        "toVersion": new_ver,
        "migrationNotes": migration_notes,
        "configDiff": "",  # Story 2.12 (AD-9): `update` never writes the config
        "filesWritten": sorted(file_writes.keys()),
        "filesDeleted": file_deletes,
        "newLock": new_lock,
        "formatUpgrades": format_upgrades(snap),
        "instructionLinks": instruction_link_entries(snap.instruction_links),  # Story 2.13 (LC-18)
        "skillProjection": dict(runtime.skill_projection),  # Story 8.4 (FR-31)
        "instructionFiles": cover.report(),  # Story 8.7 (FR-32)
        "directoriesToRemove": sorted(remove_dirs),  # Story 8.4: removed after the commit when still empty
    }
    warnings = stray_block_warnings(snap, block_entries, block_writes)
    if warnings:
        envelope["warnings"] = warnings
    return with_operations(snap, WritePlan(
        tx_kind="update", envelope=envelope, staged_vendor=runtime.vendor_dir, file_writes=file_writes,
        file_deletes=file_deletes, new_lock=new_lock, new_managed=new_managed,
        backup=BackupRequest(old_lock, snap.config_state.data, opts.backup_slot, retention), report_recovery=True,
        staged_files=runtime.files, remove_dirs=tuple(remove_dirs)))
