"""`--out` of `uxui tokens export` as a project-relative directory (Story 6.8; FR-23; AD-6, AD-8).

Checked before anything is planned: a directory outside the project root (absolute, `..`, or through a symlink),
inside the Runtime directory `vendor/rulebook/` or inside the Framework state directory `.uxui/` stops the command
with `PATH_BOUNDARY_DENIED` (`ERROR`, exit 2). A relative `--out` is taken from the project root.
"""
from __future__ import annotations

import os
from pathlib import Path

from ...kernel import UxuiError
from ..layout import VENDOR_REL
from ..zone import FRAMEWORK_STATE_DIR_REL

# Directories an export may never write into (compared case-insensitively: macOS and Windows file systems are).
DENIED_EXPORT_DIRS = (VENDOR_REL, FRAMEWORK_STATE_DIR_REL)
PATH_BOUNDARY_DENIED = "PATH_BOUNDARY_DENIED"


def _denied(out: object, why: str) -> UxuiError:
    return UxuiError(f"Refusing --out {out}: {why}", reason_code=PATH_BOUNDARY_DENIED)


def export_out_rel(project_root: Path, out: Path | str) -> str:
    """`out` as a normalized POSIX path relative to the project root (`.` = the root itself)."""
    root = Path(os.path.abspath(project_root))
    given = Path(out)
    joined = Path(os.path.normpath(given if given.is_absolute() else root / given))
    try:
        rel_path = joined.relative_to(root)
    except ValueError:
        raise _denied(out, f"it is outside the project root {root}") from None
    rel = rel_path.as_posix()
    if rel in ("", "."):
        return "."
    cur = root
    for part in rel_path.parts:
        cur = cur / part
        if cur.is_symlink():
            raise _denied(out, f"{cur.relative_to(root).as_posix()} is a symlink; pass the real directory")
    folded = rel.casefold()
    for denied in DENIED_EXPORT_DIRS:
        d = denied.casefold()
        if folded == d or folded.startswith(d + "/"):
            raise _denied(out, f"{denied}/ belongs to the Framework; export into a directory of the app")
    if not Path(os.path.realpath(joined)).is_relative_to(Path(os.path.realpath(root))):
        raise _denied(out, f"it resolves outside the project root {root}")
    return rel
