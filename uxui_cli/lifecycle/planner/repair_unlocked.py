"""`uxui repair` of a damaged Journal when there is no Lock (AD-7, AD-8). Pure.

Two crashes leave this: an `uninstall` killed after it deleted the Lock (everything it had to remove is gone), and a
first `init` killed before it wrote one. Without a Lock no preimage set can be told to belong to a Transaction that
must be undone, and nothing on disk is proven to be the Framework's by the Journal, so no project file is deleted,
replaced or put back. `repair` only leaves the damaged Journal behind, which every write command stops at; `init`
then completes or adopts what is there. Before the Transaction directories are swept, what may be the only copy of
user content is saved: `lost_preimages` names each preimage whose content the file on disk no longer has.
"""
from __future__ import annotations

from typing import Any, NamedTuple

from ..kept_preimages import PREIMAGES_KEPT_FIELD
from ..layout import LEGACY_RUNTIME_PRE_PREFIX, PREIMAGE_DIR_PREFIX, RUNTIME_PRE_PREFIX, kept_preimage_rel
from ..recovery_policy import OwnershipProof, same_user_text
from .repair_snapshot import RepairSnapshot

_MOVED_AWAY = (RUNTIME_PRE_PREFIX, LEGACY_RUNTIME_PRE_PREFIX)


class SavedPreimage(NamedTuple):
    tx_id: str
    rel: str
    data: bytes


def lost_preimages(snap: RepairSnapshot, proof: OwnershipProof) -> tuple[SavedPreimage, ...]:
    out: list[SavedPreimage] = []
    for pre in snap.preimage_sets:
        tx_id = pre.dir_rel.rsplit("/", 1)[-1][len(PREIMAGE_DIR_PREFIX):]
        for rel, state in sorted(pre.preimages.items()):
            now = pre.targets[rel].data
            if state.data is None or now == state.data or proof.internal(rel) or proof.recorded(rel, state.data):
                continue
            if now is not None and same_user_text(rel, now, state.data):
                continue  # an instruction file: only its Managed block differs
            out.append(SavedPreimage(tx_id, rel, state.data))
    return tuple(out)


def moved_away_runtimes(snap: RepairSnapshot) -> tuple[str, ...]:
    """Runtime directories a Transaction moved away: they go with the sweep, a user file in one does not."""
    return tuple(sorted(rel for rel in snap.runtime_candidates if rel.rsplit("/", 1)[-1].startswith(_MOVED_AWAY)))


def moved_away_tx_id(rel: str) -> str:
    name = rel.rsplit("/", 1)[-1]
    return next(name[len(p):] for p in _MOVED_AWAY if name.startswith(p))


def unlocked_report(saved: tuple[SavedPreimage, ...], mode: str, ignored: list[str]) -> dict[str, Any]:
    """The Envelope's `repair` object."""
    kept: dict[str, str] = {}
    for tx_id, rel, _ in saved:
        kept[rel if rel not in kept else f"{PREIMAGE_DIR_PREFIX}{tx_id}/{rel}"] = kept_preimage_rel(tx_id, rel)
    return {"mode": mode, "runtime": None, "restored": [], "removed": [], "kept": sorted({s.rel for s in saved}),
            "ignored": ignored, "direction": None, "preimageSet": None, **({PREIMAGES_KEPT_FIELD: kept} if kept else {}),
            "note": ("No Lock: no project file was removed or put back. The project is not installed; run "
                     "`uxui init --apply` to install UXUI (and then `uxui uninstall --apply` to remove what an interrupted "
                     "first `init` left)")}
