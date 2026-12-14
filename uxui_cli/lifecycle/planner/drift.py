"""The one Modified managed file check of `init`, `update` and `rollback` (FR-2; AD-6, AD-8; Story 2.5, LC-02).

A command projecting the Runtime owns only the Ownership manifest entries whose `source` is `runtime`
(alpha.1 entries have no `source`: they are Runtime projections). When one of them is on disk with
another hash, the command stops with `MODIFIED_MANAGED_FILE` before anything is written, in dry-run
too; the error Envelope lists the paths in `paths` and the added field `modifiedManagedFiles`. Entries
another source wrote (`baseline`, `tokens-export`, ...) never stop these commands and are never
replaced or deleted by them (AD-8).
Story 8.7: when every hit is an edited Managed block (`update` checks blocks too), the code is `MODIFIED_MANAGED_BLOCK`
(alpha.1 code, same exit 4); the block-merge check raises the same code.
"""
from __future__ import annotations

from typing import Any, Mapping

from ...kernel import ConflictError
from ..ownership import SOURCE_RUNTIME, managed_drift
from .blocks import blocks_through_links
from .snapshot import Snapshot

MODIFIED_MANAGED_FIELD = "modifiedManagedFiles"


def entry_source(meta: Mapping[str, Any]) -> str:
    """`source` of a manifest file entry; an alpha.1 entry is a Runtime projection."""
    return str(meta.get("source", SOURCE_RUNTIME))


def runtime_entries(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Manifest file entries the Runtime projected: the only ones `init`/`update`/`rollback` replace or delete."""
    return {rel: meta for rel, meta in manifest.get("files", {}).items() if entry_source(meta) == SOURCE_RUNTIME}


def other_source_entries(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Manifest file entries another command wrote: carried over unchanged."""
    return {rel: meta for rel, meta in manifest.get("files", {}).items() if entry_source(meta) != SOURCE_RUNTIME}


def modified_managed(snap: Snapshot, *, with_blocks: bool) -> list[str]:
    """Runtime-sourced managed files present with another hash (then drifted blocks `file#marker`
    when `with_blocks`), in `managed_drift` order. A missing file is not a modification."""
    view = {"files": runtime_entries(snap.manifest),
            "managedBlocks": (blocks_through_links(snap.manifest.get("managedBlocks", {}), snap.instruction_links)
                              if with_blocks else {})}
    return managed_drift(view, snap.files)["modified"]


def guard_modified_managed(snap: Snapshot, message: str, *, with_blocks: bool = False) -> None:
    """Refuse the whole plan when a Runtime-sourced managed file was edited; `message` gets the paths
    through `{paths}` (list repr, alpha.1 `update` text) or `{joined}` (comma-separated)."""
    hits = modified_managed(snap, with_blocks=with_blocks)
    if hits:
        files = runtime_entries(snap.manifest)
        # Story 8.7 (FR-2): only edited Managed blocks (`file#marker`) keep alpha.1's `MODIFIED_MANAGED_BLOCK`.
        code = "MODIFIED_MANAGED_FILE" if any(h in files for h in hits) else "MODIFIED_MANAGED_BLOCK"
        raise ConflictError(message.format(paths=hits, joined=", ".join(hits)), reason_code=code,
                            paths=hits, fields={MODIFIED_MANAGED_FIELD: hits})
