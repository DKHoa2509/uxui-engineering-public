"""Host instruction files that are symlinks to another instruction file (Story 2.13; FR-8; AD-8; LC-18).

The common layout `CLAUDE.md -> AGENTS.md` is accepted: the Managed block goes once into the link's target, the
link itself is never written, and the plan Envelope lists it in `instructionLinks`. Every other symlink stays
`SYMLINK_FORBIDDEN` (exit 4): an absolute link, a link leaving the repo, a link to a file that is not a Host
instruction file (or to itself), a link to a missing file or to anything but a regular file, and a link to another
symlink (a chain). `read_instruction_link` reads the link facts (lstat, readlink); `link_problem` decides (pure).
"""
from __future__ import annotations

import os
import posixpath
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from ...hosts import HOST_INSTRUCTION_FILES
from ...kernel import ConflictError

INSTRUCTION_FILE_RELS = frozenset(HOST_INSTRUCTION_FILES.values())

# Kinds of what a link points at, as read without following a further link.
TARGET_FILE = "file"
TARGET_SYMLINK = "symlink"
TARGET_MISSING = "missing"
TARGET_OTHER = "other"


@dataclass(frozen=True)
class LinkFacts:
    rel: str
    text: str
    # Project-relative POSIX target, None when the link is absolute or leaves the project.
    target_rel: str | None
    target_kind: str


def _kind(path: Path) -> str:
    if path.is_symlink():
        return TARGET_SYMLINK
    if not path.exists():
        return TARGET_MISSING
    return TARGET_FILE if path.is_file() else TARGET_OTHER


def _components_are_real(root: Path, rel: str) -> bool:
    """No directory above `rel` (inside the project) is a symlink."""
    cur = root
    for part in rel.split("/")[:-1]:
        cur = cur / part
        if cur.is_symlink():
            return False
    return True


def read_link_facts(root: Path, rel: str) -> LinkFacts | None:
    """Facts of instruction file `rel` when it is a symlink; None when it is not one."""
    path = root / rel
    if not path.is_symlink():
        return None
    text = os.readlink(path)
    target_rel: str | None = None
    if not os.path.isabs(text) and "\\" not in text:
        joined = posixpath.normpath(posixpath.join(posixpath.dirname(rel), text))
        if joined not in (".", "") and not joined.startswith("../") and joined != "..":
            target_rel = joined
    kind = TARGET_OTHER
    if target_rel is not None:
        kind = _kind(root / target_rel) if _components_are_real(root, target_rel) else TARGET_SYMLINK
    return LinkFacts(rel, text, target_rel, kind)


def link_problem(facts: LinkFacts) -> str | None:
    """Why the link cannot stand for its target (None: it is an accepted instruction-file alias)."""
    if facts.target_rel is None:
        return f"{facts.rel} is a symlink to {facts.text}, outside the repository (or an absolute link)"
    if facts.target_rel == facts.rel or facts.target_rel not in INSTRUCTION_FILE_RELS:
        return f"{facts.rel} is a symlink to {facts.target_rel}, which is not another Host instruction file"
    if facts.target_kind == TARGET_SYMLINK:
        return f"{facts.rel} is a symlink to {facts.target_rel}, which is itself a symlink (chained links)"
    if facts.target_kind != TARGET_FILE:
        return f"{facts.rel} is a symlink to {facts.target_rel}, which is not a regular file"
    return None


def read_instruction_link(root: Path, rel: str) -> str | None:
    """Target of instruction file `rel` when it is an accepted alias; None when `rel` is no symlink.

    Any other symlink stops the command with `SYMLINK_FORBIDDEN` (exit 4) before anything is planned."""
    facts = read_link_facts(root, rel)
    if facts is None:
        return None
    problem = link_problem(facts)
    if problem is not None:
        raise ConflictError(f"Symlink not allowed: {problem}. Only a relative link from one Host instruction file "
                            "to another regular instruction file in this repository is accepted",
                            reason_code="SYMLINK_FORBIDDEN", paths=[rel])
    assert facts.target_rel is not None
    return facts.target_rel


def instruction_link_entries(links: Mapping[str, str]) -> list[dict[str, Any]]:
    """`instructionLinks` Envelope field: `[{path, target}]`, sorted by path."""
    return [{"path": rel, "target": links[rel]} for rel in sorted(links)]
