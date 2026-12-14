"""Pure planner of `uxui baseline` (Story 7.4; FR-52; AD-6, AD-8, AD-22).

Input: the snapshot, the Baseline text `cli` got from the pure `verify` function, its counts, the Lock the verify run
read the Runtime against and that Runtime's AD-20 digest. The Baseline is a Managed file of source `baseline`
(`ownership.SOURCE_BASELINE`) at `paths.baseline` (`baseline_paths.baseline_rel`; default under `paths.root`); this
command owns only its `baseline` entries. Story 7.4 follow-up (AD-8: the command owning an entry moves it when `paths`
changes): a `baseline` entry at another path is dropped from the manifest and its file deleted when its bytes still
equal the recorded hash; an edited file is kept (Envelope `baselineMoves`). Guards: the Baseline edited on disk after the command wrote it stops the plan with
`MODIFIED_MANAGED_FILE` (exit 4, 0 bytes); a file another source manages, an Unmanaged or a `seeded` file with other
bytes at that path is `UNMANAGED_COLLISION`. Unchanged bytes plan no write (two runs on unchanged code: same bytes).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from ...frameworkdata import lock_with_tokens_exports, lock_tokens_exports, upgrade_lock
from ...kernel import ConflictError, sha256_bytes
from ..layout import VENDOR_REL
from ..ownership import SOURCE_BASELINE, build_managed_manifest, managed_entry, seeded_paths
from ..ownership_class import MANAGED, MODIFIED_MANAGED, classify
from ..zone import framework_zone
from .baseline_paths import baseline_rel
from .collisions import guard_unmanaged_writes
from .drift import MODIFIED_MANAGED_FIELD, entry_source
from .formats import format_upgrades, framework_dirs, guard_legacy_pin, upgraded_entries
from .operations import with_operations
from .snapshot import Snapshot
from .tokens_export_plan import guard_runtime_unchanged
from .write_plan import WritePlan

TX_KIND = "baseline"
MODIFIED_MESSAGE = ("Refusing baseline: {rel} was edited after `uxui baseline` wrote it; move your changes out (or "
                    "delete the file), then run the command again")
FOREIGN_MESSAGE = "Refusing to overwrite {rel}: another Framework source manages it"


@dataclass(frozen=True)
class BaselineRequest:
    apply: bool
    rewrite: bool = False  # Story 7.5a: record every current Issue again (default: only shrink a Baseline on disk)


# Outcomes of a moved Baseline entry (Envelope `baselineMoves[].action`).
MOVE_DELETED, MOVE_KEPT, MOVE_MISSING = "deleted", "kept-modified", "missing"


def moved_baselines(manifest: Mapping[str, Any], rel: str) -> list[str]:
    """Paths of `baseline` entries other than `rel` the zone admits (the ones this command may move)."""
    zone = framework_zone()
    return sorted(p for p, meta in manifest.get("files", {}).items()
                  if p != rel and entry_source(meta) == SOURCE_BASELINE and zone.contains(p))


def _moves(snap: Snapshot, rel: str) -> tuple[list[str], list[dict[str, str]]]:
    """(files to delete, Envelope items) for the `baseline` entries left at an old `paths.baseline`."""
    deletes: list[str] = []
    moves: list[dict[str, str]] = []
    for old in moved_baselines(snap.manifest, rel):
        st = snap.file(old)
        unedited = st.exists and classify(old, st.sha256, snap.manifest, seeded_paths(snap.manifest)) == MANAGED
        action = MOVE_MISSING if not st.exists else (MOVE_DELETED if unedited else MOVE_KEPT)
        if action == MOVE_DELETED:
            deletes.append(old)
        moves.append({"from": old, "to": rel, "action": action})
    return deletes, moves


def guard_baseline_source(snap: Snapshot, rel: str) -> None:
    """`MODIFIED_MANAGED_FILE` for the Baseline edited on disk, `UNMANAGED_COLLISION` when another source manages
    it; run before the bytes on disk are read (Story 7.5a), so an edited Baseline is refused as such."""
    files = snap.manifest.get("files", {})
    st = snap.file(rel)
    if rel in files and entry_source(files[rel]) != SOURCE_BASELINE:
        raise ConflictError(FOREIGN_MESSAGE.format(rel=rel), reason_code="UNMANAGED_COLLISION", paths=[rel])
    seeded = seeded_paths(snap.manifest)
    if rel in files and st.exists and classify(rel, st.sha256, snap.manifest, seeded) == MODIFIED_MANAGED:
        raise ConflictError(MODIFIED_MESSAGE.format(rel=rel), reason_code="MODIFIED_MANAGED_FILE", paths=[rel],
                            fields={MODIFIED_MANAGED_FIELD: [rel]})


def guard_baseline_owned(snap: Snapshot, rel: str, data: bytes) -> None:
    """`guard_baseline_source`, then `UNMANAGED_COLLISION` for an Unmanaged or `seeded` file with other bytes."""
    guard_baseline_source(snap, rel)
    guard_unmanaged_writes(snap, {rel: data}, seeded_paths(snap.manifest))


def plan_baseline(snap: Snapshot, req: BaselineRequest, text: str, fields: Mapping[str, Any], *,
                  based_on_lock: Mapping[str, Any] | None, runtime_digest: str) -> WritePlan:
    """Plan of `baseline`: the Baseline file, its manifest entry and the Lock (upgraded like every write command).
    `fields`: the Envelope fields `verify` gave with the text (`baselineEntries`, Story 7.5a `baselineChanges`)."""
    guard_runtime_unchanged(snap, based_on_lock)
    rel = baseline_rel(snap.config)
    data = text.encode("utf-8")
    guard_baseline_owned(snap, rel, data)
    old_lock: dict[str, Any] = dict(snap.lock or {})
    guard_legacy_pin(old_lock, snap.runtime_files, VENDOR_REL)  # Story 2.3: before the Lock is upgraded
    st = snap.file(rel)
    action = "create" if not st.exists else ("unchanged" if st.sha256 == sha256_bytes(data) else "replace")
    writes = {} if action == "unchanged" else {rel: data}
    deletes, moves = _moves(snap, rel)
    managed = snap.manifest
    kept = {p: meta for p, meta in upgraded_entries(managed.get("files", {})).items()
            if p not in {m["from"] for m in moves}}
    new_files = {**kept, rel: managed_entry(sha256_bytes(data), SOURCE_BASELINE)}
    new_managed = build_managed_manifest(new_files, managed.get("managedBlocks", {}), seeded=seeded_paths(managed),
                                         directories=framework_dirs(snap, writes, runtime=False))
    new_lock = lock_with_tokens_exports(upgrade_lock(old_lock, runtime_digest), lock_tokens_exports(old_lock))
    envelope: dict[str, Any] = {
        "action": TX_KIND,
        "applied": req.apply,
        "projectRoot": str(snap.root),
        "runtimeVersion": old_lock.get("runtimeVersion"),
        "baselinePath": rel,
        "fileAction": action,
        "baselineMoves": moves,
        "rewrite": req.rewrite,
        **dict(fields),
        "formatUpgrades": format_upgrades(snap),
    }
    return with_operations(snap, WritePlan(tx_kind=TX_KIND, envelope=envelope, staged_vendor=None, file_writes=writes,
                                           file_deletes=deletes, new_lock=new_lock, new_managed=new_managed))
