"""Refuse an Ownership manifest a write command cannot trust before anything is planned (Story 2.13; AD-8).

Called on every snapshot of `init`, `update`, `rollback`, `uninstall` (`snapshot.with_manifest`) and `repair`
(`repair_snapshot.take_repair_snapshot`, when the manifest parses).

A `schemaVersion` 2 manifest must match `managed-files.schema.json`; any version must list only paths that stay
inside the project (`relpath.is_safe_rel`) under `files`, `managedBlocks`, `seeded` and `directories`. Otherwise
`MALFORMED_MANIFEST` (exit 4): nothing is written or removed.
"""
from __future__ import annotations

from typing import Any, Mapping

from ...kernel import ConflictError
from ..ownership import MANAGED_MANIFEST_REL, is_legacy_managed_manifest, managed_manifest_errors
from ..relpath import is_safe_rel


def _manifest_rels(manifest: Mapping[str, Any]) -> list[Any] | None:
    """Every path the manifest lists; None when an entry has the wrong shape."""
    rels: list[Any] = []
    for key in ("files", "managedBlocks"):
        entries = manifest.get(key, {})
        if not isinstance(entries, dict) or not all(isinstance(v, dict) for v in entries.values()):
            return None
        rels.extend(entries)
    for key in ("seeded", "directories"):
        entries = manifest.get(key, [])
        if not isinstance(entries, list):
            return None
        rels.extend(entries)
    return rels


def require_valid_manifest(manifest: Any) -> None:
    if not isinstance(manifest, Mapping):
        errors = ["not a JSON object"]
        rels: list[Any] | None = []
    else:
        errors = [] if is_legacy_managed_manifest(manifest) else managed_manifest_errors(manifest)
        rels = _manifest_rels(manifest)
    if rels is None:
        errors.append("files, managedBlocks, seeded or directories has the wrong shape")
    else:
        errors += [f"unsafe path {rel!r}" for rel in rels if not is_safe_rel(rel)]
    if errors:
        raise ConflictError("Ownership manifest is malformed; nothing was changed: " + "; ".join(errors[:5]),
                            reason_code="MALFORMED_MANIFEST", paths=[MANAGED_MANIFEST_REL])
