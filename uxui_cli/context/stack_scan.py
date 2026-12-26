"""One read-only walk of a Consumer repo for stack detection (Story 5.2; FR-24; audit MV-11, TR-02).

`os.walk` top-down; the directories of `config.STACK_SCAN_SKIPPED_DIRS` are cut from the walk before it enters them
(never listed, no file under them opened), and so are a Python virtual environment of any name and `target` next to a
Rust or Maven manifest. What git ignores is no source of the project either: in a work tree, those files are left out
after the walk, before any manifest is read (one `git check-ignore`; tracked files always stay). Outside git, or when
git gives no answer, the names above are all that is left out. No file count cap: the result does not depend on how many files exist.
Only `package.json` files and the root `pnpm-workspace.yaml` are opened, through `read_text_file`;
one that is a symlink to a place outside the project is not read (`manifest_errors`). The text of template files (`.php`, `.erb`,
...) is read too, only to tell the ones that write HTML (`ProjectScan.templates`, `config.template_ui_files`).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..config import (BUILD_OUTPUT_DIR_MANIFESTS, PACKAGE_MANIFEST_FILE, PNPM_WORKSPACE_FILE, STACK_SCAN_SKIPPED_DIRS,
                      VIRTUAL_ENV_MARKER_FILE, is_ui_file, template_ui_files)
from ..kernel import UxuiError, git_check_ignore, git_marker_root, project_file

ROOT_DIR = "."
MANIFEST_ENCODING = "utf-8"
TEMPLATE_MAX_FILE_BYTES = 4 * 1024 * 1024  # as `verify` reads them; a larger template counts as File UI unread
GIT_ENTRY = ".git"  # a directory, or a file in a submodule or a linked worktree


@dataclass
class ProjectScan:
    files: list[str] = field(default_factory=list)  # project-relative POSIX paths, sorted
    dirs: set[str] = field(default_factory=set)  # every directory walked (`.` the root)
    manifests: dict[str, dict[str, Any]] = field(default_factory=dict)  # directory -> parsed package.json
    manifest_errors: list[str] = field(default_factory=list)  # `<path>: <why>` of a manifest that could not be read
    pnpm_workspace_text: str | None = None
    templates: frozenset[str] = frozenset()  # template files that write HTML: File UI by content

    def is_ui(self, rel: str) -> bool:
        return is_ui_file(rel) or rel in self.templates


def read_text_file(path: Path) -> str:
    """The one place stack detection opens a file (tests record the calls)."""
    with open(path, encoding=MANIFEST_ENCODING) as fh:
        return fh.read()


def _template_text(root: str, rel: str) -> str | None:
    """Text of a template file for `config.template_ui_files`; None: there, but not readable as a project file."""
    try:
        path = project_file(Path(root), rel)
        if not path.is_file() or path.stat().st_size > TEMPLATE_MAX_FILE_BYTES:
            return None
        return path.read_bytes().decode(MANIFEST_ENCODING, "replace")
    except (UxuiError, OSError):
        return None


def _rel(root: str, path: str) -> str:
    rel = os.path.relpath(path, root).replace(os.sep, "/")
    return ROOT_DIR if rel in ("", ".") else rel


def _read_manifest(scan: ProjectScan, root: str, rel_dir: str) -> None:
    rel = PACKAGE_MANIFEST_FILE if rel_dir == ROOT_DIR else f"{rel_dir}/{PACKAGE_MANIFEST_FILE}"
    try:
        doc = json.loads(read_text_file(project_file(Path(root), rel)))
    except (UxuiError, OSError, UnicodeDecodeError, ValueError) as e:  # reported in `manifestErrors`, the walk goes on
        scan.manifest_errors.append(f"{rel}: {e}")
        return
    if isinstance(doc, dict):
        scan.manifests[rel_dir] = doc
    else:
        scan.manifest_errors.append(f"{rel}: not a JSON object")


def _skipped(name: str, filenames: list[str]) -> bool:
    return name in STACK_SCAN_SKIPPED_DIRS or not BUILD_OUTPUT_DIR_MANIFESTS.get(name, frozenset()).isdisjoint(filenames)


def _parents(rel: str) -> list[str]:
    parts = rel.split("/")[:-1]
    return ["/".join(parts[:n]) for n in range(len(parts), 0, -1)]


def _drop_git_ignored(scan: ProjectScan, root: str, other_repos: set[str]) -> None:
    """Remove the files git ignores, and the directories that hold no other file. Files of a nested repo or submodule
    are not asked about: git refuses the whole question over one path inside a submodule."""
    if git_marker_root(Path(root)) is None:
        return  # no work tree: no process is started to learn that
    asked = [f for f in scan.files if other_repos.isdisjoint(_parents(f))] if other_repos else scan.files
    ignored = set(git_check_ignore(Path(root), asked) or ())
    if not ignored or len(ignored) == len(scan.files):  # all of it: the project itself lies in an ignored directory
        return
    kept = [f for f in scan.files if f not in ignored]
    used = {d for f in kept for d in _parents(f)}
    scan.dirs -= {d for f in ignored for d in _parents(f)} - used
    scan.files = kept


def scan_project(project_root: Path) -> ProjectScan:
    root = str(Path(project_root).resolve())
    scan = ProjectScan()
    other_repos: set[str] = set()
    for current, dirnames, filenames in os.walk(root):
        rel_dir = _rel(root, current)
        if rel_dir != ROOT_DIR and VIRTUAL_ENV_MARKER_FILE in filenames:
            dirnames[:] = []
            continue
        if rel_dir != ROOT_DIR and (GIT_ENTRY in dirnames or GIT_ENTRY in filenames):
            other_repos.add(rel_dir)
        dirnames[:] = sorted(d for d in dirnames if not _skipped(d, filenames))  # cut before entering
        scan.dirs.add(rel_dir)
        for name in filenames:
            scan.files.append(name if rel_dir == ROOT_DIR else f"{rel_dir}/{name}")
    scan.files.sort()
    _drop_git_ignored(scan, root, other_repos)
    for rel in scan.files:
        parent, _, name = rel.rpartition("/")
        if name == PACKAGE_MANIFEST_FILE:
            _read_manifest(scan, root, parent or ROOT_DIR)
    if PNPM_WORKSPACE_FILE in scan.files:
        try:
            scan.pnpm_workspace_text = read_text_file(project_file(Path(root), PNPM_WORKSPACE_FILE))
        except (UxuiError, OSError, UnicodeDecodeError) as e:
            scan.manifest_errors.append(f"{PNPM_WORKSPACE_FILE}: {e}")
    scan.templates = template_ui_files(scan.files, lambda rel: _template_text(root, rel))
    return scan
