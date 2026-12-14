"""Ignore file of the Transaction directory (Story 2.8; FR-5; AD-8; LC-05).

`.uxui/transactions/.gitignore` holds `*`: git then shows nothing below the Transaction directory (lock file,
Journal, preimages, Backup slots), and the Consumer repo's own `.gitignore` is never created or changed (AD-8).
Written by every apply right after it takes the project lock (the lock creates the directory), so `init` and an
`update` of an alpha.1 repo both add it; the file lies in the Transaction directory, which the Framework owns.
"""
from __future__ import annotations

from pathlib import Path

from ..kernel import safe_inside, write_text
from .layout import TX_IGNORE_REL

# Ignore every entry of the directory the file sits in, the file itself included (git ignore syntax).
TX_IGNORE_TEXT = "# Written by uxui: nothing in the Transaction directory belongs in version control.\n*\n"


def ensure_tx_ignore(project_root: Path) -> None:
    """Write the ignore file unless it already holds `TX_IGNORE_TEXT`. Caller holds the project lock."""
    path = safe_inside(project_root, TX_IGNORE_REL)
    if path.is_file() and path.read_bytes() == TX_IGNORE_TEXT.encode("utf-8"):
        return
    write_text(path, TX_IGNORE_TEXT)
