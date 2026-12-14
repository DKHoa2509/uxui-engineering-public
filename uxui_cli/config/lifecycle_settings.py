"""`lifecycle` settings of `design.config.json` (Story 2.9, AD-9, FR-6): how many Backup slots `update` keeps.

The key is declared in the v2 config schema (`properties.lifecycle`); the value is checked against that subschema
for every config (v1 too), so the schema stays the one source of the rule.
"""
from __future__ import annotations

from typing import Any, Mapping

from jsonschema import Draft202012Validator

from ..kernel import InvalidError
from .defaults import DEFAULT_BACKUP_RETENTION  # 2, alpha.1 decision D-09 (PRD FR-6); one defaults module (AD-9)
from .schema import load_schema

LIFECYCLE_KEY = "lifecycle"
RETENTION_KEY = "backupRetention"
# Schema version that declares the `lifecycle` key.
_LIFECYCLE_SCHEMA_VERSION = 2


def backup_retention(cfg: Mapping[str, Any] | None, *, schemas: Mapping[int, dict[str, Any]] | None = None) -> int:
    """`lifecycle.backupRetention` of `cfg` (integer >= 1), else the default; a bad value is `CONFIG_INVALID`."""
    if not cfg or LIFECYCLE_KEY not in cfg:
        return DEFAULT_BACKUP_RETENTION
    schema = schemas[_LIFECYCLE_SCHEMA_VERSION] if schemas is not None else load_schema(_LIFECYCLE_SCHEMA_VERSION)
    sub = schema["properties"][LIFECYCLE_KEY]
    errors = sorted(Draft202012Validator(sub).iter_errors(cfg[LIFECYCLE_KEY]), key=lambda e: list(map(str, e.path)))
    if errors:
        detail = "; ".join(f"{'/'.join([LIFECYCLE_KEY, *map(str, e.path)])}: {e.message}" for e in errors)
        raise InvalidError("Config schema: " + detail, reason_code="CONFIG_INVALID")
    return int(cfg[LIFECYCLE_KEY].get(RETENTION_KEY, DEFAULT_BACKUP_RETENTION))
