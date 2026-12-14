"""Profiles per App scope in the verify Envelope (Story 5.4; FR-53; AD-9): report only.

`detectedProfiles` and `profileDetection` (`signals` or `none`), keyed by App scope name, come from the one detection
function of `config` (`config.profiles_by_app_scope`, Story 5.2) on the project files the run listed. They never change
the Checks a run runs, its status or its exit code (AD-9): nothing in the engine reads them. The manifests are read
from the work tree (a `--scope staged` run too: a report field, not a checked file); one that cannot be read or parsed
counts as absent, so detection on it gives no signal (`uxui doctor` / `uxui context` report manifest errors).
"""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
from typing import Any, Mapping, Sequence

from ..config import (PACKAGE_MANIFEST_FILE, PNPM_WORKSPACE_FILE, list_workspaces, profiles_by_app_scope,
                      workspace_patterns)
from ..kernel import InvalidError, read_text

DETECTED_PROFILES_FIELD = "detectedProfiles"
PROFILE_DETECTION_FIELD = "profileDetection"
_ROOT_DIR = "."


def _read(path: Path) -> str | None:
    try:
        return read_text(path)
    except (OSError, UnicodeDecodeError):  # report-only input: an unreadable file is treated as absent
        return None


def _manifests(root: Path, paths: Sequence[str]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for rel in paths:
        if PurePosixPath(rel).name != PACKAGE_MANIFEST_FILE:
            continue
        text = _read(root / rel)
        try:
            doc = json.loads(text) if text is not None else None
        except ValueError:  # not JSON: absent for detection (see the module text)
            doc = None
        if isinstance(doc, dict):
            parent = PurePosixPath(rel).parent.as_posix()
            out[_ROOT_DIR if parent in ("", _ROOT_DIR) else parent] = doc
    return out


def profile_fields(root: Path, cfg: Mapping[str, Any], paths: Sequence[str]) -> dict[str, Any]:
    """`{detectedProfiles: {scope: [...]}, profileDetection: {scope: "signals"|"none"}}` for every App scope."""
    manifests = _manifests(root, paths)
    pnpm = _read(root / PNPM_WORKSPACE_FILE) if PNPM_WORKSPACE_FILE in paths else None
    try:
        patterns = workspace_patterns(manifests.get(_ROOT_DIR), pnpm)
    except InvalidError:  # bad `pnpm-workspace.yaml` YAML: fall back to `package.json#workspaces`, as `context` does
        patterns = workspace_patterns(manifests.get(_ROOT_DIR), None)
    report = profiles_by_app_scope(cfg, paths, workspaces=list_workspaces(patterns, manifests), manifests=manifests)
    return {DETECTED_PROFILES_FIELD: {r["name"]: r["detectedProfiles"] for r in report},
            PROFILE_DETECTION_FIELD: {r["name"]: r["profileDetection"] for r in report}}
