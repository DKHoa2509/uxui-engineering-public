"""Pure planning of the Managed block in each Host instruction file (AD-8, Story 2.2).

Story 2.4 (FR-1, FR-9): `guard_instruction_files` refuses a file that is not UTF-8 (`NON_UTF8_FILE`) or
holds an ambiguous number of markers (`AMBIGUOUS_MANAGED_BLOCK`); merging refuses an untracked block
that differs from the new one (`UNMANAGED_COLLISION`).
Story 2.13 follow-up (LC-18): an older Ownership manifest may key a block by an instruction file that is now an
accepted symlink; `blocks_through_links` reads such an entry as its target's (the bytes the link shows).
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from ...kernel import warning_entry
from ..managed_block import (MARKER_ID_DEFAULT, decode_instruction_file, locate_managed_block, merge_managed_block,
                             remove_managed_block, stray_block_text)
from .snapshot import Snapshot


def blocks_through_links(blocks: Mapping[str, Any], links: Mapping[str, str]) -> dict[str, Any]:
    """Manifest `managedBlocks` keyed by the file actually read: an entry keyed by an accepted symlink (written
    before the link existed) becomes its target's, unless the target has its own entry, which then decides."""
    out = {rel: meta for rel, meta in blocks.items() if rel not in links}
    for rel, meta in sorted(blocks.items()):
        if rel in links:
            out.setdefault(links[rel], meta)
    return out


def guard_instruction_files(snap: Snapshot, blocks: Mapping[str, Any]) -> None:
    """Stop before any other check when an instruction file of `blocks` (rel -> manifest entry) is unreadable
    as UTF-8 or has marker pairs other than 0 or 1: a write command touching it changes nothing."""
    for rel, meta in sorted(blocks_through_links(blocks, snap.instruction_links).items()):
        data = snap.file(rel).data
        if data is not None:
            locate_managed_block(decode_instruction_file(data, rel), rel, meta.get("markerId", MARKER_ID_DEFAULT))


def plan_instruction_blocks(
    snap: Snapshot,
    rels: Iterable[str],
    body: str,
    *,
    only_changed: bool,
) -> tuple[dict[str, bytes], dict[str, Any]]:
    """(file writes, `managedBlocks` entries) merging `body` into each captured file of `rels`.

    `only_changed`: alpha.1 `init` writes a file only when its bytes change; `update`/`rollback` always write.
    Story 2.13 (LC-18): a file that is an accepted symlink to another instruction file is merged through its
    target, once; the link itself is never written.
    """
    writes: dict[str, bytes] = {}
    entries: dict[str, Any] = {}
    prev_blocks = blocks_through_links(snap.manifest.get("managedBlocks", {}), snap.instruction_links)
    for rel in sorted({snap.instruction_links.get(r, r) for r in rels}):
        existing_bytes = snap.file(rel).data
        prev_blk = prev_blocks.get(rel)
        merged_bytes, block_sha = merge_managed_block(
            existing_bytes,
            body,
            rel=rel,
            marker_id=MARKER_ID_DEFAULT,
            expected_prev_block_sha=prev_blk["blockSha256"] if prev_blk else None,
        )
        if not only_changed or existing_bytes != merged_bytes:
            writes[rel] = merged_bytes
        entries[rel] = {"blockSha256": block_sha, "markerId": MARKER_ID_DEFAULT}
    return writes, entries


def stray_block_warnings(snap: Snapshot, entries: Mapping[str, Any], writes: Mapping[str, bytes]) -> list[dict[str, Any]]:
    """One warning per instruction file of `entries` that will hold block text outside the markers: its own markers
    were removed and the text changed since, so nothing proves it is the Framework's and it stays."""
    planned = {rel: writes.get(rel, snap.file(rel).data) for rel in sorted(entries)}
    return [{**warning_entry("MODIFIED_MANAGED_BLOCK", 1), "path": rel,
             "message": (f"{rel} holds the text of an earlier Managed block without its markers. It was changed, so it "
                         "is kept; agents read the instructions twice until you remove that text")}
            for rel, data in planned.items() if data is not None and stray_block_text(data, rel)]


def plan_dropped_blocks(snap: Snapshot, kept_files: Iterable[str]) -> tuple[dict[str, bytes], list[str], dict[str, Any]]:
    """Story 2.12 (FR-8, LC-11): remove the Managed block of every manifest instruction file no configured Host reads.

    Returns (file writes, file deletes, the `managedBlocks` entries kept). A file left empty is deleted; a missing
    file just leaves the manifest. A block the user changed is kept with its entry (callers stop on block drift first).
    Story 2.13 (LC-18): a kept file that is an accepted symlink keeps the block of its target; an entry keyed by such a
    link (written before the link existed) is never planned through the link itself.
    """
    links = snap.instruction_links
    keep = {links.get(r, r) for r in kept_files}
    writes: dict[str, bytes] = {}
    deletes: list[str] = []
    kept: dict[str, Any] = {}
    for rel, meta in sorted(snap.manifest.get("managedBlocks", {}).items()):
        if rel in keep:
            kept[rel] = meta
            continue
        if rel in links:
            continue  # the link is never written; its target's own entry (if any) decides
        data = snap.file(rel).data
        if data is None:
            continue
        new_bytes, removed = remove_managed_block(data, rel=rel, marker_id=meta.get("markerId", MARKER_ID_DEFAULT),
                                                  expected_block_sha=meta.get("blockSha256"))
        if not removed:
            kept[rel] = meta
        elif new_bytes is None:
            deletes.append(rel)
        else:
            writes[rel] = new_bytes
    return writes, deletes, kept
