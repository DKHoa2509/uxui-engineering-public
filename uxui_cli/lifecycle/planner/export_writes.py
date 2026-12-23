"""Writes of `tokens export` outputs, shared by `tokens export` and `rollback` (Story 6.8 and its follow-up; FR-23;
AD-6, AD-8, AD-22). Pure.

Input: the snapshot, the format -> path record the Lock holds now and the rendered file set (format -> {path: text}).
Each format has one export: a format written to a new path moves (its old file is deleted when it is still the managed
bytes of source `tokens-export`). Guards: an export file of source `tokens-export` edited on disk (more than its line
endings) stops the command with `MODIFIED_MANAGED_FILE` (exit 4, 0 bytes); a target another Framework source manages, or holding an Unmanaged or
`seeded` file with other bytes, is `UNMANAGED_COLLISION`. Story 6.8 follow-up: an existing file the zone admits by
its export file name alone is replaced only when, up to line endings, it already equals the new export or an export
rebuilt from a trusted Runtime tree (`export_trust`); else `MODIFIED_MANAGED_FILE` (the manifest hash proves nothing).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from ...kernel import ConflictError, sha256_bytes
from ..line_endings import same_text
from ..ownership import SOURCE_TOKENS_EXPORT, managed_entry, seeded_paths
from ..ownership_class import MODIFIED_MANAGED, classify
from .collisions import guard_unmanaged_writes
from .drift import MODIFIED_MANAGED_FIELD, entry_source
from .export_trust import unproven_exports
from .snapshot import Snapshot


@dataclass(frozen=True)
class ExportWrites:
    # One `{path, format, action}` per output file (`create`, `replace`, `unchanged`).
    report: list[dict[str, str]]
    # Output files whose bytes differ from the disk.
    file_writes: dict[str, bytes]
    # Old files of moved formats, still the managed bytes.
    file_deletes: list[str]
    # Ownership manifest `files` entries: `drop` leaves, `entries` (source `tokens-export`) come in.
    drop: frozenset[str]
    entries: dict[str, dict[str, Any]]
    # format -> path the Lock records after the command.
    exports: dict[str, str]


def plan_export_writes(snap: Snapshot, recorded: Mapping[str, str], files: Mapping[str, Mapping[str, str]], *,
                       refusal: str) -> ExportWrites:
    """Writes, deletes and manifest entries of the export files `files`. `refusal`: the start of the message of a
    `MODIFIED_MANAGED_FILE` refusal (`Refusing tokens export`, `Rollback refused`)."""
    targets: dict[str, bytes] = {}
    exports = dict(recorded)
    report: list[dict[str, str]] = []
    moved: list[str] = []
    for fmt in sorted(files):
        ((rel, text),) = files[fmt].items()
        data = text.encode("utf-8")
        st = snap.file(rel)
        action = "create" if not st.exists else ("unchanged" if st.sha256 == sha256_bytes(data) else "replace")
        report.append({"path": rel, "format": fmt, "action": action})
        targets[rel] = data
        old = recorded.get(fmt)
        if old is not None and old != rel and old not in targets:
            moved.append(old)
        exports[fmt] = rel
    moved = [rel for rel in moved if rel not in targets]
    _guard_owned(snap, [*targets, *moved], targets, refusal)
    owned = snap.manifest.get("files", {})
    file_deletes = sorted(rel for rel in moved if snap.file(rel).is_file and rel in owned
                          and entry_source(owned[rel]) == SOURCE_TOKENS_EXPORT)
    file_deletes = [rel for rel in file_deletes if rel not in unproven_exports(snap, file_deletes)]  # Story 6.8 f/u
    return ExportWrites(
        report=report,
        file_writes={rel: data for rel, data in targets.items() if snap.file(rel).sha256 != sha256_bytes(data)},
        file_deletes=file_deletes, drop=frozenset(moved),
        entries={rel: managed_entry(sha256_bytes(data), SOURCE_TOKENS_EXPORT) for rel, data in targets.items()},
        exports=exports)


def _guard_owned(snap: Snapshot, touched: list[str], writes: Mapping[str, bytes], refusal: str) -> None:
    files = snap.manifest.get("files", {})
    seeded = seeded_paths(snap.manifest)
    modified = sorted(rel for rel in touched if rel in files and entry_source(files[rel]) == SOURCE_TOKENS_EXPORT
                      and snap.file(rel).exists
                      and classify(rel, snap.file(rel).sha256, snap.manifest, seeded,
                                   data=snap.file(rel).data) == MODIFIED_MANAGED)
    if modified:
        raise ConflictError(
            f"{refusal}: locally modified export file(s): {', '.join(modified)}; move your changes out "
            "(or delete the file), then run the command again", reason_code="MODIFIED_MANAGED_FILE", paths=modified,
            fields={MODIFIED_MANAGED_FIELD: modified})
    foreign = sorted(rel for rel in writes if rel in files and entry_source(files[rel]) != SOURCE_TOKENS_EXPORT)
    if foreign:
        raise ConflictError(f"Refusing to overwrite file(s) another Framework source manages: {', '.join(foreign)}; "
                            "export into another directory", reason_code="UNMANAGED_COLLISION", paths=foreign)
    guard_unmanaged_writes(snap, writes, seeded)
    changed = [rel for rel, data in writes.items()
               if snap.file(rel).exists and not same_text(snap.file(rel).data or b"", sha256_bytes(data))]
    unproven = unproven_exports(snap, changed)  # Story 6.8 follow-up: a forged manifest entry never allows an overwrite
    if unproven:
        raise ConflictError(
            f"{refusal}: file(s) not proven to be a Framework token export: {', '.join(unproven)}; their bytes match "
            "no export rebuilt from a trusted Runtime. Move or delete the file(s), or export with another --out, "
            "then run the command again", reason_code="MODIFIED_MANAGED_FILE", paths=unproven,
            fields={MODIFIED_MANAGED_FIELD: unproven})
