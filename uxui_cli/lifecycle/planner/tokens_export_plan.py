"""Pure planner of `uxui tokens export` (Story 6.8; FR-23; AD-6, AD-8, AD-22).

Input: the snapshot, the export file set `cli` got from `tokens` (format -> {path: text}), the Lock the Runtime was
read against and its AD-20 digest. The command owns only Ownership manifest entries of source `tokens-export`: one
of them edited on disk stops it with `MODIFIED_MANAGED_FILE` (exit 4, 0 bytes); a target holding an Unmanaged or
`seeded` file with other bytes is `UNMANAGED_COLLISION`, one owned by another source too (`export_writes`). One
export per format: a format exported into a new directory moves (its old file is deleted when it is still the
managed bytes). The Lock
records `{format, path}` of each export (`frameworkdata.lock_with_tokens_exports`) in the same Transaction.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Mapping

from ...frameworkdata import LOCK_REL, lock_tokens_exports, lock_with_tokens_exports, upgrade_lock
from ...kernel import ConflictError, InvalidError
from ..layout import VENDOR_REL
from ..ownership import build_managed_manifest, seeded_paths
from .export_writes import plan_export_writes
from .formats import format_upgrades, framework_dirs, guard_legacy_pin, upgraded_entries
from .operations import with_operations
from .snapshot import Snapshot
from .write_plan import WritePlan

# Output directory of a format the Lock does not record yet, when `--out` is left out.
DEFAULT_EXPORT_DIR = "src"
TX_KIND = "tokens-export"


@dataclass(frozen=True)
class TokensExportRequest:
    # `--format`; None re-exports every format the Lock records.
    fmt: str | None
    # `--out` checked by `export_out_rel`; None: the recorded directory of the format, else `DEFAULT_EXPORT_DIR`.
    out_rel: str | None
    apply: bool


def export_targets(lock: Mapping[str, Any] | None, req: TokensExportRequest) -> dict[str, str]:
    """format -> output directory this run exports into."""
    recorded = lock_tokens_exports(lock)
    if req.fmt is None:
        if req.out_rel is not None:
            raise InvalidError("--out needs --format: pass the format to export into that directory")
        if not recorded:
            raise InvalidError(f"No token export is recorded in {LOCK_REL}; pass --format and --out")
        return {fmt: str(PurePosixPath(path).parent) for fmt, path in recorded.items()}
    if req.out_rel is not None:
        return {req.fmt: req.out_rel}
    old = recorded.get(req.fmt)
    return {req.fmt: str(PurePosixPath(old).parent) if old else DEFAULT_EXPORT_DIR}


def export_capture_paths(lock: Mapping[str, Any] | None, files: Mapping[str, Mapping[str, str]]) -> list[str]:
    """Paths the plan reads: every output file and the recorded file of each exported format."""
    recorded = lock_tokens_exports(lock)
    return sorted({*(rel for out in files.values() for rel in out), *(recorded[f] for f in files if f in recorded)})


def guard_runtime_unchanged(snap: Snapshot, based_on_lock: Mapping[str, Any] | None) -> None:
    """The files were rendered from the Runtime pinned by `based_on_lock`; another Lock now means a stale plan."""
    if snap.lock != based_on_lock:
        raise ConflictError(f"Plan is stale: {LOCK_REL} changed after the Runtime was read; run the command again",
                            reason_code="STALE_PLAN", paths=[LOCK_REL])


def plan_tokens_export(snap: Snapshot, req: TokensExportRequest, files: Mapping[str, Mapping[str, str]], *,
                       based_on_lock: Mapping[str, Any] | None, runtime_digest: str) -> WritePlan:
    """Plan of `tokens export`: the output files, the moved files deleted, the manifest and the Lock."""
    guard_runtime_unchanged(snap, based_on_lock)
    old_lock: dict[str, Any] = dict(snap.lock or {})
    guard_legacy_pin(old_lock, snap.runtime_files, VENDOR_REL)  # Story 2.3: before the Lock is upgraded
    managed = snap.manifest
    writes = plan_export_writes(snap, lock_tokens_exports(old_lock), files, refusal="Refusing tokens export")
    owned = managed.get("files", {})
    new_files = {rel: meta for rel, meta in upgraded_entries(owned).items() if rel not in writes.drop}
    new_files.update(writes.entries)
    new_managed = build_managed_manifest(new_files, managed.get("managedBlocks", {}), seeded=seeded_paths(managed),
                                         directories=framework_dirs(snap, writes.file_writes, runtime=False))
    new_lock = lock_with_tokens_exports(upgrade_lock(old_lock, runtime_digest), writes.exports)
    envelope: dict[str, Any] = {
        "action": TX_KIND,
        "applied": req.apply,
        "projectRoot": str(snap.root),
        "runtimeVersion": old_lock.get("runtimeVersion"),
        "files": writes.report,
        "filesDeleted": writes.file_deletes,
        "tokensExports": new_lock.get("tokensExports", []),
        "formatUpgrades": format_upgrades(snap),
    }
    return with_operations(snap, WritePlan(
        tx_kind=TX_KIND, envelope=envelope, staged_vendor=None, file_writes=writes.file_writes,
        file_deletes=writes.file_deletes,
        new_lock=new_lock, new_managed=new_managed))
