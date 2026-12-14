"""Where `uxui verify --release` may run (Story 3.4a, AD-5; owner decision 2026-12-12, PRD §10).

`--release` needs `--scope full` on the whole project, at the git root when there is git. "No git" means no
`.git` file or directory from the project root up to the file-system root (`kernel.git_marker_root`); it is
never inferred from a failing git call: `.git` present but git failing is `NO_GIT` (`NOT_RUN`, exit 3). The
check runs before any file of the project is opened. `kernel.git` drops every `GIT_*` variable, so
`GIT_CEILING_DIRECTORIES` or `GIT_DIR` of the caller cannot hide the enclosing repository.
"""
from __future__ import annotations

from pathlib import Path

from ..kernel import git_marker_root, git_toplevel

FULL_SCOPE = "full"
INVALID_SCOPE = "INVALID_SCOPE"
NO_GIT = "NO_GIT"


def release_scope_refusal(project_root: Path, scope: str, *, app_scope: str | None = None) -> tuple[str, str] | None:
    """(Reason code, message) when a `--release` run may not start for `project_root`, else None.
    Story 5.4 (AD-5, AD-9): `--release` certifies the whole project, so `--app-scope` is refused too."""
    if scope != FULL_SCOPE:
        return INVALID_SCOPE, (f"Release verification requires --scope full; --scope {scope} cannot certify a full repository")
    if app_scope is not None:
        return INVALID_SCOPE, (f"Release verification checks every App scope; --app-scope {app_scope} "
                               f"cannot certify a full repository")
    root = Path(project_root).resolve()
    if git_marker_root(root) is None:
        return None  # not in any git repository: `projectRoot` is null, release allowed
    top = git_toplevel(root)
    if top is None:
        return NO_GIT, f"A .git entry exists above {root}, but git could not resolve the repository root"
    if top.resolve() != root:
        return INVALID_SCOPE, (f"Release verification must run at the git root ({top.resolve()}); "
                               f"--project points to a subdirectory of it")
    return None
