"""The index git names to a commit hook in `GIT_INDEX_FILE` (audit 2026-12-22 item 12; AD-2, AD-13).

`git commit -a` and `git commit <file>` build the index of the commit beside the usual one (`index.lock`,
`next-index-<pid>.lock`) and give the hook its path; `.git/index` still holds the old content. `git.py` removes every
`GIT_*` variable, so a caller that reads "what will be committed" asks here and passes the path on explicitly.

It counts only when it is a regular file directly in the git directory of the checked work tree, where git puts it.
A linked work tree has its own git directory (`<common>/worktrees/<name>`), a submodule too (`<super>/modules/<name>`):
an index there is another tree's index, so a deeper path in the same git directory does not count either.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path

from .git import INDEX_FILE_VARIABLE, _line

_GIT_DIR_ARGS = ("rev-parse", "--absolute-git-dir")


def git_hook_index_file(top: Path, timeout: float) -> Path | None:
    """Absolute path of the `GIT_INDEX_FILE` of this process when it is an index of the work tree at `top`, else None
    (not set, missing, or an index of anything else: the caller then reads the usual index)."""
    named = os.environ.get(INDEX_FILE_VARIABLE)
    if not named:
        return None
    git_dir = _line(top, _GIT_DIR_ARGS, timeout)
    if git_dir is None:
        return None
    # git reads a relative value from the top of the work tree, where it also starts the hook (which may `cd` below it).
    # Started outside this work tree, the value is about another repository: resolved from there, it is refused.
    cwd, root = Path.cwd().resolve(), top.resolve()
    index = (root if cwd.is_relative_to(root) else cwd) / named
    index = index.parent.resolve() / index.name
    try:
        regular = stat.S_ISREG(index.lstat().st_mode)
    except OSError:  # missing or not reachable: not an index git made for this commit
        return None
    return index if regular and index.parent == Path(git_dir).resolve() else None
