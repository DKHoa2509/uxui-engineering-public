"""`status`: read-only project state (alpha.1 `project_status`; Story 2.1c `lifecycle.inspect`, Story 4.1a `context`).

The body is unchanged; the Consumer repo paths and Ownership manifest readers come from the `lifecycle.inspect` barrel.
Story 2.12 (AD-9, LC-14): a config that is not a JSON object is `CONFIG_INVALID` (exit 2, not 5); without a Lock,
`installedVersion` is null (the config's alpha.1 `rulebookVersion` is no longer read).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import ensure_config_object
from ..frameworkdata import LOCK_REL, manifest_sha256, read_lock, verify_locked_runtime
from ..kernel import RUNTIME_API_VERSION, VERSION, find_repo_root, load_json, now_utc
from ..lifecycle.inspect import ACTIVE_TX_REL, MANAGED_MANIFEST_REL, VENDOR_REL, detect_managed_drift, load_managed_manifest


def project_status(project_root: Path) -> dict[str, Any]:
    root = find_repo_root(project_root)
    cfg_path = root / "design.config.json"
    lock_path = root / LOCK_REL
    managed = load_managed_manifest(root)
    active_tx = root / ACTIVE_TX_REL

    cfg = ensure_config_object(load_json(cfg_path)) if cfg_path.is_file() else None
    lock = read_lock(lock_path) if lock_path.is_file() else None
    drift = detect_managed_drift(root, managed) if (root / MANAGED_MANIFEST_REL).is_file() else {"modified": [], "missing": []}

    vendor_dir = root / VENDOR_REL
    vendor_manifest_sha = manifest_sha256(vendor_dir) if (vendor_dir / "MANIFEST.json").is_file() else None
    if lock is not None:
        pin_match, integrity_err = verify_locked_runtime(vendor_dir, lock)
    else:
        pin_match, integrity_err = False, None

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
