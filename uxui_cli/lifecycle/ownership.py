"""Ownership manifest `.uxui/managed-files.json`: load, save, drift of managed files and blocks.

alpha.1 code moved from `uxui_cli/ownership.py` (Story 2.1c). Story 2.2: drift is computed by the pure
`managed_drift` over captured `FileState`s and decides file ownership through `classify` (AD-8).
Story 2.3: write commands save `schemaVersion` 2 (JSON Schema `managed-files.schema.json`): each managed
file records its `source`, `seeded` lists user-owned files by path (no hash), `directories` the directories
the Framework created. An alpha.1 manifest (`schemaVersion` 1) is read as is; `seeded_paths` then falls back
to `ALPHA1_SEEDED_PATHS`.
"""
from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import Any, Collection, Mapping

from jsonschema import Draft202012Validator

from ..kernel import ConflictError, UxuiError, load_json, parse_json, safe_inside, sha256_bytes, write_json
from .line_endings import same_text
from .ownership_class import MODIFIED_MANAGED, classify
from .filestate import FileState, read_file_state
from .managed_block import decode_instruction_file, extract_managed_block

MANAGED_MANIFEST_REL = ".uxui/managed-files.json"
MANAGED_MANIFEST_SCHEMA_VERSION = 2
LEGACY_MANAGED_MANIFEST_SCHEMA_VERSION = 1
MANAGED_MANIFEST_SCHEMA_NAME = "managed-files.schema.json"
ADAPTER_MODE_PROJECT = "project"
# `source` of a managed file projected from the Runtime (Host Skills); a command name otherwise (AD-8).
SOURCE_RUNTIME = "runtime"
# Story 6.8: `source` of a file `uxui tokens export` wrote (only that command replaces or deletes it).
SOURCE_TOKENS_EXPORT = "tokens-export"
# Story 7.4: `source` of the Baseline `uxui baseline` wrote (only that command replaces it).
SOURCE_BASELINE = "baseline"
# alpha.1 `seeded` files (AD-8): created once, then the user's. `seeded_paths` returns them for an alpha.1
# manifest, which has no `seeded` entry (Story 2.3).
ALPHA1_SEEDED_PATHS: tuple[str, ...] = (
    "design.config.json",
    "governance/exceptions.json",
    "testing/performance-budget.json",
    "testing/support-matrix.json",
)


def managed_manifest_schema_version(manifest: Mapping[str, Any]) -> int:
    v = manifest.get("schemaVersion", LEGACY_MANAGED_MANIFEST_SCHEMA_VERSION)
    return v if isinstance(v, int) else LEGACY_MANAGED_MANIFEST_SCHEMA_VERSION


def is_legacy_managed_manifest(manifest: Mapping[str, Any]) -> bool:
    return managed_manifest_schema_version(manifest) < MANAGED_MANIFEST_SCHEMA_VERSION


def seeded_paths(manifest: Mapping[str, Any]) -> tuple[str, ...]:
    """The `seeded` set `classify` uses: the manifest's entry, or the alpha.1 list when it has none (Story 2.3)."""
    if "seeded" in manifest:
        return tuple(manifest["seeded"])
    return ALPHA1_SEEDED_PATHS


def build_managed_manifest(files: Mapping[str, Any], blocks: Mapping[str, Any], *, seeded: Collection[str],
                           directories: Collection[str]) -> dict[str, Any]:
    """A `schemaVersion` 2 Ownership manifest (lists sorted, no duplicates)."""
    return {"schemaVersion": MANAGED_MANIFEST_SCHEMA_VERSION, "adapterMode": ADAPTER_MODE_PROJECT,
            "files": dict(files), "managedBlocks": dict(blocks), "seeded": sorted(set(seeded)),
            "directories": sorted(set(directories))}


def managed_entry(sha256: str, source: str) -> dict[str, str]:
    return {"sha256": sha256, "owner": "framework", "source": source}


def managed_manifest_errors(obj: Any) -> list[str]:
    """Schema errors of a `schemaVersion` 2 Ownership manifest (empty = valid)."""
    schema = parse_json(resources.files(__package__).joinpath(MANAGED_MANIFEST_SCHEMA_NAME).read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(obj), key=lambda e: [str(x) for x in e.path])
    return [f"{'/'.join(str(x) for x in e.path) or '<root>'}: {e.message}" for e in errors]


def empty_managed_manifest() -> dict[str, Any]:
    return {"schemaVersion": 1, "adapterMode": "project", "files": {}, "managedBlocks": {}}


def load_managed_manifest(project_root: Path) -> dict[str, Any]:
    p = safe_inside(project_root, MANAGED_MANIFEST_REL)
    if not p.is_file():
        return empty_managed_manifest()
    manifest = load_json(p, rel=MANAGED_MANIFEST_REL)
    if not (isinstance(manifest, dict) and all(isinstance(manifest.get(k, {}), dict) for k in ("files", "managedBlocks"))):
        raise ConflictError(f"{MANAGED_MANIFEST_REL} is not an Ownership manifest: a JSON object with objects `files` and "
                            "`managedBlocks`", reason_code="MALFORMED_MANIFEST", paths=[MANAGED_MANIFEST_REL])
    return manifest


def save_managed_manifest(project_root: Path, manifest: dict[str, Any]) -> None:
    errors = managed_manifest_errors(manifest)
    if errors:  # a manifest this CLI built that fails its own schema is a CLI defect (exit 5), never written
        raise UxuiError("Ownership manifest does not match its schema: " + "; ".join(errors))
    p = safe_inside(project_root, MANAGED_MANIFEST_REL)
    write_json(p, manifest)


def manifest_paths(manifest: Mapping[str, Any]) -> list[str]:
    """Managed files, then files holding a Managed block, each sorted (the order drift reads them)."""
    return sorted(manifest.get("files", {})) + sorted(manifest.get("managedBlocks", {}))


def managed_drift(manifest: Mapping[str, Any], states: Mapping[str, FileState]) -> dict[str, list[str]]:
    """Pure drift of managed files & blocks over captured `states` (every `manifest_paths` entry)."""
    modified: list[str] = []
    missing: list[str] = []
    for rel in sorted(manifest.get("files", {})):
        st = states[rel]
        if not st.is_file:
            missing.append(rel)
        elif classify(rel, st.sha256, manifest, (), data=st.data) == MODIFIED_MANAGED:  # Story 8.7: line endings
            modified.append(rel)
    for rel, meta in sorted(manifest.get("managedBlocks", {}).items()):
        st = states[rel]
        if st.data is None:
            missing.append(rel)
            continue
        found = extract_managed_block(decode_instruction_file(st.data, rel), meta["markerId"])  # Story 2.4: NON_UTF8_FILE
        if found is None:
            missing.append(f"{rel}#{meta['markerId']}")
        elif not same_text(found[2].encode("utf-8"), meta["blockSha256"]):  # Story 8.7: line endings only
            modified.append(f"{rel}#{meta['markerId']}")
    return {"modified": modified, "missing": missing}


def detect_managed_drift(project_root: Path, manifest: dict[str, Any]) -> dict[str, list[str]]:
    """Inspect managed files & blocks for local modification or missing files."""
    states = {rel: read_file_state(project_root, rel) for rel in manifest_paths(manifest)}
    return managed_drift(manifest, states)
