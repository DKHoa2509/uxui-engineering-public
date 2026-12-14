"""`design.config.json` as the Framework reads it: alpha.1 forms converted in memory (Story 2.12; FR-8; AD-9, AD-25).

The config is the user's file (`seeded`): no write command changes it after `init` creates it. Schema 1, and the
alpha.1 fields `rulebookVersion`, `packageManifestSha256`, `packagePath`, are converted here, in memory only: the
three fields are read by nothing and dropped; version and Pin live in the Lock. Pure: no file is read or written.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from ..kernel import InvalidError, require
from .defaults import default_agent_integration
from .load import config_invalid, config_load_errors

CONFIG_INVALID = "CONFIG_INVALID"
# alpha.1 fields that pinned the Runtime in the config (AD-9): ignored after conversion; the Lock holds the Pin.
LEGACY_PIN_FIELDS = ("rulebookVersion", "packageManifestSha256", "packagePath")


def ensure_config_object(cfg: Any) -> dict[str, Any]:
    """The parsed config, or `CONFIG_INVALID` (exit 2) when it is not a JSON object (array, string, number, null)."""
    if not isinstance(cfg, dict):
        raise InvalidError(f"design.config.json must hold a JSON object, not {type(cfg).__name__}",
                           reason_code=CONFIG_INVALID)
    return cfg


def convert_config(cfg: Any, *, schemas: Mapping[int, dict[str, Any]] | None = None) -> tuple[dict[str, Any], list[str]]:
    """(the config in schema 2 form without the alpha.1 Pin fields, notes); the input is never changed.

    Schema 1 gains `schemaVersion: 2` and the default `agentIntegration` (Hosts `claude`, `codex`, `gemini`, as
    alpha.1). A config that fails the schema after conversion is `CONFIG_INVALID`.
    """
    src = ensure_config_object(cfg)
    sv = src.get("schemaVersion")
    require(sv in (1, 2), f"Cannot convert unsupported schemaVersion={sv!r}", reason_code=CONFIG_INVALID)
    converted = {k: deepcopy(v) for k, v in src.items() if k not in LEGACY_PIN_FIELDS}
    notes = [f"{k} ignored (alpha.1 field; the Lock holds version and Pin)" for k in LEGACY_PIN_FIELDS if k in src]
    if sv == 1:
        converted["schemaVersion"] = 2
        notes.insert(0, "schemaVersion 1 read as 2 in memory; design.config.json not changed")
    declared = converted.get("agentIntegration")
    if declared is None or isinstance(declared, dict):
        # A key the user left out takes its default (a schema 1 config may declare only `agentIntegration.hosts`).
        missing = sorted(set(default_agent_integration()) - set(declared or {}))
        if missing:
            notes.append("agentIntegration defaults used in memory for: " + ", ".join(missing))
        converted["agentIntegration"] = {**default_agent_integration(), **(declared or {})}
    # Story 5.1: schema, App scope and `paths` errors, with the JSON Pointers of the keys (`configPaths`).
    errs = config_load_errors(converted, schemas=schemas)
    if errs:
        raise config_invalid("Config schema v2 validation failed: ", errs)
    return converted, notes
