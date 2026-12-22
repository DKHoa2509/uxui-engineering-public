"""What a `changed`/`staged` Scope sees in the git submodules of a repository (AD-13; PRD §3 File UI).

`git diff` of the repository names a submodule, not the files in it. For `changed`, each checked-out submodule is
compared, work tree included, with the commit the base recorded for it, untracked files too, nested submodules as
well; a submodule the base did not have is new, so every file of it is. The names come back git-root relative.

`unread`: submodules that changed but whose changed files are not known: not checked out, or the commit the base
recorded is not in its (shallow) clone; then only what differs from its own `HEAD` is named. A `staged` run reads the
index of the repository, which holds a commit id and no file of the submodule: a changed id is `unread` too.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from ..kernel import (Submodule, UnavailableError, git_commit, git_diff_names, git_index, git_submodules, git_tree_links,
                      git_untracked)

NO_GIT = "NO_GIT"
_HEAD = "HEAD"


@dataclass
class SubmoduleChanges:
    names: list[str] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)


def _failed(path: str) -> UnavailableError:
    return UnavailableError(f"git could not list the files of the submodule {path}", reason_code=NO_GIT)


def _files(folder: Path, path: str, base: str | None, timeout: float) -> list[str]:
    tracked = (git_index(folder, timeout) if base is None
               else git_diff_names(folder, base, cached=False, timeout=timeout))
    untracked = git_untracked(folder, timeout)
    if tracked is None or untracked is None:
        raise _failed(path)
    if base is None:  # the whole index: a file deleted from the work tree is no change to check
        tracked = [name for name in tracked if os.path.lexists(folder / name)]
    return [*tracked, *untracked]


def _recorded(repo: Path, base: str | None, subs: list[Submodule], timeout: float) -> dict[str, str]:
    if base is None or not subs:
        return {}
    links = git_tree_links(repo, base, [s.path for s in subs], timeout)
    if links is None:
        raise UnavailableError("git could not list the submodules of the base", reason_code=NO_GIT)
    return links


def submodule_changes(top: Path, base: str | None, timeout: float, *, staged: bool,
                      index_file: Path | None = None) -> SubmoduleChanges:
    """Changes in the submodules of the repository at `top` since its commit `base` (None: no commit yet)."""
    out = SubmoduleChanges()
    todo: list[tuple[str, str | None]] = [("", base)]
    while todo:
        prefix, since = todo.pop()
        repo = top / prefix
        subs = git_submodules(repo, timeout, None if prefix else index_file)
        if subs is None:
            raise _failed(prefix or ".")
        recorded = _recorded(repo, since, subs, timeout)
        for sub in subs:
            path, before = prefix + sub.path, recorded.get(sub.path)
            if staged or not sub.listed:
                if before != sub.commit and not (sub.deleted and not staged):
                    out.unread.append(path)
                continue
            folder = repo / sub.path
            if before is not None and git_commit(folder, before, timeout) is None:
                out.unread.append(path)
                before = git_commit(folder, _HEAD, timeout)
            out.names += [f"{path}/{name}" for name in _files(folder, path, before, timeout)]
            todo.append((path + "/", before))
    return out
