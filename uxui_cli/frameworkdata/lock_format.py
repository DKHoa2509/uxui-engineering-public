"""Lock format (AD-20, AD-22; Story 2.3): JSON Schema of the `schemaVersion` 2 Lock, the Pin of both formats,
and the one check of an installed Runtime against its Lock.

- `schemaVersion` 2 (written from Story 2.3): the Pin is `runtimeDigest`, the AD-20 Runtime digest (SHA-256 of
  the canonical Artifact manifest: version and path -> hash only), so it does not depend on time or commit.
  `manifestSha256` (SHA-256 of `MANIFEST.json` bytes) stays in the Lock for alpha.1 readers; it is not the Pin.
- `schemaVersion` 1 (alpha.1, legacy): the Pin is `manifestSha256`. Read in memory only; a write command
  upgrades it (AD-25); read-only commands never rewrite it.
"""
from __future__ import annotations

from collections.abc import Mapping
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from uxui_cli.kernel import SUPPORTED_API_RANGE, ConflictError, UxuiError, load_json, parse_json

from .artifact_manifest import DESCRIPTOR_NAME, artifact_manifest_from_legacy, runtime_digest
from .installed_runtime import descriptor_sha256, verify_installed_runtime_integrity

# `schemaVersion` of the Lock this CLI writes, and of the alpha.1 Lock it still reads.
LOCK_SCHEMA_VERSION = 2
LEGACY_LOCK_SCHEMA_VERSION = 1
# JSON Schema of the `schemaVersion` 2 Lock, shipped inside this package (AD-22: frameworkdata owns it).
LOCK_SCHEMA_NAME = "lock.schema.json"


def lock_schema() -> dict[str, Any]:
    text = resources.files(__package__).joinpath(LOCK_SCHEMA_NAME).read_text(encoding="utf-8")
    schema: dict[str, Any] = parse_json(text)
    return schema


def lock_errors(obj: Any) -> list[str]:
    """Schema errors of a `schemaVersion` 2 Lock (empty = valid)."""
    validator = Draft202012Validator(lock_schema())
    errors = sorted(validator.iter_errors(obj), key=lambda e: [str(p) for p in e.path])
    return [f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors]


def validate_lock(obj: Any) -> dict[str, Any]:
    errors = lock_errors(obj)
    if errors:
        # A Lock this CLI built that fails its own schema is a defect of the CLI (exit 5), never written.
        raise UxuiError("Lock does not match its schema: " + "; ".join(errors))
    out: dict[str, Any] = obj
    return out


def require_lock_object(obj: Any, name: str) -> dict[str, Any]:
    """`obj`, the parsed Lock, when it is a JSON object; else `PIN_MISMATCH` (it pins no Runtime)."""
    if not isinstance(obj, dict):
        raise ConflictError(f"{name} is not a JSON object", reason_code="PIN_MISMATCH", paths=[name])
    return obj


def lock_api_problem(lock: Mapping[str, Any]) -> str | None:
    """Why the Lock's `runtimeApiVersion` does not fit this CLI (`API_INCOMPATIBLE`); None when it does. The one check
    of `context` and `doctor`: a value that is not a whole number never fits."""
    value = lock.get("runtimeApiVersion")
    low, high = SUPPORTED_API_RANGE
    if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
        return None
    return f"Lock runtimeApiVersion={value!r} outside supported range {SUPPORTED_API_RANGE}"


def lock_schema_version(lock: Mapping[str, Any]) -> int:
    """`schemaVersion` of a Lock read from disk; a Lock without one is the alpha.1 format."""
    v = lock.get("schemaVersion", LEGACY_LOCK_SCHEMA_VERSION)
    return v if isinstance(v, int) else LEGACY_LOCK_SCHEMA_VERSION


def is_legacy_lock(lock: Mapping[str, Any]) -> bool:
    return lock_schema_version(lock) < LOCK_SCHEMA_VERSION


def lock_pin(lock: Mapping[str, Any]) -> str | None:
    """The Pin of either format: `runtimeDigest` (v2) or `manifestSha256` (alpha.1)."""
    pin = lock.get("manifestSha256") if is_legacy_lock(lock) else lock.get("runtimeDigest")
    return pin if isinstance(pin, str) else None


def descriptor_runtime_digest(descriptor: Mapping[str, Any]) -> str:
    """AD-20 Runtime digest of a tree from its `MANIFEST.json` content (`kind` and other keys left out)."""
    return runtime_digest(artifact_manifest_from_legacy(descriptor))


def installed_runtime_digest(runtime_dir: Path) -> str:
    """AD-20 Runtime digest of the tree at `runtime_dir`, from its `MANIFEST.json` (the tree check is separate)."""
    return descriptor_runtime_digest(load_json(runtime_dir / DESCRIPTOR_NAME))


def verify_locked_runtime(vendor_dir: Path, lock: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Check the installed Runtime against the Lock's Pin (either format), then every file of the tree."""
    if is_legacy_lock(lock):
        return verify_installed_runtime_integrity(vendor_dir, lock.get("manifestSha256"))
    m_path = vendor_dir / DESCRIPTOR_NAME
    if not vendor_dir.is_dir() or not m_path.is_file():
        return False, "Installed vendor/rulebook or MANIFEST.json missing"
    try:
        actual = installed_runtime_digest(vendor_dir)
    except UxuiError as e:
        return False, str(e)
    if actual != lock.get("runtimeDigest"):
        return False, f"Runtime digest mismatch: lock={lock.get('runtimeDigest')}, actual={actual}"
    return verify_installed_runtime_integrity(vendor_dir, None)


def pinned_descriptor_sha256(runtime_dir: Path, lock: Mapping[str, Any]) -> str | None:
    """`descriptor_sha256` of the tree's `MANIFEST.json` for the alpha.1 Pin of `lock` (None: missing, a symlink or
    unreadable)."""
    path = runtime_dir / DESCRIPTOR_NAME
    if path.is_symlink() or not path.is_file():
        return None
    try:
        return descriptor_sha256(path.read_bytes(), lock.get("manifestSha256"))
    except OSError:
        return None


def legacy_pin_holds(lock: Mapping[str, Any], descriptor_sha256: str | None) -> bool:
    """An alpha.1 Pin is accepted only when it equals the SHA-256 of the installed `MANIFEST.json` (Story 2.3;
    `pinned_descriptor_sha256`)."""
    return descriptor_sha256 is not None and lock.get("manifestSha256") == descriptor_sha256
