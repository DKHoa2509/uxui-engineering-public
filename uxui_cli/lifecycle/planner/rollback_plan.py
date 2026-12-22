"""Pure planner of `rollback` to a retained Backup slot (L-12; AD-6; Story 2.2; collision check Story 2.4;
Modified managed file check Story 2.5, LC-02; Backup slot integrity Story 2.6b, LC-03; full SemVer `--to` and the
slot descriptor schema Story 2.9, LC-15).

alpha.1 logic of `rollback_project`. Story 2.12 (FR-8, AD-9): the config is never written; the slot's config is read
only for `configDiff`, so `ROLLBACK_CONFIG_CONFLICT` is no longer raised (code kept in the enum). Hosts come from the
current config; a Host dropped from it loses its Projection, Managed block and Lock `adapters` entry.
Story 6.8 follow-up: the Lock keeps `tokensExports`: per format the Backup slot Lock's path, else the current one
(a format the slot does not record is kept). The command renders those exports from the slot's Runtime
(`export_files`), so they match the Runtime the rollback restores; a moved format's old file is deleted when it is
still the managed bytes, and an edited export file stops the rollback (`export_writes`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from ...config import config_hosts, convert_config
from ...frameworkdata import is_legacy_lock, lock_tokens_exports, lock_with_hosts, lock_with_tokens_exports, upgrade_lock
from ...hosts import SkillRow, managed_instruction_body
from ...kernel import ConflictError, InvalidError, parse_semver, sha256_bytes
from ..ownership import SOURCE_RUNTIME, build_managed_manifest, managed_entry, seeded_paths
from ..preview import preview_json_diff
from .blocks import plan_dropped_blocks, plan_instruction_blocks
from .collisions import guard_foreign_runtime_files, guard_unmanaged_writes
from .drift import guard_modified_managed, other_source_entries, runtime_entries
from .export_trust import unproven_exports
from .export_writes import plan_export_writes
from .formats import format_upgrades, framework_dirs, guard_legacy_pin
from .instruction_files import instruction_cover
from .instruction_links import instruction_link_entries
from .operations import with_operations
from .retired_dirs import retired_dir_candidates, retired_dirs
from .snapshot import Snapshot
from .write_plan import WritePlan

ROLLBACK_MODIFIED_MESSAGE = ("Rollback refused: locally modified managed file(s): {joined}; copy your changes elsewhere "
                             "and restore the files (or delete them), then run rollback again")


@dataclass(frozen=True)
class BackupSlot:
    """A retained Backup slot as the command read it: its Lock, config and Runtime directory."""

    lock: dict[str, Any]
    config: dict[str, Any]
    vendor_dir: Path
    # Hash of every file of the slot's Runtime (path under `vendor_rulebook/`), read by the command.
    vendor_files: Mapping[str, str] = field(default_factory=dict)
    # AD-20 Runtime digest of the slot's Runtime: the Pin when an alpha.1 slot Lock is upgraded (Story 2.3).
    runtime_digest: str = ""
    # Story 2.6b: why the slot's Runtime does not match its own Lock's Pin (`backup.slot_runtime_problem`); None: it does.
    runtime_problem: str | None = None
    # Story 2.9 (AD-22): why the slot descriptor `meta.json` fails `backup-slot.schema.json`; None: it matches.
    descriptor_problem: str | None = None
    # Story 8.7 (FR-32): Skill rows of the slot Runtime's Workflow contract (`hosts.read_runtime_skill_catalog`).
    skill_catalog: tuple[SkillRow, ...] = ()


def guard_rollback_target(to_version: str) -> None:
    """`rollback --to` takes only a full SemVer (Story 2.9, LC-15): else `INVALID_SEMVER` (exit 2, `ERROR`)."""
    try:
        parse_semver(to_version)
    except InvalidError as e:
        raise InvalidError(f"rollback --to needs a full SemVer version such as 4.0.0-alpha.1, got {to_version!r}",
                           reason_code="INVALID_SEMVER") from e


def guard_backup_integrity(slot: BackupSlot, to_version: str | None = None) -> None:
    """Refuse a Backup slot whose Runtime does not match its own Lock's Pin, or (given `to_version`, the slot's
    label) whose Lock pins another version (Story 2.6b, LC-03), or whose descriptor fails its schema (Story 2.9)."""
    problems = []
    if slot.descriptor_problem is not None:
        problems.append(f"slot descriptor: {slot.descriptor_problem}")
    if to_version is not None and slot.lock.get("runtimeVersion") != to_version:
        problems.append(f"slot Lock pins {slot.lock.get('runtimeVersion')!r}")
    if slot.runtime_problem is not None:
        problems.append(slot.runtime_problem)
    if problems:
        raise ConflictError(f"Backup slot for {to_version} failed its integrity check and was not used: "
                            + "; ".join(problems), reason_code="BACKUP_INTEGRITY_FAILED")


def rollback_hosts(snap: Snapshot, schemas: Mapping[int, dict[str, Any]] | None = None) -> list[str]:
    """Hosts after `rollback`: the current config's (AD-9), never the Backup slot's copy of the config."""
    return config_hosts(convert_config(snap.config, schemas=schemas)[0])


def rollback_exports(current_lock: Mapping[str, Any] | None, slot_lock: Mapping[str, Any]) -> dict[str, str]:
    """format -> path the Lock records after `rollback`: the slot Lock's record over the current one, per format."""
    return {**lock_tokens_exports(current_lock), **lock_tokens_exports(slot_lock)}


def plan_rollback(snap: Snapshot, slot: BackupSlot, projected: dict[str, bytes], *, apply: bool,
                  schemas: Mapping[int, dict[str, Any]] | None = None,
                  skill_projection: Mapping[str, Any] | None = None,
                  export_files: Mapping[str, Mapping[str, str]] | None = None) -> WritePlan:
    """Plan of `rollback`: Backup slot Runtime, its Skill projection, Managed blocks and Lock (never the config).

    `schemas` (from `config.load_schemas`) keeps the plan free of IO; None reads them (Story 2.12). `export_files`:
    the `rollback_exports` rendered from the slot's Runtime (format -> {path: text}); None keeps the current record
    and export files as they are."""
    guard_backup_integrity(slot)
    managed = snap.manifest
    guard_modified_managed(snap, ROLLBACK_MODIFIED_MESSAGE)  # Story 2.5, LC-02
    guard_foreign_runtime_files(snap, slot.vendor_files)
    guard_unmanaged_writes(snap, projected, seeded_paths(managed))  # Story 2.4, LC-01
    exports = plan_export_writes(snap, lock_tokens_exports(snap.lock), export_files or {}, refusal="Rollback refused")
    cfg = convert_config(snap.config, schemas=schemas)[0]
    hosts = config_hosts(cfg)
    file_writes: dict[str, bytes] = {**projected, **exports.file_writes}
    new_managed_files = {**{rel: e for rel, e in other_source_entries(managed).items() if rel not in exports.drop},
                         **{rel: managed_entry(sha256_bytes(c), SOURCE_RUNTIME) for rel, c in projected.items()},
                         **exports.entries}

    body = managed_instruction_body(slot.lock["runtimeVersion"], hosts, cfg.get("profiles", []), slot.skill_catalog)
    cover = instruction_cover(snap, hosts)  # Story 8.7 (FR-32): smallest set of files, imports followed
    kept_files = list(cover.files)
    block_writes, block_entries = plan_instruction_blocks(snap, kept_files, body, only_changed=False)
    file_writes.update(block_writes)
    dropped_writes, dropped_deletes, kept_blocks = plan_dropped_blocks(snap, kept_files)  # Story 2.12 (LC-11)
    file_writes.update(dropped_writes)
    new_managed_blocks: dict[str, Any] = {**kept_blocks, **block_entries}

    file_deletes = sorted(({*runtime_entries(managed), *dropped_deletes} - set(projected.keys()))
                          | set(exports.file_deletes))  # Story 2.5: own source; Story 6.8 follow-up: moved exports
    file_deletes = [rel for rel in file_deletes if rel not in unproven_exports(snap, file_deletes)]  # Story 6.8 f/u
    remove_dirs = retired_dirs(snap, file_deletes, retired_dir_candidates(snap, projected))  # Story 8.4
    new_managed = build_managed_manifest(
        new_managed_files, new_managed_blocks, seeded=seeded_paths(managed),
        directories=[d for d in framework_dirs(snap, file_writes, runtime=True) if d not in remove_dirs])
    new_lock = slot.lock
    if is_legacy_lock(slot.lock):  # Story 2.3: a slot kept by alpha.1 is restored with a `schemaVersion` 2 Lock
        guard_legacy_pin(slot.lock, slot.vendor_files, "backup slot vendor_rulebook")
        new_lock = upgrade_lock(slot.lock, slot.runtime_digest)
    new_lock = lock_with_hosts(new_lock, hosts)  # Story 2.12: Lock `adapters` = the config's Hosts
    new_lock = lock_with_tokens_exports(new_lock, exports.exports)  # Story 6.8 follow-up
    envelope = {
        "action": "rollback",
        "applied": apply,
        "fromVersion": (snap.lock or {})["runtimeVersion"],
        "toVersion": slot.lock["runtimeVersion"],
        "configDiff": preview_json_diff(snap.config, slot.config),
        "filesWritten": sorted(file_writes.keys()),
        "filesDeleted": file_deletes,
        "formatUpgrades": format_upgrades(snap),
        "instructionLinks": instruction_link_entries(snap.instruction_links),  # Story 2.13 (LC-18)
        "skillProjection": dict(skill_projection or {}),  # Story 8.4 (FR-31)
        "instructionFiles": cover.report(),  # Story 8.7 (FR-32)
        "directoriesToRemove": sorted(remove_dirs),
        "tokensExports": new_lock.get("tokensExports", []),  # Story 6.8 follow-up
    }
    return with_operations(snap, WritePlan(
        tx_kind="rollback", envelope=envelope, staged_vendor=slot.vendor_dir, file_writes=file_writes,
        file_deletes=file_deletes, new_lock=new_lock, new_managed=new_managed, staged_files=slot.vendor_files,
        remove_dirs=tuple(remove_dirs)))
