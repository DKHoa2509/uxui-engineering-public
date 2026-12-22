"""The root a write command on an installed repo works on (Story 2.13; FR-8; AD-6, AD-8; LC-17).

`update`, `rollback`, `uninstall` and `repair` act on `--project` exactly: they never search parent directories
for an installed repo (alpha.1 `find_repo_root` did, so `uninstall --project repo/packages/web` removed the files of
`repo/`). A directory without a Lock is `UNINITIALIZED` (exit 2) in dry-run and apply alike, decided before anything
is read beyond the Lock's existence, so nothing (not even `.uxui/`) is created.
`repair` and `uninstall` also accept a root without a Lock that has an open Journal: an `uninstall` killed after it
deleted the Lock, or a first `init` killed before it wrote one, is exactly what they must finish or undo.
"""
from __future__ import annotations

from pathlib import Path

from ...frameworkdata import LOCK_REL, has_open_journal, lock_file
from ...kernel import UxuiError
from ..journal_health import REPAIR_COMMAND


def require_installed_root(project_root: Path, command: str, *, open_journal: bool = False) -> Path:
    """`project_root` resolved, when it holds a Lock (or, with `open_journal`, an open Journal); else `UNINITIALIZED`."""
    root = Path(project_root).resolve()
    if not lock_file(root).is_file():
        interrupted = has_open_journal(root)
        if interrupted and open_journal:
            return root
        if interrupted:
            raise UxuiError(
                f"Project not initialized: no {LOCK_REL} in {root}, and an interrupted Transaction is open; nothing to "
                f"{command}. Run `{REPAIR_COMMAND}` first, then `uxui init --apply` if the project should use UXUI",
                reason_code="UNINITIALIZED", paths=[LOCK_REL])
        raise UxuiError(
            f"Project not initialized: no {LOCK_REL} in {root}; nothing to {command}. Write commands do not search "
            "parent directories: pass the installed root with --project, or run `uxui init` first",
            reason_code="UNINITIALIZED", paths=[LOCK_REL])
    return root
