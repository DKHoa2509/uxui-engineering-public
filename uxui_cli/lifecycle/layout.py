"""Consumer repo paths owned by lifecycle: Transaction directory, Journal, Backup slots, Runtime directory.

alpha.1 values moved unchanged from `uxui_cli/lifecycle.py` (Story 2.1c). Story 2.7: the open Journal's place is
declared by `frameworkdata` (AD-22); the Transaction directory names of a `schemaVersion` 2 Journal are below.
"""
from __future__ import annotations

from ..frameworkdata import OPEN_JOURNAL_REL

TX_DIR_REL = ".uxui/transactions"
TX_LOCK_REL = ".uxui/transactions/.lock"
# Story 2.8 (FR-5, AD-8): ignore file of the Transaction directory (`txdir.py`); the root `.gitignore` is never touched.
TX_IGNORE_REL = ".uxui/transactions/.gitignore"
ACTIVE_TX_REL = OPEN_JOURNAL_REL
BACKUPS_DIR_REL = ".uxui/transactions/backups"
VENDOR_REL = "vendor/rulebook"

# Story 2.7 (AD-7): per-Transaction directories under TX_DIR_REL. `pre-<txId>/` holds the file preimages at their
# project-relative paths plus the `.complete` marker; `runtime-pre-<txId>/` the Runtime the Transaction moved away;
# `runtime-new-<txId>/` the new Runtime while it is copied (renamed into place once complete).
PREIMAGE_DIR_PREFIX = "pre-"
RUNTIME_PRE_PREFIX = "runtime-pre-"
RUNTIME_NEW_PREFIX = "runtime-new-"
# alpha.1 Journal: the Runtime moved away by the Transaction (read by the legacy recovery only).
LEGACY_RUNTIME_PRE_PREFIX = "vendor-pre-"
PREIMAGE_COMPLETE_NAME = ".complete"
# Preimages of files recovery did not restore (`kept_preimages.py`): the user's, so never in TX_WORK_PREFIXES.
KEPT_PREIMAGE_PREFIX = "kept-"
# Backup slot being built (renamed into BACKUPS_DIR_REL when complete) and pruned slot being deleted (`backup.py`).
SLOT_NEW_PREFIX = "slot-new-"
SLOT_OLD_PREFIX = "slot-old-"
TX_WORK_PREFIXES = (PREIMAGE_DIR_PREFIX, RUNTIME_PRE_PREFIX, RUNTIME_NEW_PREFIX, LEGACY_RUNTIME_PRE_PREFIX,
                    SLOT_NEW_PREFIX, SLOT_OLD_PREFIX)


def preimage_dir_rel(tx_id: str) -> str:
    return f"{TX_DIR_REL}/{PREIMAGE_DIR_PREFIX}{tx_id}"


def kept_preimage_rel(tx_id: str, rel: str) -> str:
    return f"{TX_DIR_REL}/{KEPT_PREIMAGE_PREFIX}{tx_id}/{rel}"


def runtime_pre_rel(tx_id: str) -> str:
    return f"{TX_DIR_REL}/{RUNTIME_PRE_PREFIX}{tx_id}"


def runtime_new_rel(tx_id: str) -> str:
    return f"{TX_DIR_REL}/{RUNTIME_NEW_PREFIX}{tx_id}"


def legacy_runtime_pre_rel(tx_id: str) -> str:
    return f"{TX_DIR_REL}/{LEGACY_RUNTIME_PRE_PREFIX}{tx_id}"


def slot_new_rel(slot_name: str) -> str:
    return f"{TX_DIR_REL}/{SLOT_NEW_PREFIX}{slot_name}"


def slot_old_rel(slot_name: str) -> str:
    return f"{TX_DIR_REL}/{SLOT_OLD_PREFIX}{slot_name}"
