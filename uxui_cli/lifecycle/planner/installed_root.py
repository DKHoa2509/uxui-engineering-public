"""The root a write command on an installed repo works on (Story 2.13; FR-8; AD-6, AD-8; LC-17).

`update`, `rollback`, `uninstall` and `repair` act on `--project` exactly: they never search parent directories
for an installed repo (alpha.1 `find_repo_root` did, so `uninstall --project repo/packages/web` removed the files of
`repo/`). A directory without a Lock is `UNINITIALIZED` (exit 2) in dry-run and apply alike, decided before anything
is read beyond the Lock's existence, so nothing (not even `.uxui/`) is created.
"""
from __future__ import annotations

from pathlib import Path

from ...frameworkdata import LOCK_REL, lock_file
from ...kernel import UxuiError


def require_installed_root(project_root: Path, command: str) -> Path:
    """`project_root` resolved, when it holds a Lock; else `UNINITIALIZED`."""
    root = Path(project_root).resolve()
    if not lock_file(root).is_file():
        raise UxuiError(
            f"Project not initialized: no {LOCK_REL} in {root}; nothing to {command}. Write commands do not search "
            "parent directories: pass the installed root with --project, or run `uxui init` first",
            reason_code="UNINITIALIZED", paths=[LOCK_REL])
    return root
