"""Upgrade of the alpha.1 Lock and Ownership manifest as a step of the plan (Story 2.3; AD-8, AD-20, AD-22, AD-25).

Pure. A write command writes both files in their `schemaVersion` 2 form inside its Transaction; the dry-run
Envelope lists the upgrade in `formatUpgrades`. Read-only commands never call this module. An alpha.1 Pin
(`manifestSha256`) is accepted only when it equals the SHA-256 of the installed `MANIFEST.json` bytes.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from ...frameworkdata import (
    DESCRIPTOR_NAME,
    LOCK_REL,
    LOCK_SCHEMA_VERSION,
    is_legacy_lock,
    legacy_pin_holds,
    lock_schema_version,
)
from ...kernel import ConflictError, UxuiError, parse_json
from ..layout import VENDOR_REL
from ..ownership import (
    MANAGED_MANIFEST_REL,
    MANAGED_MANIFEST_SCHEMA_VERSION,
    SOURCE_RUNTIME,
    is_legacy_managed_manifest,
    managed_manifest_schema_version,
)
from .snapshot import CONFIG_REL, Snapshot, parent_dirs


def lock_on_disk(snap: Snapshot) -> dict[str, Any] | None:
    """The Lock of the snapshot, else the captured Lock file parsed leniently (None when absent or unreadable)."""
    if snap.lock is not None:
        return snap.lock
    data = snap.file(LOCK_REL).data
    if data is None:
        return None
    try:
        obj = parse_json(data.decode("utf-8"))
    except (UxuiError, UnicodeDecodeError):
        return None  # `init` never read the Lock in alpha.1; an unreadable one is replaced, not reported
    return obj if isinstance(obj, dict) else None


def format_upgrades(snap: Snapshot) -> list[dict[str, Any]]:
    """`formatUpgrades` Envelope entries: the alpha.1 Lock and Ownership manifest this plan rewrites."""
    out: list[dict[str, Any]] = []
    lock = lock_on_disk(snap)
    if lock is not None and is_legacy_lock(lock):
        out.append({"path": LOCK_REL, "fromSchemaVersion": lock_schema_version(lock), "toSchemaVersion": LOCK_SCHEMA_VERSION})
    if snap.file(MANAGED_MANIFEST_REL).is_file and is_legacy_managed_manifest(snap.manifest):
        out.append({"path": MANAGED_MANIFEST_REL, "fromSchemaVersion": managed_manifest_schema_version(snap.manifest),
                    "toSchemaVersion": MANAGED_MANIFEST_SCHEMA_VERSION})
    return out


def guard_legacy_pin(lock: Mapping[str, Any], runtime_files: Mapping[str, str], where: str) -> None:
    """Refuse to upgrade an alpha.1 Lock whose Pin is not the SHA-256 of the `MANIFEST.json` at `where`."""
    if is_legacy_lock(lock) and not legacy_pin_holds(lock, runtime_files.get(DESCRIPTOR_NAME)):
        raise ConflictError(
            f"Refusing to upgrade the alpha.1 Lock: manifestSha256={lock.get('manifestSha256')} does not match "
            f"{where}/{DESCRIPTOR_NAME} (sha256={runtime_files.get(DESCRIPTOR_NAME)})",
            reason_code="PIN_MISMATCH",
        )


def _existed(snap: Snapshot, rel: str) -> bool:
    return snap.config_state.exists if rel == CONFIG_REL else snap.file(rel).exists


def framework_dirs(snap: Snapshot, writes: Iterable[str], *, runtime: bool, extra_dirs: Iterable[str] = ()) -> list[str]:
    """Directories the Framework created: those already in the manifest, plus every missing directory above
    a file this plan creates (Lock and manifest included), the Runtime directory and `extra_dirs`."""
    created = [rel for rel in writes if not _existed(snap, rel)]
    created += [rel for rel in (LOCK_REL, MANAGED_MANIFEST_REL) if not snap.file(rel).exists]
    candidates = {d for rel in created for d in parent_dirs(rel)}
    for d in [*([VENDOR_REL] if runtime else []), *extra_dirs]:
        candidates |= {*parent_dirs(d), d}
    new = {d for d in candidates if not snap.dir_exists(d)}
    return sorted(set(snap.manifest.get("directories", [])) | new)


def upgraded_entries(files: Mapping[str, Any]) -> dict[str, Any]:
    """Managed file entries with a `source`; alpha.1 entries are Host Skill projections of the Runtime."""
    return {rel: {**meta, "source": meta.get("source", SOURCE_RUNTIME)} for rel, meta in files.items()}
