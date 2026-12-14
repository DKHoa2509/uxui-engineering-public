"""`verify` settings of `design.config.json` (Story 3.4a, AD-9, AD-24): the verify timeout; Story 3.5: the git timeout.

The key is declared in the v2 config schema (`properties.verify`); the value is checked against that
subschema for every config (v1 too), so the schema stays the one source of the rule.
"""
from __future__ import annotations

from typing import Any, Mapping

from jsonschema import Draft202012Validator

from ..kernel import InvalidError
from .defaults import DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, DEFAULT_VERIFY_TIMEOUT_SECONDS, default_verify_workers
from .schema import load_schema

# Defaults live in the one defaults module (AD-9): 90 s per run (audit MV-15), 15 s per git call (Story 3.5).
VERIFY_KEY = "verify"
TIMEOUT_KEY = "timeoutSeconds"
GIT_TIMEOUT_KEY = "gitTimeoutSeconds"
WORKERS_KEY = "workers"  # Story 5.1 (AD-24): processes of the Source adapters; default the CPU cores
# Schema version that declares the `verify` key.
_VERIFY_SCHEMA_VERSION = 2


def verify_timeout_seconds(cfg: Mapping[str, Any], *, schemas: Mapping[int, dict[str, Any]] | None = None) -> int:
    """`verify.timeoutSeconds` of `cfg` (integer >= 1), else the default; a bad value is `CONFIG_INVALID`."""
    return _setting(cfg, TIMEOUT_KEY, DEFAULT_VERIFY_TIMEOUT_SECONDS, schemas)


def verify_git_timeout_seconds(cfg: Mapping[str, Any], *, schemas: Mapping[int, dict[str, Any]] | None = None) -> int:
    """`verify.gitTimeoutSeconds` of `cfg` (integer >= 1), else the default; a bad value is `CONFIG_INVALID`."""
    return _setting(cfg, GIT_TIMEOUT_KEY, DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, schemas)


def verify_workers(cfg: Mapping[str, Any], *, schemas: Mapping[int, dict[str, Any]] | None = None) -> int:
    """`verify.workers` of `cfg` (integer >= 1), else the number of CPU cores; a bad value is `CONFIG_INVALID`."""
    return _setting(cfg, WORKERS_KEY, default_verify_workers(), schemas)


def _setting(cfg: Mapping[str, Any], key: str, default: int, schemas: Mapping[int, dict[str, Any]] | None) -> int:
    if VERIFY_KEY not in cfg:
        return default
    schema = schemas[_VERIFY_SCHEMA_VERSION] if schemas is not None else load_schema(_VERIFY_SCHEMA_VERSION)
    sub = schema["properties"][VERIFY_KEY]
    errors = sorted(Draft202012Validator(sub).iter_errors(cfg[VERIFY_KEY]), key=lambda e: list(map(str, e.path)))
    if errors:
        detail = "; ".join(f"{'/'.join([VERIFY_KEY, *map(str, e.path)])}: {e.message}" for e in errors)
        raise InvalidError("Config schema: " + detail, reason_code="CONFIG_INVALID")
    return int(cfg[VERIFY_KEY].get(key, default))
