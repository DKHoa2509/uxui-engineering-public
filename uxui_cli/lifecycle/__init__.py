"""lifecycle barrel: write commands, Transaction lock, Journal recovery, artifact intake (Story 2.1c);
`classify` and the pure planners of the AD-6 pipeline (Story 2.2); `postcondition_problems` (Story 2.6b);
Journal `schemaVersion` 2 schema check and the Framework zone (Story 2.7); `tokens_export_project` (Story 6.8).

Import only from here (`from uxui_cli.lifecycle import ...`); read-only Consumer repo state for the
`context` services `status`/`doctor` (Story 4.1a) comes from the child barrel `uxui_cli.lifecycle.inspect`. This package imports only the `kernel`, `frameworkdata`,
`hosts` and `config` barrels (AD-1).
"""
from __future__ import annotations

from .artifact import validate_and_extract_zip
from .backup import slots_to_prune
from .slot_descriptor import DESCRIPTOR_SCHEMA_VERSION as BACKUP_SLOT_SCHEMA_VERSION, descriptor_errors as backup_slot_errors
from .ownership_class import MANAGED, MODIFIED_MANAGED, OWNERSHIP_CLASSES, SEEDED, UNMANAGED, classify
from .commands import baseline_project  # Story 7.4
from .commands import init_project, repair_project, rollback_project, tokens_export_project, uninstall_project, update_project
from .journal import CRASH_MID_RUNTIME_COPY
from .journal_format import JOURNAL_SCHEMA_VERSION, STATES as JOURNAL_STATES, journal_errors
from .recovery import recover_incomplete_transaction
from .seeded_drafts import write_seeded_drafts
from .zone import SEEDED_ALLOWLIST, FrameworkZone, framework_zone
from .lock import project_lock
from .managed_block import MARKER_ID_DEFAULT, merge_managed_block, remove_managed_block
from .filestate import FileState, file_state_of
from .ownership import (
    SOURCE_TOKENS_EXPORT,
    SOURCE_BASELINE,
    ALPHA1_SEEDED_PATHS,
    MANAGED_MANIFEST_REL,
    MANAGED_MANIFEST_SCHEMA_VERSION,
    SOURCE_RUNTIME,
    detect_managed_drift,
    load_managed_manifest,
    managed_manifest_errors,
    seeded_paths,
)
from .postcondition import postcondition_problems
from .cleanup import remove_empty_dirs  # Story 2.13
from .relpath import is_safe_rel  # Story 2.13
from .planner import (
    BackupSlot,
    InitOptions,
    Snapshot,
    StagedRuntime,
    TokensExportRequest,
    BaselineRequest,
    TrustPolicy,
    export_out_rel,
    UpdateOptions,
    WritePlan,
    plan_init,
    plan_init_config,
    plan_rollback,
    plan_uninstall,
    plan_update,
)

__all__ = [
    "SOURCE_BASELINE",
    "BaselineRequest",
    "baseline_project",
    "SOURCE_TOKENS_EXPORT",
    "TokensExportRequest",
    "export_out_rel",
    "tokens_export_project",
    "CRASH_MID_RUNTIME_COPY",
    "FrameworkZone",
    "JOURNAL_SCHEMA_VERSION",
    "JOURNAL_STATES",
    "ALPHA1_SEEDED_PATHS",
    "BACKUP_SLOT_SCHEMA_VERSION",
    "MANAGED",
    "MANAGED_MANIFEST_REL",
    "MANAGED_MANIFEST_SCHEMA_VERSION",
    "MARKER_ID_DEFAULT",
    "MODIFIED_MANAGED",
    "OWNERSHIP_CLASSES",
    "SOURCE_RUNTIME",
    "SEEDED",
    "SEEDED_ALLOWLIST",
    "UNMANAGED",
    "BackupSlot",
    "FileState",
    "InitOptions",
    "Snapshot",
    "StagedRuntime",
    "TrustPolicy",
    "UpdateOptions",
    "WritePlan",
    "backup_slot_errors",
    "classify",
    "detect_managed_drift",
    "file_state_of",
    "framework_zone",
    "init_project",
    "journal_errors",
    "load_managed_manifest",
    "managed_manifest_errors",
    "merge_managed_block",
    "plan_init",
    "plan_init_config",
    "plan_rollback",
    "plan_uninstall",
    "plan_update",
    "postcondition_problems",
    "project_lock",
    "recover_incomplete_transaction",
    "write_seeded_drafts",
    "remove_managed_block",
    "rollback_project",
    "slots_to_prune",
    "seeded_paths",
    "uninstall_project",
    "update_project",
    "repair_project",
    "validate_and_extract_zip",
    "is_safe_rel",
    "remove_empty_dirs",
]
