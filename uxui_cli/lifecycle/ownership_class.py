"""`classify` (module `ownership_class` so the name does not shadow the function in the barrel): the one place that sorts a Consumer repo file into an ownership class (AD-8, Story 2.2).

Every write decision that compares a file with the Ownership manifest goes through here. The `seeded`
set is a parameter: commands pass `seeded_paths(manifest)`, the manifest's `seeded` entry or, for an
alpha.1 manifest, `ALPHA1_SEEDED_PATHS` (Story 2.3). No path list lives in this module.
"""
from __future__ import annotations

from typing import Any, Collection, Mapping

from .line_endings import same_text

MANAGED = "managed"
MODIFIED_MANAGED = "modified-managed"
SEEDED = "seeded"
UNMANAGED = "unmanaged"
OWNERSHIP_CLASSES = (MANAGED, MODIFIED_MANAGED, SEEDED, UNMANAGED)


def classify(rel: str, current_sha256: str | None, manifest: Mapping[str, Any], seeded: Collection[str], *,
             data: bytes | None = None) -> str:
    """Ownership class of `rel` whose current content hash is `current_sha256` (`None`: no regular file).

    `seeded`: created once by the Framework, then the user's. `managed`: listed in the manifest's
    `files` with the same hash. `modified-managed`: listed with another hash (or no file). Else `unmanaged`.
    Story 8.7: a drift decision passes the file's `data`; text equal to the recorded hash up to line endings
    (`line_endings.same_text`) is then `managed`. Recovery passes no `data` and keeps the exact comparison.
    """
    if rel in seeded:
        return SEEDED
    meta = manifest.get("files", {}).get(rel)
    if meta is None:
        return UNMANAGED
    if current_sha256 == meta["sha256"] or (data is not None and same_text(data, meta["sha256"])):
        return MANAGED
    return MODIFIED_MANAGED


def recorded_hash(rel: str, manifest: Mapping[str, Any]) -> str | None:
    """Hash the manifest recorded for `rel` (A6-R1: it names the render a file came from; it proves no ownership)."""
    meta = manifest.get("files", {}).get(rel)
    return meta.get("sha256") if isinstance(meta, Mapping) else None
