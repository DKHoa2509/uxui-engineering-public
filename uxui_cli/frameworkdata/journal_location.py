"""Fixed place of the open Journal (AD-21, AD-22; Story 2.7): owned here, content owned by `lifecycle`.

The file exists only while a Transaction has not committed: the last commit step and a finished recovery remove it.
Readers (`status`, `doctor`, the write-command snapshot, later `open_runtime`) only test that it exists; they never
read it. alpha.1 path kept, so a Journal an alpha.1 CLI left behind is found at the same place.

Full review H-2: the path goes through `kernel.safe_inside`, so a Journal (or `.uxui/transactions/`) that is a
symlink stops every reader and writer with `SYMLINK_FORBIDDEN` (exit 4): no Journal is written, read or removed
outside the project and no directory is created there. `has_open_journal` counts such a path as an open Journal.
"""
from __future__ import annotations

from pathlib import Path

from uxui_cli.kernel import UxuiError, safe_inside

OPEN_JOURNAL_REL = ".uxui/transactions/active.json"


def open_journal_file(project_root: Path) -> Path:
    """The Journal path; `SYMLINK_FORBIDDEN` when it or a parent component is a symlink."""
    return safe_inside(project_root, OPEN_JOURNAL_REL)


def has_open_journal(project_root: Path) -> bool:
    """Whether a Transaction of this project has not committed (or not been recovered) yet. Never reads the file."""
    try:
        return open_journal_file(project_root).is_file()
    except UxuiError:
        return True  # a symlink sits where the Journal goes: not ours, so no Transaction may start or be skipped
