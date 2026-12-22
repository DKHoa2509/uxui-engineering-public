"""Every file of the project a verify run sees (review H-3; Story 5.4; AD-5, PRD §3).

The File UI of a project do not depend on its config: files git lists under the project root (tracked, and untracked
not ignored by a `.gitignore` of the tree; `--scope staged`: the index only, AD-13) whose suffix is in the Framework
list (`config.UI_FILE_SUFFIXES`); without git, every file under the root outside `config.NO_GIT_SKIPPED_DIRS`.
`project_paths` lists them all (Story 5.4: the engine hands the list to `config.select_ui_files` and `config.placement`,
which leave `vendor/rulebook/` out only when the project has a Lock that `run_verify` checked against the Pin).
Story 6.2: the files of a checked-out git submodule are project files; `project_listing` also returns the nested
repositories git lists as a directory (counted by `config.select_ui_files` as the `SCOPE_EXCLUDED` source `submodule`).
Untracked files of a checked-out submodule are project files too. `sparse`: files of the index a sparse checkout left
out of the work tree; nobody can read them, so `unread_files` counts them (a staged run reads the index: none).
"""
from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

from ..config import NO_GIT_SKIPPED_DIRS
from ..frameworkdata import lock_file
from ..kernel import UnavailableError, git_marker_root, git_project_files
from .scope import register_path, report_name

NO_GIT = "NO_GIT"


def _walk(root: Path) -> list[str]:
    found: list[str] = []
    for folder, dirs, files in os.walk(root):  # never follows directory symlinks
        dirs[:] = sorted(d for d in dirs if d not in NO_GIT_SKIPPED_DIRS)
        base = Path(folder).relative_to(root)
        links = [d for d in dirs if (Path(folder) / d).is_symlink()]  # one path each, as git lists them
        found.extend((base / f).as_posix() for f in sorted([*files, *links]))
    return found


@dataclass(frozen=True)
class ProjectListing:
    """`paths`: every file of the project (sorted); `nested_repos` (Story 6.2): directories git lists without their
    files, a submodule not checked out (its gitlink) or an untracked nested repository (`dir/`), sorted."""

    paths: list[str]
    nested_repos: list[str]
    names: dict[str, str]
    sparse: frozenset[str] = frozenset()

    def disk_name(self, rel: str) -> str:
        """The literal spelling listed on disk, not a guessed normalization of a report path."""
        return self.names.get(rel, rel)


def _regular_or_missing(path: Path) -> bool | None:
    """Only a proven missing entry can lose a name collision to a regular work-tree file."""
    try:
        return True if stat.S_ISREG(path.lstat().st_mode) else None
    except FileNotFoundError:
        return False
    except OSError:
        return None  # inaccessible: ambiguous, as are symlinks and non-regular files


def project_listing(root: Path, timeout: float, *, staged: bool = False, index_file: Path | None = None) -> ProjectListing:
    """Every file of the project at `root` (see the module text) and the nested repositories git cannot list."""
    names: dict[str, str] = {}
    if git_marker_root(root) is None:
        for rel in _walk(root):
            register_path(names, rel)
        return ProjectListing(sorted(names), [], names)
    skipped: set[str] = set()
    listed = git_project_files(root, timeout, cached_only=staged, index_file=index_file, skipped=skipped)
    if listed is None:
        raise UnavailableError(f"git could not list the files of {root}", reason_code=NO_GIT)
    repos: set[str] = set()
    for rel in listed:
        if rel.endswith("/") or ((root / rel).is_dir() and not (root / rel).is_symlink()):
            repos.add(register_path(names, rel.rstrip("/")))
            continue
        # Git lists the deleted index name AND an untracked replacement for an unstaged rename.
        # Only disambiguate the work tree, never the index, a nested repo or two live entries.
        key = report_name(rel)
        old = names.get(key)
        if not staged and old is not None and old != rel and key not in repos:
            state = (_regular_or_missing(root / old), _regular_or_missing(root / rel))
            if state == (False, True):
                names[key] = rel
                continue
            if state == (True, False):
                continue
        register_path(names, rel)
    sparse = frozenset() if staged else frozenset(report_name(rel) for rel in skipped if not os.path.lexists(root / rel))
    return ProjectListing(sorted(names.keys() - repos), sorted(repos), names, sparse)


def project_paths(root: Path, timeout: float, *, staged: bool = False) -> list[str]:
    """Project-relative POSIX NFC paths of every file of the project at `root` (see the module text), sorted."""
    return project_listing(root, timeout, staged=staged).paths


def has_trusted_lock(root: Path) -> bool:
    """A Lock exists: `run_verify` opened the Runtime through it, so `vendor/rulebook/` matched the Pin (Story 3.3)."""
    return lock_file(root).is_file()
