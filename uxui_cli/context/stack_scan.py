"""One read-only walk of a Consumer repo for stack detection (Story 5.2; FR-24; audit MV-11, TR-02).

`os.walk` top-down; the directories of `config.STACK_SCAN_SKIPPED_DIRS` are cut from the walk before it enters them
(never listed, no file under them opened). No file count cap: the result does not depend on how many files exist.
Only `package.json` files and the root `pnpm-workspace.yaml` are opened, through `read_text_file`;
one that is a symlink to a place outside the project is not read (`manifest_errors`).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..config import PACKAGE_MANIFEST_FILE, PNPM_WORKSPACE_FILE, STACK_SCAN_SKIPPED_DIRS
from ..kernel import UxuiError, project_file

ROOT_DIR = "."
MANIFEST_ENCODING = "utf-8"


@dataclass
class ProjectScan:
    files: list[str] = field(default_factory=list)  # project-relative POSIX paths, sorted
    dirs: set[str] = field(default_factory=set)  # every directory walked (`.` the root)
    manifests: dict[str, dict[str, Any]] = field(default_factory=dict)  # directory -> parsed package.json
    manifest_errors: list[str] = field(default_factory=list)  # `<path>: <why>` of a manifest that could not be read
    pnpm_workspace_text: str | None = None


def read_text_file(path: Path) -> str:
    """The one place stack detection opens a file (tests record the calls)."""
    with open(path, encoding=MANIFEST_ENCODING) as fh:
        return fh.read()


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


def scan_project(project_root: Path) -> ProjectScan:
    root = str(Path(project_root).resolve())
    scan = ProjectScan()
    for current, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in STACK_SCAN_SKIPPED_DIRS)  # cut before entering
        rel_dir = _rel(root, current)
        scan.dirs.add(rel_dir)
        for name in filenames:
            scan.files.append(name if rel_dir == ROOT_DIR else f"{rel_dir}/{name}")
        if PACKAGE_MANIFEST_FILE in filenames:
            _read_manifest(scan, root, rel_dir)
        if rel_dir == ROOT_DIR and PNPM_WORKSPACE_FILE in filenames:
            try:
                scan.pnpm_workspace_text = read_text_file(project_file(Path(root), PNPM_WORKSPACE_FILE))
            except (UxuiError, OSError, UnicodeDecodeError) as e:
                scan.manifest_errors.append(f"{PNPM_WORKSPACE_FILE}: {e}")
    scan.files.sort()
    return scan
