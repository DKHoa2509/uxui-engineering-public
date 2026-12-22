"""Pure planner of `uxui repair` (Story 2.8; FR-5, FR-8; AD-6, AD-7, AD-8; LC-09).

Mode `recover`: no Journal is open, or the open one is usable: the apply runs the recovery every write command runs
(`recovery.recover_incomplete_transaction`) and sweeps leftovers. Mode `rebuild`: the open Journal is damaged
(`journal_health.journal_problem`), so its content is not used; the consistent state comes from the Lock (the
commit marker, AD-7) and the preimages on disk:
- Runtime: kept when it matches the Pin; else replaced by a Runtime directory left in `.uxui/transactions/` that
  matches it (sorted, first match); none matching leaves the Runtime and the apply ends with `PIN_MISMATCH`.
- A preimage set `pre-<txId>/` whose `.uxui/lock.json` preimage equals the Lock on disk belongs to a Transaction
  that never wrote its Lock: each zone preimage whose bytes differ from the file goes back (bytes in place) when
  `recovery_policy.restore_decision` proves the Framework recorded the file (else listed in `kept`, the preimage
  saved for the user, `kept_preimages`). Files
  the newer Ownership manifest records and the preimage manifest does not were created by that Transaction: removed
  when they still hold the recorded hash, else kept. A set without a Lock preimage, or with another one, belongs to
  a Transaction whose Lock is on disk (committed): nothing is restored. Two such rollback sets are ambiguous:
  `INCOMPLETE_TRANSACTION`, nothing written.
- No Lock on disk: nothing is restored or removed (`repair_unlocked`).
- Then the damaged Journal is removed and the Transaction directory is swept.
Every path restored or removed lies in the fixed Framework zone (`zone.framework_zone`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from ...frameworkdata import LOCK_REL
from ...kernel import ConflictError, UxuiError, parse_json, sha256_bytes
from ..kept_preimages import PREIMAGES_KEPT_FIELD
from ..layout import ACTIVE_TX_REL, PREIMAGE_DIR_PREFIX, VENDOR_REL, kept_preimage_rel
from ..ownership import MANAGED_MANIFEST_REL
from ..ownership_class import MANAGED, classify
from ..recovery_policy import OwnershipProof, export_only, recorded_blocks, recorded_manifest, restore_decision
from ..zone import framework_zone
from .repair_created import pinned_runtime, projection_created
from .repair_snapshot import PreimageSet, RepairSnapshot
from .repair_unlocked import SavedPreimage, lost_preimages, moved_away_runtimes, unlocked_report

MODE_RECOVER, MODE_REBUILD = "recover", "rebuild"


@dataclass(frozen=True)
class RepairPlan:
    mode: str
    envelope: dict[str, Any]
    runtime_source: str | None = None
    restore: Mapping[str, bytes] = field(default_factory=dict)
    delete: tuple[str, ...] = ()
    # Preimages not put back (`kept`): saved for the user before the preimage directory goes. `tx_id` names them.
    keep_preimages: Mapping[str, bytes] = field(default_factory=dict)
    tx_id: str = ""
    runtime_consistent: bool = True
    # Without a Lock (`repair_unlocked`): preimages saved for the user, and Runtime directories searched for user files.
    saved: tuple[SavedPreimage, ...] = ()
    moved_away: tuple[str, ...] = ()

    def fingerprint(self) -> tuple[Any, ...]:
        """What the apply would do; a different value under the lock is `STALE_PLAN`."""
        return (self.mode, self.runtime_source, tuple(sorted((r, sha256_bytes(b)) for r, b in self.restore.items())),
                self.delete, tuple(sorted((r, sha256_bytes(b)) for r, b in self.keep_preimages.items())),
                tuple((s.tx_id, s.rel, sha256_bytes(s.data)) for s in self.saved), self.moved_away, self.envelope.get("repair"))


def _rollback_sets(snap: RepairSnapshot) -> list[PreimageSet]:
    lock_bytes = snap.lock_state.data
    return [s for s in snap.preimage_sets
            if LOCK_REL in s.preimages and s.preimages[LOCK_REL].data == lock_bytes]


def _manifest_files(data: bytes | None) -> dict[str, Any]:
    try:
        manifest = parse_json(data.decode("utf-8")) if data is not None else {}
    except (UxuiError, UnicodeDecodeError):
        return {}
    files = manifest.get("files") if isinstance(manifest, dict) else None
    return files if isinstance(files, dict) else {}


def _created_files(snap: RepairSnapshot, pre: PreimageSet) -> tuple[list[str], list[str]]:
    """Files the newer manifest records and the preimage manifest does not: (remove, keep)."""
    if MANAGED_MANIFEST_REL not in pre.preimages:
        return [], []
    old = _manifest_files(pre.preimages[MANAGED_MANIFEST_REL].data)
    now = snap.manifest.get("files", {}) if isinstance(snap.manifest, Mapping) else {}
    zone = framework_zone()
    remove: list[str] = []
    keep: list[str] = []
    for rel in sorted(set(now) - set(old)):
        state = snap.manifest_files.get(rel)
        if state is None or not state.is_file or not zone.contains(rel):
            continue
        # Story 6.8 follow-up: an export file the zone admits by name alone needs the rebuilt bytes, not the manifest.
        proven = (state.sha256 in snap.export_hashes if export_only(rel)
                  else classify(rel, state.sha256, snap.manifest, ()) == MANAGED)
        if proven:
            remove.append(rel)
        else:
            keep.append(rel)  # not the bytes the Framework recorded: never deleted
    return remove, keep


def _proof(snap: RepairSnapshot) -> OwnershipProof:
    trusted_skills = {rel: t for rel, t in snap.runtime_skills.items() if rel in snap.trusted_runtimes}
    return OwnershipProof(recorded_manifest(snap.manifest), tuple(trusted_skills.values()),
                          recorded_blocks(snap.manifest), snap.rendered_blocks, snap.export_hashes)


def _plan_without_lock(snap: RepairSnapshot, base: Mapping[str, Any]) -> RepairPlan:
    saved = lost_preimages(snap, _proof(snap))
    repair = unlocked_report(saved, MODE_REBUILD, sorted({rel for s in snap.preimage_sets for rel in s.ignored}))
    ops = {"create": [], "replace": [], "delete": [ACTIVE_TX_REL]}
    return RepairPlan(MODE_REBUILD, {**base, "repair": repair, "planOperations": ops}, saved=saved,
                      moved_away=moved_away_runtimes(snap))


def plan_repair(snap: RepairSnapshot, *, apply: bool) -> RepairPlan:
    journal = {"present": snap.journal_present, "path": ACTIVE_TX_REL,
               "usable": snap.journal_present and snap.journal_problem is None, "problem": snap.journal_problem}
    base: dict[str, Any] = {"action": "repair", "applied": apply, "projectRoot": str(snap.root), "journal": journal}
    if snap.journal_problem is None:
        repair = {"mode": MODE_RECOVER, "runtime": None, "restored": [], "removed": [], "kept": [], "ignored": []}
        ops = {"create": [], "replace": [], "delete": [ACTIVE_TX_REL] if snap.journal_present else []}
        return RepairPlan(MODE_RECOVER, {**base, "repair": repair, "planOperations": ops},
                          runtime_consistent=snap.runtime_matches_pin)

    if snap.lock is None:
        return _plan_without_lock(snap, base)
    source = None
    if not snap.runtime_matches_pin:
        source = next((rel for rel, ok in sorted(snap.runtime_candidates.items()) if ok), None)
    sets = _rollback_sets(snap)
    if len(sets) > 1:
        raise ConflictError("Cannot repair: several preimage sets in .uxui/transactions/ match the Lock ("
                            + ", ".join(s.dir_rel for s in sets) + "); keep the one of the interrupted Transaction",
                            reason_code="INCOMPLETE_TRANSACTION", paths=[s.dir_rel for s in sets])
    restore: dict[str, bytes] = {}
    unrestored: dict[str, bytes] = {}
    remove: list[str] = []
    keep: list[str] = []
    proof = _proof(snap)
    for pre in sets:
        remove, keep = _created_files(snap, pre)
        for rel, state in sorted(pre.preimages.items()):
            if state.data is None or pre.targets[rel].data == state.data:
                continue
            if restore_decision(rel, pre.targets[rel].data, state.data, proof):  # HIGH 1: recorded files only
                restore[rel] = state.data
            else:
                keep.append(rel)
                unrestored[rel] = state.data
        # MEDIUM 1: Skill projections of the Runtime the Transaction brought, found from the Runtime trees on disk.
        recorded = {*remove, *keep, *(snap.manifest.get("files", {}) if isinstance(snap.manifest, Mapping) else {})}
        more_remove, more_keep = projection_created(snap.runtime_skills, snap.skill_files, snap.trusted_runtimes,
                                                    pinned=pinned_runtime(snap.runtime_matches_pin, source),
                                                    recorded=recorded)
        remove = sorted({*remove, *more_remove})
        keep = sorted({*keep, *more_keep})
    ignored = sorted({rel for s in snap.preimage_sets for rel in s.ignored})
    runtime = {"matchesPin": snap.runtime_matches_pin, "restoreFrom": source,
               "problem": snap.runtime_problem if source is None else None}
    repair = {"mode": MODE_REBUILD, "runtime": runtime, "restored": sorted(restore), "removed": remove, "kept": keep,
              "ignored": ignored, "direction": "backward" if sets else "forward",
              "preimageSet": sets[0].dir_rel if sets else None}
    tx_id = sets[0].dir_rel.rsplit("/", 1)[-1][len(PREIMAGE_DIR_PREFIX):] if sets else ""
    if unrestored:
        repair[PREIMAGES_KEPT_FIELD] = {rel: kept_preimage_rel(tx_id, rel) for rel in sorted(unrestored)}
    ops = {"create": sorted(r for r in restore if not sets[0].targets[r].exists) if sets else [],
           "replace": sorted(([VENDOR_REL] if source else []) + [r for r in restore if sets[0].targets[r].exists]),
           "delete": sorted([*remove, ACTIVE_TX_REL])}
    return RepairPlan(MODE_REBUILD, {**base, "repair": repair, "planOperations": ops}, runtime_source=source,
                      restore=restore, delete=tuple(remove), keep_preimages=unrestored, tx_id=tx_id,
                      runtime_consistent=snap.runtime_matches_pin or source is not None)
