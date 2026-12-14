"""Every file of the project a verify run sees (review H-3; Story 5.4; AD-5, PRD §3).

The File UI of a project do not depend on its config: files git lists under the project root (tracked, and untracked
not ignored by a `.gitignore` of the tree; `--scope staged`: the index only, AD-13) whose suffix is in the Framework
list (`config.UI_FILE_SUFFIXES`); without git, every file under the root outside `config.NO_GIT_SKIPPED_DIRS`.
`project_paths` lists them all (Story 5.4: the engine hands the list to `config.select_ui_files` and `config.placement`,
which leave `vendor/rulebook/` out only when the project has a Lock that `run_verify` checked against the Pin).
Story 6.2: the files of a checked-out git submodule are project files; `project_listing` also returns the nested
repositories git lists as a directory (counted by `config.select_ui_files` as the `SCOPE_EXCLUDED` source `submodule`).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from ..config import NO_GIT_SKIPPED_DIRS
from ..frameworkdata import lock_file
from ..kernel import UnavailableError, git_marker_root, git_project_files
from .scope import nfc

NO_GIT = "NO_GIT"


def _walk(root: Path) -> list[str]:
    found: list[str] = []
    for folder, dirs, files in os.walk(root):  # never follows directory symlinks
        dirs[:] = sorted(d for d in dirs if d not in NO_GIT_SKIPPED_DIRS)
        base = Path(folder).relative_to(root)
        found.extend((base / f).as_posix() for f in sorted(files))
    return found


@dataclass(frozen=True)
class ProjectListing:
    """`paths`: every file of the project (sorted); `nested_repos` (Story 6.2): directories git lists without their
    files, a submodule not checked out (its gitlink) or an untracked nested repository (`dir/`), sorted."""

    paths: list[str]
    nested_repos: list[str]


def project_listing(root: Path, timeout: float, *, staged: bool = False) -> ProjectListing:
    """Every file of the project at `root` (see the module text) and the nested repositories git cannot list."""
    if git_marker_root(root) is None:
        return ProjectListing(sorted({nfc(rel) for rel in _walk(root)}), [])
    names = git_project_files(root, timeout, cached_only=staged)
    if names is None:
        raise UnavailableError(f"git could not list the files of {root}", reason_code=NO_GIT)
    repos = {nfc(n.rstrip("/")) for n in names
             if n.endswith("/") or ((root / n).is_dir() and not (root / n).is_symlink())}
    files = {nfc(n) for n in names if not n.endswith("/")} - repos
    return ProjectListing(sorted(files), sorted(repos))


def project_paths(root: Path, timeout: float, *, staged: bool = False) -> list[str]:
    """Project-relative POSIX NFC paths of every file of the project at `root` (see the module text), sorted."""
    return project_listing(root, timeout, staged=staged).paths


def has_trusted_lock(root: Path) -> bool:
    """A Lock exists: `run_verify` opened the Runtime through it, so `vendor/rulebook/` matched the Pin (Story 3.3)."""
    return lock_file(root).is_file()
