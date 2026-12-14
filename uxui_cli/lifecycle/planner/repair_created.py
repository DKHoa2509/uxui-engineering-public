"""Files an interrupted Transaction created, found without its Journal (Epic 2 review MEDIUM 1; FR-5; AD-7, AD-8).

`repair` of a damaged Journal cannot read `createdFiles`. A Host Skill projection the Transaction wrote is found from
the Runtime trees on disk instead: a file under a Host Skill directory whose path is a Skill of a Runtime tree that
does not match the Pin (the Runtime the Transaction swapped in, `runtime-new-`, ...) and is not a Skill of the Runtime
that matches it. It is removed when it holds the bytes of a trusted tree (`recovery_proof.runtime_trusted`), else
kept and reported (`kept`). A path the Ownership
manifest records is left to `repair_plan._created_files`. Pure.
"""
from __future__ import annotations

from typing import Collection, Mapping

from ..filestate import FileState
from ..layout import VENDOR_REL
from ..recovery_policy import skill_subpath


def projection_created(runtime_skills: Mapping[str, Mapping[str, str]], skill_files: Mapping[str, FileState],
                       trusted: Collection[str], *, pinned: str | None,
                       recorded: Collection[str]) -> tuple[list[str], list[str]]:
    """(remove, keep) among `skill_files`. `pinned`: the Runtime tree that matches the Pin (None: none does, so the
    Framework cannot tell created files from the previous Runtime's: every candidate is kept and reported).
    `trusted`: the trees that prove ownership (security review of HIGH 1); a file only an untrusted tree names is
    kept and reported."""
    pinned_skills = runtime_skills.get(pinned, {}) if pinned is not None else {}
    others = [tree for rel, tree in runtime_skills.items() if rel != pinned]
    proven = [tree for rel, tree in runtime_skills.items() if rel != pinned and rel in trusted]
    remove: list[str] = []
    keep: list[str] = []
    for rel, state in sorted(skill_files.items()):
        sub = skill_subpath(rel)
        if sub is None or sub in pinned_skills or rel in recorded or not state.is_file:
            continue
        if not any(sub in tree for tree in others):
            continue
        if pinned is not None and any(tree.get(sub) == state.sha256 for tree in proven):
            remove.append(rel)
        else:
            keep.append(rel)
    return remove, keep


def pinned_runtime(runtime_matches_pin: bool, source: str | None) -> str | None:
    """The Runtime tree the repaired project ends with when it matches the Pin."""
    return VENDOR_REL if runtime_matches_pin else source
