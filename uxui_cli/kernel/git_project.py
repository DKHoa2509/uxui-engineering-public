"""The files of one project as git lists them, its submodules included (review H-3; Story 6.2, FR-21; PRD §3 File UI).

Git calls go through `git.py`. `git ls-files --recurse-submodules` works with `--cached` only, so what it leaves out is
read level by level, inside each submodule git listed the files of:

- untracked files of a submodule (`ls-files --others` never enters one);
- the skip-worktree flag (`S`) of an index entry: a sparse checkout leaves such a file out of the work tree, which is
  not the same as a file deleted from it.

A submodule whose files git cannot list (never cloned, `deinit`, no `.gitmodules` entry) is one `dir/` entry: the
caller counts it. A project without a gitlink costs one index call, as before.
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from .git import _UNTRACKED_ARGS, _stdout, _z_list

_ENTRIES_ARGS = ("ls-files", "-t", "-s", "-z")
_RECURSED_ARGS = ("ls-files", "-z", "--cached", "--recurse-submodules")
GITLINK_MODE = "160000"
_SKIP_WORKTREE_TAG = "S"  # `git ls-files -t`
# Paths given to one `ls-tree` call: keeps the command line under the Windows limit (32,767 characters).
_LINKS_PER_CALL = 50


@dataclass(frozen=True)
class IndexEntry:
    path: str
    commit_or_blob: str
    gitlink: bool
    skipped: bool  # skip-worktree: left out of the work tree on purpose


@dataclass(frozen=True)
class Submodule:
    """One gitlink of an index. `commit`: the commit the index records; `listed`: it is checked out and git lists its
    files; `deleted`: its directory was removed from the work tree (not left out by a sparse checkout)."""

    path: str
    commit: str
    listed: bool
    deleted: bool


def git_index_entries(cwd: Path, timeout: float, index_file: Path | None = None) -> list[IndexEntry] | None:
    """Index entries under `cwd`, relative to it, once per path."""
    out = _stdout(cwd, _ENTRIES_ARGS, timeout, index_file)
    if out is None:
        return None
    entries: dict[str, IndexEntry] = {}
    for item in _z_list(out):
        meta, path = item.split("\t", 1)
        tag, mode, oid, _stage = meta.split(" ")
        entries.setdefault(path, IndexEntry(path, oid, mode == GITLINK_MODE, tag == _SKIP_WORKTREE_TAG))
    return list(entries.values())


def _submodules(cwd: Path, entries: list[IndexEntry], recursed: frozenset[str], prefix: str = "") -> list[Submodule]:
    """`recursed`: what git listed (relative to the folder `prefix` starts from) with `--recurse-submodules`: the path
    of a gitlink is in it only when git could not list that submodule's files."""
    out: list[Submodule] = []
    for e in (e for e in entries if e.gitlink):
        folder = cwd / e.path
        cloned = not folder.is_symlink() and os.path.lexists(folder / ".git")
        out.append(Submodule(e.path, e.commit_or_blob, cloned and prefix + e.path not in recursed,
                             not e.skipped and not os.path.lexists(folder)))
    return out


def git_submodules(cwd: Path, timeout: float, index_file: Path | None = None) -> list[Submodule] | None:
    """The submodules the index under `cwd` names (not the ones nested in them), None when git fails."""
    entries = git_index_entries(cwd, timeout, index_file)
    if entries is None or not any(e.gitlink for e in entries):
        return None if entries is None else []
    recursed = _stdout(cwd, _RECURSED_ARGS, timeout, index_file)
    return None if recursed is None else _submodules(cwd, entries, frozenset(_z_list(recursed)))


def git_tree_links(repo: Path, commit: str, paths: list[str], timeout: float) -> dict[str, str] | None:
    """The commit each submodule of `paths` had in the tree of `commit` (paths without one there are left out)."""
    out: dict[str, str] = {}
    for start in range(0, len(paths), _LINKS_PER_CALL):
        raw = _stdout(repo, ("ls-tree", "-z", "--full-tree", commit, "--", *paths[start:start + _LINKS_PER_CALL]),
                      timeout)
        if raw is None:
            return None
        for item in _z_list(raw):
            meta, path = item.split("\t", 1)
            mode, _kind, oid = meta.split(" ")
            if mode == GITLINK_MODE:
                out[path] = oid
    return out


def _levels(cwd: Path, entries: list[IndexEntry], recursed: frozenset[str],
            timeout: float) -> Iterator[tuple[str, list[IndexEntry], list[Submodule]] | None]:
    """(prefix, index entries, submodules) of `cwd` and of every submodule git listed; None when git fails."""
    todo = [("", entries)]
    while todo:
        prefix, found = todo.pop()
        subs = _submodules(cwd / prefix, found, recursed, prefix)
        yield prefix, found, subs
        for sub in (s for s in subs if s.listed):
            inner = git_index_entries(cwd / prefix / sub.path, timeout)
            if inner is None:
                yield None
                return
            todo.append((f"{prefix}{sub.path}/", inner))


def git_project_files(cwd: Path, timeout: float, *, cached_only: bool = False, index_file: Path | None = None,
                      skipped: set[str] | None = None) -> list[str] | None:
    """Paths git lists under `cwd`, relative to `cwd`: index entries, plus untracked files not ignored by a
    `.gitignore` of the tree unless `cached_only` (`--scope staged` reads the index only, AD-13); submodules as the
    module text says. `skipped`: filled with the listed paths that have the skip-worktree flag."""
    entries = git_index_entries(cwd, timeout, index_file)
    if entries is None:
        return None
    names = [e.path for e in entries]
    if any(e.gitlink for e in entries):
        recursed = _stdout(cwd, _RECURSED_ARGS, timeout, index_file)
        if recursed is None:
            return None
        names = _z_list(recursed)
    folders: list[str] = []
    unlisted: list[str] = []
    for level in _levels(cwd, entries, frozenset(names), timeout):
        if level is None:
            return None
        prefix, found, subs = level
        folders.append(prefix)
        unlisted.extend(prefix + s.path + "/" for s in subs if not s.listed and not s.deleted)
        if skipped is not None:
            skipped.update(prefix + e.path for e in found if e.skipped and not e.gitlink)
    if unlisted:  # a submodule removed from disk but still known to git lists files nobody can read
        gone = tuple(unlisted)
        names = [n for n in names if not (n + "/").startswith(gone)] + unlisted
    for prefix in () if cached_only else folders:
        untracked = _stdout(cwd / prefix, _UNTRACKED_ARGS, timeout)
        if untracked is None:
            return None
        names.extend(prefix + n for n in _z_list(untracked))
    return names
