"""Read-only snapshot for `uxui repair` (Story 2.8; FR-5, FR-8; AD-6, AD-7, AD-8; LC-09).

Captures what a repair may decide from, without the Journal's content: the Lock (the commit marker), whether the
Runtime matches its Pin, each Runtime directory a Transaction left in `.uxui/transactions/` and whether it matches
the Pin, each preimage set `pre-<txId>/` (only regular files, no symlink component, and only paths in the fixed
Framework zone; anything else is listed as ignored), the files those preimages would replace, and the Ownership
manifest now on disk with the state of each file it records.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Collection, Mapping

from ...frameworkdata import LOCK_REL, has_open_journal, lock_file, read_lock, verify_locked_runtime
from ...kernel import UxuiError, parse_json, safe_inside
from ..filestate import FileState, file_state_of, read_file_state
from ..journal_health import journal_problem
from ..layout import (
    LEGACY_RUNTIME_PRE_PREFIX,
    PREIMAGE_COMPLETE_NAME,
    PREIMAGE_DIR_PREFIX,
    RUNTIME_NEW_PREFIX,
    RUNTIME_PRE_PREFIX,
    TX_DIR_REL,
    VENDOR_REL,
)
from ..ownership import MANAGED_MANIFEST_REL
from ..recovery_policy import SKILL_DIRS, export_only
from ..recovery_proof import ExportProof, export_hashes, proven_blocks, read_runtime_trees
from ..restore import read_regular_file, regular_file
from ..zone import framework_zone
from .manifest_guard import require_valid_manifest

RUNTIME_DIR_PREFIXES = (RUNTIME_PRE_PREFIX, RUNTIME_NEW_PREFIX, LEGACY_RUNTIME_PRE_PREFIX)


@dataclass(frozen=True)
class PreimageSet:
    """One `pre-<txId>/` directory: preimage bytes and the current state of the file each would replace."""

    dir_rel: str
    preimages: Mapping[str, FileState]
    targets: Mapping[str, FileState]
    ignored: tuple[str, ...] = ()


@dataclass(frozen=True)
class RepairSnapshot:
    root: Path
    lock: dict[str, Any] | None  # None: an open Journal and no Lock (`installed_root`)
    lock_state: FileState
    journal_present: bool
    journal_problem: str | None
    runtime_matches_pin: bool
    runtime_problem: str | None
    # Runtime directories in the Transaction directory (project-relative) -> whether each matches the Pin.
    runtime_candidates: Mapping[str, bool] = field(default_factory=dict)
    preimage_sets: tuple[PreimageSet, ...] = ()
    manifest: Mapping[str, Any] = field(default_factory=dict)
    manifest_files: Mapping[str, FileState] = field(default_factory=dict)
    # Epic 2 review HIGH 1 / MEDIUM 1: Skill files (path under `skills/` -> SHA-256) of the installed Runtime and of
    # each Runtime directory in the Transaction directory, keyed like `runtime_candidates` (plus `VENDOR_REL`).
    runtime_skills: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    # MEDIUM 1: the file at every Host Skill directory path a Skill of `runtime_skills` projects to (regular files).
    skill_files: Mapping[str, FileState] = field(default_factory=dict)
    # Security review of HIGH 1: keys of `runtime_skills` whose tree is trusted (`recovery_proof.runtime_trusted`);
    # only those prove ownership. And the SHA-256 of the Managed block the Lock on disk renders.
    trusted_runtimes: frozenset[str] = frozenset()
    rendered_blocks: frozenset[str] = frozenset()
    # Story 6.8 follow-up: SHA-256 of every format's `tokens export` rebuilt from the trusted trees (only when a
    # preimage or a manifest entry names a file the zone admits by name alone).
    export_hashes: frozenset[str] = frozenset()


def _tx_children(root: Path) -> list[os.DirEntry[str]]:
    tx_dir = safe_inside(root, TX_DIR_REL)
    if not tx_dir.is_dir():
        return []
    with os.scandir(tx_dir) as it:
        return sorted(it, key=lambda e: e.name)


def _preimage_set(root: Path, dir_rel: str) -> PreimageSet:
    zone = framework_zone()
    base = safe_inside(root, dir_rel)
    preimages: dict[str, FileState] = {}
    ignored: list[str] = []
    for current, dirs, files in os.walk(base, followlinks=False):
        for name in sorted(files) + sorted(d for d in dirs if os.path.islink(os.path.join(current, d))):
            rel = Path(current, name).relative_to(base).as_posix()
            if rel == PREIMAGE_COMPLETE_NAME:
                continue
            try:
                pre = regular_file(root, f"{dir_rel}/{rel}") if zone.contains(rel) else None
                if pre is None:
                    raise IsADirectoryError(rel)
                preimages[rel] = file_state_of(rel, read_regular_file(pre))
            except (UxuiError, OSError):
                ignored.append(rel)  # outside the zone, a symlink, or not a regular file: never restored
    targets: dict[str, FileState] = {}
    for rel in sorted(preimages):
        try:
            targets[rel] = read_file_state(root, rel)
        except UxuiError:
            ignored.append(rel)  # the target path runs through a symlink
    kept = {rel: st for rel, st in preimages.items() if rel in targets}
    return PreimageSet(dir_rel, kept, targets, tuple(sorted(set(ignored))))


def _manifest(root: Path) -> tuple[dict[str, Any], dict[str, FileState]]:
    """The Ownership manifest on disk and the state of each file it records (empty when unreadable)."""
    try:
        state = read_file_state(root, MANAGED_MANIFEST_REL)
        manifest = parse_json(state.data.decode("utf-8")) if state.data is not None else {}
    except (UxuiError, OSError, UnicodeDecodeError):
        return {}, {}
    files = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files, dict):
        return {}, {}
    states: dict[str, FileState] = {}
    for rel in sorted(files):
        try:
            states[rel] = read_file_state(root, rel)
        except UxuiError:
            continue  # not a project path the Framework could have written
    return manifest, states


def take_repair_snapshot(root: Path, digests: Collection[str] = (),
                         export_proof: ExportProof | None = None) -> RepairSnapshot:
    """Read everything `plan_repair` needs. The caller has checked that a Lock or an open Journal exists."""
    lock_path = lock_file(root)
    lock = read_lock(lock_path, rel=LOCK_REL) if lock_path.is_file() else None
    vendor = safe_inside(root, VENDOR_REL)
    ok, why = verify_locked_runtime(vendor, lock) if lock is not None else (True, None)  # no Pin to differ from
    candidates: dict[str, bool] = {}
    sets: list[PreimageSet] = []
    for entry in _tx_children(root):
        if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
            continue
        rel = f"{TX_DIR_REL}/{entry.name}"
        if entry.name.startswith(RUNTIME_DIR_PREFIXES):
            candidates[rel] = lock is not None and verify_locked_runtime(Path(entry.path), lock)[0]
        elif entry.name.startswith(PREIMAGE_DIR_PREFIX):
            sets.append(_preimage_set(root, rel))
    manifest, manifest_files = _manifest(root)
    if manifest:  # Story 2.13: a readable but repo-edited manifest never steers what repair removes
        require_valid_manifest(manifest)
    skills, trusted = read_runtime_trees(root, [VENDOR_REL, *candidates], digests=digests)
    projected: dict[str, FileState] = {}
    for rel in sorted({f"{base}/{sub}" for base in SKILL_DIRS for tree in skills.values() for sub in tree}):
        try:
            state = read_file_state(root, rel)
        except UxuiError:
            continue  # through a symlink: never removed
        if state.is_file:
            projected[rel] = state
    named = any(export_only(rel) for rel in (*manifest_files, *(r for s in sets for r in s.preimages)))
    return RepairSnapshot(
        root=root, lock=lock, lock_state=read_file_state(root, LOCK_REL), journal_present=has_open_journal(root),
        journal_problem=journal_problem(root), runtime_matches_pin=ok, runtime_problem=None if ok else why,
        runtime_candidates=candidates, preimage_sets=tuple(sets), manifest=manifest, manifest_files=manifest_files,
        runtime_skills=skills, skill_files=projected, trusted_runtimes=trusted,
        rendered_blocks=proven_blocks(root, trusted),
        export_hashes=export_hashes(root, trusted, export_proof if named else None))
