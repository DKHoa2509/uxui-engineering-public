"""Where `uxui baseline` writes the Baseline (Story 7.4 follow-up; FR-52; AD-7, AD-8).

AD-8: `paths` relocates the Baseline, relative to the project root (default `<paths.root>/governance/uxui-baseline.json`).
The Framework zone (`zone.is_baseline_file`) admits the Baseline by its reserved file name in any directory outside the
Framework's own (`.uxui/`, `vendor/rulebook/`, Host Skill directories), so `paths.baseline` may name another
directory, never another file name. `baseline_rel` checks the config value (pure); `guard_baseline_on_disk` checks the
project tree before the snapshot reads it: a path outside the project root, through a symlink or resolving outside the
root stops the command with `PATH_BOUNDARY_DENIED` (exit 2) before anything is planned.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

from ...config import config_path, convert_config
from ...kernel import InvalidError
from ..zone import BASELINE_FILE_NAME, BASELINE_REL, framework_zone, is_normal_rel
from .export_paths import PATH_BOUNDARY_DENIED

BASELINE_KEY = "baseline"
_ZONE = framework_zone()


def _path_denied(rel: str, why: str) -> InvalidError:
    return InvalidError(f"Refusing paths.baseline {rel}: {why}", reason_code=PATH_BOUNDARY_DENIED, paths=[rel])


def baseline_rel(cfg: Mapping[str, Any] | None) -> str:
    """Project-relative path of the Baseline the config names (`paths.baseline`, else under `paths.root`)."""
    rel = config_path(convert_config(dict(cfg))[0], BASELINE_KEY) if cfg is not None else BASELINE_REL
    if not is_normal_rel(rel):
        raise _path_denied(rel, "it is not a relative path inside the project root (no absolute path, `.` or `..`)")
    if rel.rsplit("/", 1)[-1] != BASELINE_FILE_NAME:
        raise _path_denied(rel, f"the Baseline file is always named {BASELINE_FILE_NAME}; set paths.baseline to "
                           f"<directory>/{BASELINE_FILE_NAME} or remove it")
    folded = rel.casefold()  # macOS and Windows file systems ignore case: `.UXUI/` is `.uxui/`
    if any(folded.startswith(d.casefold() + "/") for d in _ZONE.dirs) or not _ZONE.is_baseline_file(rel):
        raise _path_denied(rel, "it is inside a directory the Framework owns; pick a directory of the project")
    return rel


def guard_baseline_on_disk(project_root: Path, rel: str) -> None:
    """`PATH_BOUNDARY_DENIED` when a component of `rel` is a symlink or the path resolves outside the project root."""
    root = Path(os.path.abspath(project_root))
    cur = root
    for part in rel.split("/"):
        cur = cur / part
        if cur.is_symlink():
            raise _path_denied(rel, f"{cur.relative_to(root).as_posix()} is a symlink; name a real directory")
    if not Path(os.path.realpath(root / rel)).is_relative_to(Path(os.path.realpath(root))):
        raise _path_denied(rel, f"it resolves outside the project root {root}")
