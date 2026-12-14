"""Whether the open Journal can be recovered by a write command (Story 2.8; FR-5; AD-7; LC-09). Reads only.

A Journal that does not parse (an alpha.1 CLI wrote it without rename and died mid-write), does not match its
format, or fails the trust check of its format (`journal_format.check_trusted`, `recovery_legacy.check_legacy_trusted`)
stops every write command. `doctor` reports it and points to `uxui repair --apply`; `repair` then rebuilds a
consistent state from the Lock and the preimages instead of from the Journal.
"""
from __future__ import annotations

from pathlib import Path

from ..frameworkdata import open_journal_file
from ..kernel import UxuiError, load_json
from .journal_format import check_trusted, is_v2_journal
from .recovery_legacy import check_legacy_trusted
from .zone import framework_zone

REPAIR_COMMAND = "uxui repair --apply"


def journal_problem(project_root: Path) -> str | None:
    """Why the open Journal cannot be recovered; None when there is none or it is usable."""
    path = open_journal_file(project_root)
    if not path.is_file():
        return None
    try:
        journal = load_json(path)
    except (UxuiError, OSError, UnicodeDecodeError) as e:
        return f"unreadable ({e})"
    zone = framework_zone()
    try:
        if is_v2_journal(journal):
            check_trusted(project_root, journal, zone)
        else:
            check_legacy_trusted(project_root, journal, zone)
    except UxuiError as e:
        return str(e)
    return None
