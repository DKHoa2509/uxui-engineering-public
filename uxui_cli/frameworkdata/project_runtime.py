"""Where an installed Runtime lives in a Consumer repo (Story 4.1b; Story 3.3).

Story 3.3 (AD-4): read-only services no longer pick a Runtime tree themselves (alpha.1: `vendor/rulebook` when it
held a Rule index, else the bundled one); they call `open_runtime`, the only reader of these paths.
"""
from __future__ import annotations

from pathlib import PurePosixPath

# Installed Runtime tree of a Consumer repo and its Rule index file.
VENDOR_RUNTIME_REL = "vendor/rulebook"
RULE_INDEX_FILE = "rule-index.json"


_RUNTIME_PARTS = tuple(VENDOR_RUNTIME_REL.split("/"))
_DOT = "."


def in_project_runtime_dir(rel: str) -> bool:
    """Whether the project-relative POSIX path `rel` lies in the installed Runtime tree (review H-3: verify leaves
    those File UI out of `SCOPE_EXCLUDED` only when the project has a Lock). A predicate, never a path to open.
    `PurePosixPath(rel).is_relative_to(VENDOR_RUNTIME_REL)` by string parts (verify asks it for every project path):
    an absolute path never is; empty and `.` parts do not count."""
    if rel.startswith("/") or _RUNTIME_PARTS[-1] not in rel:
        return False
    parts = [p for p in rel.split("/") if p and p != _DOT]
    return tuple(parts[:len(_RUNTIME_PARTS)]) == _RUNTIME_PARTS


def runtime_member_rel(rel: str) -> str | None:
    """Story 6.8: the Runtime-relative name of project-relative `rel` inside the installed Runtime tree (to look up
    in `OpenedRuntime`, never to open), else None."""
    path = PurePosixPath(rel)
    if not path.is_relative_to(VENDOR_RUNTIME_REL) or path == PurePosixPath(VENDOR_RUNTIME_REL):
        return None
    return path.relative_to(VENDOR_RUNTIME_REL).as_posix()
