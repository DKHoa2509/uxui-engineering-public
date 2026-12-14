"""Write-command pipeline of `lifecycle` (AD-6, Story 2.2): snapshot -> pure plan -> committer.

Internal to `lifecycle`: commands import from here. Snapshot readers are the only IO before the plan;
the `plan_*`/`guard_*` functions are pure; `run_write` runs a command's snapshot-and-plan step, then takes
the lock, recovers an open Journal, re-snapshots (re-plan or `STALE_PLAN`) and commits (Story 2.6a).
Dry-run is this pipeline stopped after the plan.
"""
from __future__ import annotations

from .committer import BuildPlan, run_write
from .formats import format_upgrades, framework_dirs, guard_legacy_pin
from .init_plan import (
    ConfigPlan,
    InitOptions,
    init_capture_paths,
    instruction_files,
    plan_init,
    plan_init_config,
)
from .instruction_files import instruction_cover, with_import_targets
from .installed_root import require_installed_root
from .manifest_guard import require_valid_manifest
from .repair_plan import MODE_REBUILD, MODE_RECOVER, RepairPlan, plan_repair
from .repair_runner import run_repair
from .repair_snapshot import RepairSnapshot, take_repair_snapshot
from .rollback_plan import (
    BackupSlot,
    guard_backup_integrity,
    guard_rollback_target,
    plan_rollback,
    rollback_exports,
    rollback_hosts,
)
from .operations import OPERATION_KEYS, is_noop, plan_operations
from .reinstall_guard import installed_version
from .retired_dirs import retired_dir_candidates
from .snapshot import (
    CONFIG_REL,
    Snapshot,
    take_snapshot,
    with_backup_slots,
    with_dir_entries,
    with_dirs,
    with_manifest,
    with_paths,
    with_runtime_presence,
)
from .baseline_paths import baseline_rel, guard_baseline_on_disk  # Story 7.4 follow-up
from .baseline_plan import BaselineRequest, guard_baseline_source, moved_baselines, plan_baseline  # Stories 7.4, 7.5a
from .export_paths import PATH_BOUNDARY_DENIED, export_out_rel  # Story 6.8
from .export_trust import with_export_hashes  # Story 6.8 follow-up
from .tokens_export_plan import (  # Story 6.8
    DEFAULT_EXPORT_DIR,
    TokensExportRequest,
    export_capture_paths,
    export_targets,
    plan_tokens_export,
)
from .trust_guard import ALLOW_UNTRUSTED_FLAG, TrustPolicy, guard_runtime_trust
from .uninstall_plan import RETAINED_CUSTOMER_PATHS, plan_uninstall, uninstall_capture_paths, uninstall_dir_candidates
from .update_plan import UpdateOptions, guard_update, guard_update_flags, plan_update, update_hosts
from .write_plan import BackupRequest, StagedRuntime, WritePlan

__all__ = [
    "BaselineRequest",
    "baseline_rel",
    "guard_baseline_on_disk",
    "guard_baseline_source",
    "moved_baselines",
    "plan_baseline",
    "DEFAULT_EXPORT_DIR",
    "PATH_BOUNDARY_DENIED",
    "TokensExportRequest",
    "export_capture_paths",
    "export_out_rel",
    "export_targets",
    "plan_tokens_export",
    "ALLOW_UNTRUSTED_FLAG",
    "MODE_REBUILD",
    "MODE_RECOVER",
    "RepairPlan",
    "RepairSnapshot",
    "plan_repair",
    "run_repair",
    "take_repair_snapshot",
    "CONFIG_REL",
    "OPERATION_KEYS",
    "installed_version",
    "is_noop",
    "RETAINED_CUSTOMER_PATHS",
    "BackupRequest",
    "BuildPlan",
    "BackupSlot",
    "ConfigPlan",
    "InitOptions",
    "Snapshot",
    "StagedRuntime",
    "TrustPolicy",
    "UpdateOptions",
    "WritePlan",
    "format_upgrades",
    "framework_dirs",
    "guard_legacy_pin",
    "guard_backup_integrity",
    "guard_rollback_target",
    "guard_runtime_trust",
    "guard_update",
    "guard_update_flags",
    "init_capture_paths",
    "instruction_cover",
    "instruction_files",
    "plan_init",
    "plan_operations",
    "plan_init_config",
    "plan_rollback",
    "plan_uninstall",
    "plan_update",
    "require_installed_root",
    "retired_dir_candidates",
    "require_valid_manifest",
    "rollback_exports",  # Story 6.8 follow-up
    "rollback_hosts",
    "run_write",
    "take_snapshot",
    "uninstall_capture_paths",
    "uninstall_dir_candidates",
    "update_hosts",
    "with_backup_slots",
    "with_dir_entries",
    "with_dirs",
    "with_export_hashes",  # Story 6.8 follow-up
    "with_manifest",
    "with_import_targets",
    "with_paths",
    "with_runtime_presence",
]
