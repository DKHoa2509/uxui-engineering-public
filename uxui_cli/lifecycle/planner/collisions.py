"""The one collision check of the projection every write command plans (FR-1, AD-6, AD-8; Story 2.4, LC-01).

`init`, `install`, `update` and `rollback` call `guard_unmanaged_writes` with the Host Skill files they
project: a path that holds something the Framework does not own (an Unmanaged file, a `seeded` file, a
directory) and whose bytes differ from the projection stops the command with `UNMANAGED_COLLISION`
before anything is written. Identical bytes are not a collision (alpha.1 `init` rule, kept).
"""
from __future__ import annotations

from typing import Collection, Mapping

from ...kernel import ConflictError, sha256_bytes
from ..ownership_class import SEEDED, UNMANAGED, classify
from .snapshot import Snapshot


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
