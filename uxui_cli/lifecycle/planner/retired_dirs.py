"""Directories a Projection leaves behind (Story 8.4, FR-31; AD-6, AD-8, AD-25).

When `update` or `rollback` stops projecting into a Skill directory (an alpha.1 `.gemini/skills/` once Gemini CLI is
served by `.agents/skills`), the planner deletes the Runtime-sourced files there through the Transaction. The
directories the Framework created above them and that hold nothing else are removed after the commit, under the lock
(`cleanup.remove_empty_dirs`, as `uninstall` does), and dropped from the Ownership manifest's `directories`.
Pure except `retired_dir_candidates`, which only names the directories the command must capture (`with_dir_entries`).
"""
from __future__ import annotations

from typing import Collection, Iterable, Mapping

from .drift import runtime_entries
from .snapshot import Snapshot, parent_dirs
from .uninstall_plan import uninstall_dir_candidates


def retired_dir_candidates(snap: Snapshot, projected: Mapping[str, bytes]) -> list[str]:
    """Framework-created directories above a Runtime-sourced manifest file the new Projection no longer holds."""
    gone = set(runtime_entries(snap.manifest)) - set(projected)
    created = set(uninstall_dir_candidates(snap))
    return sorted({d for rel in gone for d in parent_dirs(rel)} & created)


def retired_dirs(snap: Snapshot, deletes: Iterable[str], candidates: Collection[str]) -> list[str]:
    """`candidates` holding nothing but `deletes` and other such directories once the commit is done, deepest first."""
    gone = set(deletes)
    removable: list[str] = []
    for d in sorted(candidates, key=lambda r: (-r.count("/"), r)):
        names = snap.dir_entries.get(d)
        if names is not None and all(f"{d}/{n}" in gone for n in names):
            gone.add(d)
            removable.append(d)
    return removable
