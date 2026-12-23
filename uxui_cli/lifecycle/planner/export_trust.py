"""Story 6.8 follow-up (FR-5, FR-8, FR-23; AD-7, AD-8): what a write command may delete among export-named files.

The Framework zone admits `tokens export` file names in any directory (`zone.is_named_only`), so the repo-editable
Ownership manifest may carry a forged entry, with the real hash, for the user's own `src/tokens.ts`. `uninstall`,
`update`, `rollback` and `tokens export` (a moved export's old file) delete such a file only when its bytes equal an
export rebuilt in memory from a trusted Runtime tree (`recovery_proof.runtime_trusted`: it matches the Lock's Pin,
or its digest is trusted): the installed Runtime, or the Runtime of a Backup slot (an export rendered before `update`
is still proven). The manifest hash alone proves nothing. Recovery and `repair` follow the same rule.
`with_export_hashes` is the snapshot reader; `unproven_exports` is pure.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Collection, Iterable

from ...kernel import sha256_bytes
from ..backup import SLOT_VENDOR_DIR, slot_versions
from ..line_endings import line_ending_variants
from ..layout import BACKUPS_DIR_REL, VENDOR_REL
from ..recovery_policy import export_only
from ..recovery_proof import ExportProof, export_hashes, read_runtime_trees
from .snapshot import Snapshot


def with_export_hashes(snap: Snapshot, *, digests: Collection[str] = (),
                       export_proof: ExportProof | None = None) -> Snapshot:
    """SHA-256 of every format's export rebuilt from each trusted Runtime tree (installed Runtime, Backup slots);
    rendered only when the manifest lists a file the zone admits by name alone. Without `export_proof` nothing is
    proven."""
    named = any(export_only(rel) for rel in snap.manifest.get("files", {}))
    if not named or export_proof is None:
        return replace(snap, export_hashes=frozenset())
    slots = [f"{BACKUPS_DIR_REL}/{name}/{SLOT_VENDOR_DIR}" for name in sorted(slot_versions(snap.root))]
    _, trusted = read_runtime_trees(snap.root, [VENDOR_REL, *slots], digests=digests)
    return replace(snap, export_hashes=export_hashes(snap.root, trusted, export_proof))


def unproven_exports(snap: Snapshot, rels: Iterable[str]) -> list[str]:
    """Paths among `rels` the zone admits by name alone whose bytes on disk are no trusted rebuilt export, up to line
    endings (git `core.autocrlf`)."""
    return sorted(rel for rel in rels if export_only(rel) and not _proven(snap.file(rel).data, snap.export_hashes))


def _proven(data: bytes | None, hashes: Collection[str]) -> bool:
    return data is not None and any(sha256_bytes(v) in hashes for v in line_ending_variants(data))
