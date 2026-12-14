"""Backup slot descriptor `meta.json` (AD-22, Story 2.9; FR-6, LC-15): format, JSON Schema, reading.

Owned by `lifecycle` (`backup-slot.schema.json`). `schemaVersion` 2 is what `update` writes; a descriptor without
`schemaVersion` is the alpha.1 form and stays readable (Story 2.3 rolls back to slots alpha.1 kept). `version` is the
slot's identity: `rollback --to` and the one-slot-per-version rule compare it, never the directory name.
"""
from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from ..kernel import UxuiError, parse_json

DESCRIPTOR_SCHEMA_VERSION = 2
DESCRIPTOR_SCHEMA_NAME = "backup-slot.schema.json"
SLOT_META = "meta.json"


def descriptor_schema() -> dict[str, Any]:
    schema: dict[str, Any] = parse_json(
        resources.files(__package__).joinpath(DESCRIPTOR_SCHEMA_NAME).read_text(encoding="utf-8"))
    return schema


def descriptor_errors(obj: Any) -> list[str]:
    """Schema errors of a slot descriptor (empty = valid, either form)."""
    errors = sorted(Draft202012Validator(descriptor_schema()).iter_errors(obj), key=lambda e: [str(x) for x in e.path])
    return [f"{'/'.join(str(x) for x in e.path) or '<root>'}: {e.message}" for e in errors]


def new_descriptor(version: str, config_sha256: str | None, saved_at: str) -> dict[str, Any]:
    return {"schemaVersion": DESCRIPTOR_SCHEMA_VERSION, "version": version, "configSha256AtBackup": config_sha256,
            "savedAt": saved_at}


def read_descriptor(slot_dir: Path) -> Any:
    """The parsed `meta.json` of `slot_dir`, or None when it is missing, not a regular file or not JSON."""
    path = slot_dir / SLOT_META
    if path.is_symlink() or not path.is_file():
        return None
    try:
        return parse_json(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, UxuiError):
        return None


def descriptor_version(descriptor: Any) -> str | None:
    """The `version` a descriptor names (read before its schema check, so a damaged slot can still be named)."""
    if isinstance(descriptor, dict) and isinstance(descriptor.get("version"), str):
        return str(descriptor["version"])
    return None
