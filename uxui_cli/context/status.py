"""`status`: read-only project state (alpha.1 `project_status`; Story 2.1c `lifecycle.inspect`, Story 4.1a `context`).

The body is unchanged; the Consumer repo paths and Ownership manifest readers come from the `lifecycle.inspect` barrel.
Story 2.12 (AD-9, LC-14): a config that is not a JSON object is `CONFIG_INVALID` (exit 2, not 5); without a Lock,
`installedVersion` is null (the config's alpha.1 `rulebookVersion` is no longer read).
Audit 2026-12-22 item 61: a config or Lock whose real path lies outside the project is refused (`kernel.project_file`);
such a Runtime is reported in `runtimeIntegrityError`, unread.
A config, Lock or Ownership manifest that does not parse stops `status` with an error naming the file; `doctor` passes
`problems`, collects each of them and goes on with the rest.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from ..config import PROJECT_CONFIG_FILE, ensure_config_object
from ..frameworkdata import DESCRIPTOR_NAME, LOCK_REL, manifest_sha256, read_lock, verify_locked_runtime
from ..kernel import RUNTIME_API_VERSION, VERSION, ConflictError, UxuiError, find_repo_root, load_json, now_utc, project_file
from ..lifecycle.inspect import ACTIVE_TX_REL, MANAGED_MANIFEST_REL, VENDOR_REL, detect_managed_drift, load_managed_manifest

T = TypeVar("T")


def _installed_runtime(root: Path, lock: dict[str, Any] | None) -> tuple[str | None, bool, str | None]:
    """(`vendorManifestSha256`, `pinMatch`, `runtimeIntegrityError`). A Runtime outside the project is not read."""
    try:
        vendor_dir = project_file(root, VENDOR_REL)
        has_manifest = project_file(root, f"{VENDOR_REL}/{DESCRIPTOR_NAME}").is_file()
    except ConflictError as e:
        return None, False, str(e)
    pin_match, integrity_err = verify_locked_runtime(vendor_dir, lock) if lock is not None else (False, None)
    return manifest_sha256(vendor_dir) if has_manifest else None, pin_match, integrity_err


def _read(read: Callable[[], T], problems: list[UxuiError] | None, fallback: T) -> T:
    """`read()`; with a `problems` list its coded error is added there and `fallback` returned."""
    try:
        return read()
    except UxuiError as e:
        if problems is None:
            raise
        problems.append(e)
        return fallback


def project_status(project_root: Path, *, problems: list[UxuiError] | None = None) -> dict[str, Any]:
    root = find_repo_root(project_root)
    cfg_path = project_file(root, PROJECT_CONFIG_FILE)
    lock_path = project_file(root, LOCK_REL)
    managed = _read(lambda: load_managed_manifest(root), problems, None)
    active_tx = root / ACTIVE_TX_REL

    cfg = _read(lambda: ensure_config_object(load_json(cfg_path, rel=PROJECT_CONFIG_FILE)), problems, None) if cfg_path.is_file() else None
    lock = _read(lambda: read_lock(lock_path, rel=LOCK_REL), problems, None) if lock_path.is_file() else None
    drift = detect_managed_drift(root, managed) if managed is not None and (root / MANAGED_MANIFEST_REL).is_file() else {"modified": [], "missing": []}

    vendor_manifest_sha, pin_match, integrity_err = _installed_runtime(root, lock)

    return {
        "projectRoot": str(root),
        "cliVersion": VERSION,
        "runtimeApiVersion": RUNTIME_API_VERSION,
        "initialized": cfg is not None and lock is not None,
        "incompleteTransaction": active_tx.is_file(),
        "installedVersion": lock.get("runtimeVersion") if lock else None,
        "channel": lock.get("channel") if lock else None,
        "pinMatch": pin_match,
        "runtimeIntegrityError": integrity_err,
        "lockManifestSha256": lock.get("manifestSha256") if lock else None,
        "vendorManifestSha256": vendor_manifest_sha,
        "configSchemaVersion": cfg.get("schemaVersion") if cfg else None,
        "configStatus": cfg.get("status") if cfg else None,
        "tier": cfg.get("tier") if cfg else None,
        "profiles": cfg.get("profiles", []) if cfg else [],
        "adapters": lock.get("adapters", {}) if lock else {},
        "managedDrift": drift,
        "networkUsed": False,
        "timestamp": now_utc(),
    }
