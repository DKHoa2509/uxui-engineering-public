"""The one collision check of the projection every write command plans (FR-1, AD-6, AD-8; Story 2.4, LC-01).

`init`, `install`, `update` and `rollback` call `guard_unmanaged_writes` with the Host Skill files they
project: a path that holds something the Framework does not own (an Unmanaged file, a `seeded` file, a
directory) and whose bytes differ from the projection stops the command with `UNMANAGED_COLLISION`
before anything is written. Identical bytes are not a collision (alpha.1 `init` rule, kept).
`guard_foreign_runtime_files`: the same refusal for files in `vendor/rulebook/` the Framework did not put there; every
command that replaces or removes the Runtime directory (`uninstall` too) calls it. Refusing, instead of keeping them in
the Backup slot, is what keeps slots usable: a slot holding an extra file fails its integrity check at `rollback`.
"""
from __future__ import annotations

from typing import Collection, Mapping

from ...frameworkdata import DESCRIPTOR_NAME
from ...kernel import ConflictError, sha256_bytes
from ..layout import VENDOR_REL
from ..ownership_class import SEEDED, UNMANAGED, classify
from ..runtime_files import foreign_files
from .formats import lock_on_disk
from .snapshot import Snapshot

# Paths named in the message; the Envelope's `paths` lists all (a directory of the user may hold thousands).
MAX_NAMED_PATHS = 10


def overwrites(snap: Snapshot, rel: str, content: bytes) -> bool:
    """Whether writing `content` to `rel` replaces something that exists with other bytes."""
    st = snap.file(rel)
    return st.exists and st.sha256 != sha256_bytes(content)


def unmanaged_collisions(snap: Snapshot, writes: Mapping[str, bytes], seeded: Collection[str]) -> list[str]:
    """Sorted paths of `writes` that would overwrite a file the Framework does not own."""
    return sorted(rel for rel, content in writes.items()
                  if overwrites(snap, rel, content)
                  and classify(rel, snap.file(rel).sha256, snap.manifest, seeded) in (UNMANAGED, SEEDED))


def guard_unmanaged_writes(snap: Snapshot, writes: Mapping[str, bytes], seeded: Collection[str]) -> None:
    """Refuse the whole plan when any path of `writes` is an Unmanaged or `seeded` file (AD-8)."""
    hits = unmanaged_collisions(snap, writes, seeded)
    if hits:
        raise ConflictError(
            f"Refusing to overwrite unmanaged file(s): {', '.join(hits)}; move or rename them, "
            "then run the command again",
            reason_code="UNMANAGED_COLLISION",
            paths=hits,
        )


def guard_foreign_runtime_files(snap: Snapshot, staged_files: Mapping[str, str]) -> None:
    """Refuse to replace or remove a Runtime directory holding files that are not the Framework's. `staged_files`: the
    Runtime about to be installed (`uninstall`: the CLI payload, used when the descriptor is unusable). With an open Journal the directory may be half-way through a
    Transaction: `run_write` recovers it and plans again under the lock, where this check runs."""
    if snap.open_journal:
        return
    installed = lock_on_disk(snap) is not None
    hits = [f"{VENDOR_REL}/{rel}" if rel else VENDOR_REL
            for rel in foreign_files(snap.runtime_tree, installed=installed, known=staged_files)]
    if hits:
        more = f" and {len(hits) - MAX_NAMED_PATHS} more" if len(hits) > MAX_NAMED_PATHS else ""
        named = f"{', '.join(hits[:MAX_NAMED_PATHS])}{more}"
        if installed and snap.runtime_tree.listed is None:  # not proven foreign: do not tell the user to delete them
            reason = (f"its {DESCRIPTOR_NAME} is missing or unreadable, so these file(s) cannot be told from yours: {named}; "
                      "reinstall the Runtime (`uxui update --to <version> --artifact ... --apply`), or move your own "
                      "files elsewhere, then run the command again")
        else:
            reason = (f"it holds file(s) that are not part of the Framework Runtime: {named}; move them elsewhere (or "
                      "delete them), then run the command again")
        raise ConflictError(
            f"Refusing to replace or remove {VENDOR_REL}: {reason}",
            reason_code="UNMANAGED_COLLISION",
            paths=hits,
        )
