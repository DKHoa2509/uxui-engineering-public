"""What a pure planner hands to the committer (AD-6, Story 2.2): bytes to write, paths to delete, Lock."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from ...hosts import SkillRow


@dataclass(frozen=True)
class StagedRuntime:
    """A Runtime tree validated and staged outside the Consumer repo, with its Host Skill projection."""

    version: str
    manifest_sha256: str
    # AD-20 Runtime digest of the staged tree: the Pin of the `schemaVersion` 2 Lock (Story 2.3).
    runtime_digest: str
    asset_name: str
    # None: no Release artifact (the CLI install's payload; Story 2.10a, LC-13).
    asset_sha256: str | None
    vendor_dir: Path
    projected: dict[str, bytes] = field(default_factory=dict)
    # Story 8.4 (FR-31): Envelope field `skillProjection` of the Projection above (`hosts.SkillCover.report`).
    skill_projection: Mapping[str, Any] = field(default_factory=dict)
    # Hash of every file of the staged tree (path under the Runtime directory), read by the command.
    files: Mapping[str, str] = field(default_factory=dict)
    # Story 2.10a: staged from the CLI install's payload (a local build: Lock `channel` `dev`).
    local_build: bool = False
    # Story 8.7 (FR-32): Skill rows of the staged tree's Workflow contract, for the Managed block's Skill table.
    skill_catalog: tuple[SkillRow, ...] = ()


@dataclass(frozen=True)
class BackupRequest:
    """Backup slot `update` keeps of the installed Runtime (L-14); published only after the Lock (Story 2.9)."""

    old_lock: dict[str, Any]
    old_cfg_bytes: bytes | None
    # Slot directory name, chosen by the command before planning so the plan can list the slot's files.
    slot_name: str
    # Slots kept after publishing, newest first, one per version (config `lifecycle.backupRetention`, Story 2.9).
    retention: int


@dataclass(frozen=True)
class WritePlan:
    """Result of a planner. `envelope` is the dry-run Envelope; the committer adds the Transaction."""

    tx_kind: str
    envelope: dict[str, Any]
    staged_vendor: Path | None
    file_writes: dict[str, bytes]
    file_deletes: list[str]
    new_lock: dict[str, Any] | None
    new_managed: dict[str, Any] | None
    ensure_dirs: tuple[str, ...] = ()
    backup: BackupRequest | None = None
    # Files of the Runtime tree the commit installs (path under `vendor/rulebook/` -> SHA-256); None: Runtime not swapped.
    staged_files: Mapping[str, str] | None = None
    # alpha.1 Envelope shape: `init`/`install`/`update` report the recovered Journal, `rollback`/`uninstall` do not.
    report_recovery: bool = False
    # Story 2.13 (LC-10): directories `uninstall` removes after its commit when they are empty, deepest first, and
    # whether it deletes every Backup slot (`--purge-backups`).
    remove_dirs: tuple[str, ...] = ()
    purge_backups: bool = False
    # Story 5.6 (FR-55; AD-7, AD-8): seeded files `init` drafts at a repo-declared path (outside the Framework zone):
    # created by the committer after the commit, under the lock, only where nothing exists; never in a Journal.
    seeded_drafts: Mapping[str, bytes] = field(default_factory=dict)
    # `uninstall` of a repo that has no Lock once its open Journal is recovered: there is nothing left to commit.
    nothing_installed: bool = False
