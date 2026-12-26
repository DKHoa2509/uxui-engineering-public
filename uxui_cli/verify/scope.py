"""`verify.scope` (Story 3.5, FR-11, AD-13): the Scope file of `--scope changed` and `--scope staged`, through `kernel.git`.

- `changed`: every path of the work tree that differs from the base (tracked edits, staged or not) plus untracked
  files not ignored by a `.gitignore` of the tree (`--untracked-files=all` semantics: a new directory lists its files).
- `staged`: every path of the index that differs from the base; its content is read from the index, never from disk.
  `index_file`: the index of the commit a hook runs for (`index_view.IndexView.index_file`), None for the usual one.
- Base: `--base <rev>` -> the fork point of `<rev>` and `HEAD`; without it, `changed` takes the fork point with the
  upstream of the current branch when there is one, else `HEAD`; `staged` takes `HEAD`. No commit yet: every
  file of the index (and, for `changed`, every untracked file) is new.
  An upstream with no commit in common with `HEAD` (a shallow clone) is an error, never a silent `HEAD`.
- Submodules: `scope_submodules`. What changed but cannot be read (a submodule not checked out or, for `staged`, one
  whose recorded commit changed; a file a sparse checkout left out) is in `ScopeSelection.unread`, never dropped.
- Paths come back relative to the project root (`--project` may be a subdirectory of the git root), POSIX, NFC;
  paths outside the project and deleted paths are left out. Only File UI suffixes (`file_kinds.UI_SUFFIXES`) and
  (Story 6.9b) swept files (`file_kinds.is_swept`) are kept.
- Errors: git missing or not a work tree -> `NO_GIT`; git older than 2.30 -> `GIT_VERSION_UNSUPPORTED` (both
  `NOT_RUN`, exit 3); a git call past `verify.gitTimeoutSeconds` -> `TIMEOUT`; an unknown base -> `BASE_NOT_FOUND`
  (`ERROR`, exit 2).
"""
from __future__ import annotations

import os
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath

from ..config import SPARSE_CHECKOUT, SUBMODULE, is_template_candidate
from ..kernel import (
    InvalidError,
    UnavailableError,
    git_commit,
    git_diff_names,
    git_index,
    git_marker_root,
    git_merge_base,
    git_read_blobs,
    git_untracked,
    git_upstream,
    git_version,
    git_work_tree_root,
)
from .file_kinds import UI_SUFFIXES, is_swept
from .scope_submodules import submodule_changes

CHANGED_SCOPE = "changed"
STAGED_SCOPE = "staged"
NARROW_SCOPES = (CHANGED_SCOPE, STAGED_SCOPE)
# AD-13: `changed` needs git >= 2.30 (fork-point diff with `-z` name lists as the Scope relies on them).
MIN_GIT_VERSION = (2, 30)
HEAD_REF = "HEAD"
# Index modes read as file content (regular, executable). Gitlinks and symlinks in the index are not read.
_REGULAR_MODES = frozenset({"100644", "100755"})
# `surrogateescape` (PEP 383): the byte 0xNN of a name that is not UTF-8 is the code point U+DCNN.
_ESCAPE_BASE, _ESCAPED_FIRST, _ESCAPED_LAST = 0xDC00, "\udc80", "\udcff"
NAME_NOT_UTF8_REASON = "refused: the file name is not UTF-8"
NO_GIT = "NO_GIT"
GIT_VERSION_UNSUPPORTED = "GIT_VERSION_UNSUPPORTED"
BASE_NOT_FOUND = "BASE_NOT_FOUND"


@dataclass(frozen=True)
class ScopeFile:
    """One changed File UI: `path` is the Envelope value (project-relative, POSIX, NFC); `disk` is the same path
    as git names it (relative to the project root), which may differ from `path` in Unicode normalization."""

    path: str
    disk: str


@dataclass(frozen=True)
class ScopeSelection:
    """Resolved Scope of one `changed`/`staged` run. `base`: the commit the Scope is taken against (None: no commit
    yet); `base_ref`: what named it (`--base` value, upstream, `HEAD`). `index_blobs`: staged content by `path`."""

    scope: str
    base: str | None
    base_ref: str
    files: tuple[ScopeFile, ...]
    index_blobs: Mapping[str, bytes] | None = None
    # `SCOPE_EXCLUDED` detail code -> changed files or submodules this run cannot read (module text)
    unread: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    @property
    def paths(self) -> tuple[str, ...]:
        return tuple(f.path for f in self.files)


def nfc(path: str) -> str:
    return unicodedata.normalize("NFC", path)


def is_utf8_name(disk: str) -> bool:
    """Whether a name as git or the disk gives it is UTF-8 text (`surrogateescape` keeps the bytes that are not)."""
    return not any(_ESCAPED_FIRST <= ch <= _ESCAPED_LAST for ch in disk)


def report_name(disk: str) -> str:
    """The path a report writes for the name `disk`: NFC, each byte that is not UTF-8 as `%XX` (JSON, hashes and the
    terminal take only text). Such a file is refused under this name (`sweep.plan_sweep`, `scan_work.work_items`)."""
    if is_utf8_name(disk):
        return nfc(disk)
    return nfc("".join(f"%{ord(ch) - _ESCAPE_BASE:02X}" if _ESCAPED_FIRST <= ch <= _ESCAPED_LAST else ch
                       for ch in disk))


def register_path(names: dict[str, str], disk: str) -> str:
    """Keep the exact spelling for I/O and a single NFC identity for reports and caches.

    Git may list the same entry more than once. Two *distinct* spellings cannot share a report key:
    silently picking either would let the other file go unchecked.
    """
    key = report_name(disk)
    previous = names.setdefault(key, disk)
    if previous != disk:
        raise InvalidError(f"Project paths collide after NFC normalization: {ascii(previous)} and {ascii(disk)}")
    return key


def project_root_field(project_root: Path, timeout: float) -> str | None:
    """Envelope `projectRoot`: the project root relative to the git root (`.` when equal), None without git.

    "Without git" is no `.git` entry from the project root up (AD-5); git present but failing is also None here
    (a `--scope full` run does not need git; `changed`/`staged` stop on `NO_GIT` in `resolve_scope`)."""
    root = Path(project_root).resolve()
    if git_marker_root(root) is None:
        return None
    try:
        top = git_work_tree_root(root, timeout)
    except UnavailableError:
        return None
    if top is None or not root.is_relative_to(top.resolve()):
        return None
    return nfc(root.relative_to(top.resolve()).as_posix())


def _require_git(cwd: Path, timeout: float) -> Path:
    version = git_version(cwd, timeout)
    if version is None:
        raise UnavailableError("git --version could not be read", reason_code=NO_GIT)
    if version < MIN_GIT_VERSION:
        raise UnavailableError(f"git {version[0]}.{version[1]} is older than "
                               f"{MIN_GIT_VERSION[0]}.{MIN_GIT_VERSION[1]}", reason_code=GIT_VERSION_UNSUPPORTED)
    top = git_work_tree_root(cwd, timeout)
    if top is None:
        raise UnavailableError(f"{cwd} is not inside a git work tree", reason_code=NO_GIT)
    return top.resolve()


def _base(top: Path, head: str | None, scope: str, base: str | None, timeout: float) -> tuple[str | None, str]:
    if base is not None:
        commit = git_commit(top, base, timeout)
        if commit is None:
            raise InvalidError(f"Base {base!r} does not name a commit", reason_code=BASE_NOT_FOUND)
        if head is None:
            return commit, base
        fork = git_merge_base(top, commit, head, timeout)
        if fork is None:
            raise InvalidError(f"Base {base!r} has no common ancestor with HEAD", reason_code=BASE_NOT_FOUND)
        return fork, base
    if scope == CHANGED_SCOPE and head is not None:
        upstream = git_upstream(top, timeout)
        fork = git_merge_base(top, upstream, head, timeout) if upstream else None
        if upstream and fork is None:
            raise InvalidError(f"Upstream {upstream!r} has no known common ancestor with HEAD; in a shallow clone run "
                               "`git fetch --unshallow` (or fetch more history), or name a base with --base",
                               reason_code=BASE_NOT_FOUND)
        if upstream and fork:
            return fork, upstream
    return head, HEAD_REF


def _need(value: list[str] | dict[str, tuple[str, str]] | None, what: str) -> list[str]:
    if value is None:
        raise UnavailableError(f"git could not list the {what}", reason_code=NO_GIT)
    return list(value)


def _changed_names(top: Path, scope: str, base: str | None, timeout: float, index_file: Path | None) -> list[str]:
    staged = scope == STAGED_SCOPE
    if base is None:
        names = _need(git_index(top, timeout, index_file), "index")
    else:
        names = _need(git_diff_names(top, base, cached=staged, timeout=timeout, index_file=index_file),
                      "changed files")
    if not staged:
        names += _need(git_untracked(top, timeout), "untracked files")
    return names


def _project_rel(name: str, prefix: str) -> str | None:
    """`name` (git-root relative) relative to the project at `prefix`, None outside it."""
    return name if prefix == "." else (name[len(prefix) + 1:] if name.startswith(prefix + "/") else None)


def resolve_scope(project_root: Path, scope: str, *, base: str | None = None, timeout: float,
                  index_file: Path | None = None) -> ScopeSelection:
    """The Scope file of a `changed` or `staged` run of the project at `project_root` (see the module text)."""
    if scope not in NARROW_SCOPES:
        raise ValueError(f"resolve_scope takes {NARROW_SCOPES}, not {scope!r}")
    root = Path(project_root).resolve()
    top = _require_git(root, timeout)
    if not root.is_relative_to(top):
        raise UnavailableError(f"{root} is not inside the git work tree {top}", reason_code=NO_GIT)
    prefix = root.relative_to(top).as_posix()
    head = git_commit(top, HEAD_REF, timeout)
    base_commit, base_ref = _base(top, head, scope, base, timeout)
    names: dict[str, str] = {}
    sparse: set[str] = set()
    inside = submodule_changes(top, base_commit, timeout, staged=scope == STAGED_SCOPE, index_file=index_file)
    for name in _changed_names(top, scope, base_commit, timeout, index_file) + inside.names:
        rel = _project_rel(name, prefix)
        if rel is None or not (PurePosixPath(rel).suffix.lower() in UI_SUFFIXES or is_swept(rel)  # Story 6.9b
                               or is_template_candidate(rel)):  # its text decides: `scope_select`
            continue
        if scope == CHANGED_SCOPE and not os.path.lexists(root / rel):
            if base_commit is not None:  # `git diff` leaves deleted files out: this one was never written to disk
                sparse.add(report_name(rel))
            continue
        if scope == CHANGED_SCOPE and (root / rel).is_dir():
            continue
        register_path(names, rel)
    selection = tuple(ScopeFile(p, names[p]) for p in sorted(names))
    subs = {report_name(rel) for rel in (_project_rel(name, prefix) for name in inside.unread) if rel is not None}
    unread = {code: tuple(sorted(found)) for code, found in ((SUBMODULE, subs), (SPARSE_CHECKOUT, sparse)) if found}
    if scope == CHANGED_SCOPE:
        return ScopeSelection(scope, base_commit, base_ref, selection, unread=unread)
    staged = _with_index_content(top, prefix, scope, base_commit, base_ref, selection, timeout, index_file)
    return replace(staged, unread=unread)


def _with_index_content(top: Path, prefix: str, scope: str, base: str | None, base_ref: str,
                        files: tuple[ScopeFile, ...], timeout: float, index_file: Path | None) -> ScopeSelection:
    index = git_index(top, timeout, index_file)
    if index is None:
        raise UnavailableError("git could not list the index", reason_code=NO_GIT)
    top_rel = {f.path: f.disk if prefix == "." else f"{prefix}/{f.disk}" for f in files}
    kept = tuple(f for f in files if index.get(top_rel[f.path], ("", ""))[0] in _REGULAR_MODES)
    oids = sorted({index[top_rel[f.path]][1] for f in kept})
    blobs = git_read_blobs(top, oids, timeout)
    if blobs is None:
        raise UnavailableError("git could not read the index content", reason_code=NO_GIT)
    content = {f.path: blobs[index[top_rel[f.path]][1]] for f in kept}
    return ScopeSelection(scope, base, base_ref, kept, content)
