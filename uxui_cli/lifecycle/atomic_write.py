"""Atomic replacement of one project file by a Transaction or its recovery (AD-7, AD-8).

`replace_file` writes a temporary file beside the target, flushes it, then renames it over the target: a process
killed at any point leaves the old bytes or the new ones, never a part of them. The temporary file is named after the
target and the Transaction (`.<name>.<txId>.uxui-tmp`), so recovery finds the ones of the Journal it recovers
(`remove_write_temps`), and `repair`, which cannot read a damaged Journal, finds them by that form
(`sweep_write_temps`). The Lock and the Ownership manifest go through `kernel.write_json`; its leftovers in `.uxui/`
are removed by `sweep_state_temps`. Callers hold the project lock.
"""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path
from typing import Iterable

from ..frameworkdata import LOCK_REL
from ..hosts import ALL_SKILL_DIRS
from ..kernel import UxuiError, fsync_dir, safe_inside
from .ownership import MANAGED_MANIFEST_REL

TEMP_SUFFIX = ".uxui-tmp"
# `txId` as `journal.commit_transaction` makes it (`uuid4().hex[:12]`).
_TEMP_RE = re.compile(r"^\..+\.[0-9a-f]{12}" + re.escape(TEMP_SUFFIX) + r"$")
# What `kernel.write_text` names its temporary file for the two state files (`.<name>.<uuid4 hex>.tmp`).
_STATE_TEMP_RE = re.compile(r"^\.(" + "|".join(re.escape(rel.rsplit("/", 1)[-1]) for rel in (LOCK_REL, MANAGED_MANIFEST_REL))
                            + r")\.[0-9a-f]{32}\.tmp$")


def _temp_name(name: str, tx_id: str) -> str:
    return f".{name}.{tx_id}{TEMP_SUFFIX}"


def _keep_metadata(tmp: Path, target: Path) -> None:
    """Give `tmp` the owner (where the process may) and the mode of the file it replaces."""
    old, new = target.stat(), tmp.stat()
    if hasattr(os, "chown") and (old.st_uid, old.st_gid) != (new.st_uid, new.st_gid):
        try:
            os.chown(tmp, old.st_uid, old.st_gid)
        except PermissionError:
            pass  # only root may give a file away: the user running the command owns it then, as with an editor
    os.chmod(tmp, stat.S_IMODE(old.st_mode))


def replace_file(target: Path, data: bytes, tx_id: str) -> None:
    """Put `data` at `target` in one step. An existing file keeps its mode, and a read-only one fails as a write in
    place would (a rename alone would replace it); a missing one gets the default mode."""
    exists = target.is_file()
    if exists:
        with target.open("r+b"):
            pass  # raises PermissionError when the user made the file read-only
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(_temp_name(target.name, tx_id))
    created = False
    try:
        with tmp.open("xb") as f:
            created = True
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if exists:
            _keep_metadata(tmp, target)
        os.replace(tmp, target)
    except BaseException:
        if created:
            tmp.unlink(missing_ok=True)
        raise
    fsync_dir(target.parent)


def remove_write_temp(root: Path, rel: str, tx_id: str) -> None:
    """Remove the temporary file the Transaction `tx_id` may have left beside `rel` (never through a symlink)."""
    parent, _, name = rel.rpartition("/")
    temp = _temp_name(name, tx_id)
    safe_inside(root, f"{parent}/{temp}" if parent else temp).unlink(missing_ok=True)


def _sweep_dir(directory: Path, pattern: re.Pattern[str]) -> None:
    if not directory.is_dir():
        return
    for child in directory.iterdir():
        if pattern.match(child.name) and child.is_file() and not child.is_symlink():
            child.unlink()


def sweep_write_temps(root: Path, rels: Iterable[str]) -> None:
    """Remove the temporary files of any Transaction beside `rels` and below every Host Skill directory. A path
    through a symlink is skipped: no write command writes there."""
    dirs: set[Path] = set()
    for rel in rels:
        try:
            dirs.add(safe_inside(root, rel).parent)
        except UxuiError:
            continue
    for base in ALL_SKILL_DIRS:
        try:
            dirs |= {Path(current) for current, _, _ in os.walk(safe_inside(root, base), followlinks=False)}
        except UxuiError:
            continue
    for directory in sorted(dirs):
        _sweep_dir(directory, _TEMP_RE)


def sweep_state_temps(root: Path) -> None:
    """Remove the temporary files of the Lock and the Ownership manifest."""
    _sweep_dir(safe_inside(root, LOCK_REL).parent, _STATE_TEMP_RE)
