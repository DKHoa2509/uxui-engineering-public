"""Create the seeded drafts `init` places at repo-declared paths (FR-55; AD-7, AD-8; Story 5.6, TR-19).

Runs after the Transaction committed, still under the project lock (`planner/committer.py`). A repo-declared path is
outside the Framework zone (fixed in code, AD-7), so no Journal lists it and no recovery or `repair` ever deletes or
overwrites a file there. Each draft is created exclusively (`O_EXCL`, no symlink followed): a file that appeared at
the path since planning is the user's and is left as it is (`kept`). A draft that cannot be created is reported in
`errors`; the commit stands (the file is optional and a rerun of `init` drafts it again).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

from ..kernel import UxuiError, safe_inside

# Mode of a drafted file before the umask (what `Path.write_bytes` creates).
DRAFT_FILE_MODE = 0o666
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)  # absent on Windows, where `safe_inside` already refuses symlink components


def _create_exclusive(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW | getattr(os, "O_BINARY", 0), DRAFT_FILE_MODE)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)


def write_seeded_drafts(root: Path, drafts: Mapping[str, bytes]) -> dict[str, Any]:
    """`{created, kept, errors}` of creating each draft (sorted paths; `errors`: `{path, error}`)."""
    report: dict[str, Any] = {"created": [], "kept": [], "errors": []}
    for rel, data in sorted(drafts.items()):
        try:
            path = safe_inside(root, rel)
            path.parent.mkdir(parents=True, exist_ok=True)
            safe_inside(root, rel)  # the directories just made hold no symlink either
            _create_exclusive(path, data)
            report["created"].append(rel)
        except FileExistsError:
            report["kept"].append(rel)
        except (OSError, UxuiError) as e:
            report["errors"].append({"path": rel, "error": str(e)})
    return report
