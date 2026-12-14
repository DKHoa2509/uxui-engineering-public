"""Whether a repo-relative path read from a project file stays inside the project (Story 2.13 follow-up; AD-8).

The Ownership manifest is a file the repo can edit: every path `uninstall` derives a directory from is checked
here before it is read or removed. Accepted: `/`-separated, non-empty parts, none `.` or `..`, no backslash,
no NUL, not absolute, no drive letter (`C:`). Pure: no file-system access (symlinks are refused where the path
is walked, `cleanup._real_dir`, `planner/snapshot._real_dir_entries`).
"""
from __future__ import annotations

import re
from typing import Any

_DRIVE_RE = re.compile(r"^[A-Za-z]:")  # Windows drive prefix (`C:` / `C:/...`)
_FORBIDDEN_PARTS = frozenset({"", ".", ".."})


def is_safe_rel(rel: Any) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel or "\x00" in rel:
        return False
    if rel.startswith("/") or _DRIVE_RE.match(rel):
        return False
    return not any(part in _FORBIDDEN_PARTS for part in rel.split("/"))
