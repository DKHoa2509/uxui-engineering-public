"""Checks a repo disables by config, per App scope (Story 5.5; FR-54; AD-5, AD-9).

`checks.<checkId>` with `enabled: false` disables one Check; the schema requires its `reason` and `replacedBy` (the
existing gate of the repo that replaces it), so a declaration without them is `CONFIG_INVALID` at load. A disabled
Check is always the conformance gap `CHECKS_DISABLED`: the value is accepted, never a way to `PASS`.

`scopes[i].checks.<checkId>` wins over the root `checks.<checkId>` for that App scope (Story 5.1: a key declared in
`scopes[i]` wins over the root key of the same name; here the key is one Check's settings). A config without
`scopes` has one implicit App scope reading the root `checks`. Pure: the config is read in memory only.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from .defaults import DEFAULT_STRUCTURAL_VALUES, RAW_LENGTH_CHECK_KEY
from .scopes import app_scopes, declared_scopes

CHECKS_KEY = "checks"
ENABLED_KEY = "enabled"
REASON_KEY = "reason"
REPLACED_BY_KEY = "replacedBy"
STRUCTURAL_VALUES_KEY = "structuralValues"


@dataclass(frozen=True)
class DisabledCheck:
    check_id: str
    reason: str  # the repo's reason (Envelope `checksDisabled[].detail`)
    replaced_by: str  # the gate that replaces the Check (Envelope `checksDisabled[].replacedBy`)


def _settings(decl: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    value = decl.get(CHECKS_KEY) or {}
    return {str(k): v for k, v in value.items() if isinstance(v, Mapping)} if isinstance(value, Mapping) else {}


def disabled_checks(cfg: Mapping[str, Any]) -> dict[str, tuple[DisabledCheck, ...]]:
    """App scope name -> the Checks disabled there, sorted by Check ID (every App scope present, in config order)."""
    root = _settings(cfg)
    declared = declared_scopes(cfg)
    out: dict[str, tuple[DisabledCheck, ...]] = {}
    for scope in app_scopes(cfg):
        merged = {**root, **(_settings(declared[scope.index]) if scope.index is not None else {})}
        out[scope.name] = tuple(
            DisabledCheck(check_id, str(s.get(REASON_KEY, "")), str(s.get(REPLACED_BY_KEY, "")))
            for check_id, s in sorted(merged.items()) if s.get(ENABLED_KEY) is False)
    return out


def structural_values(cfg: Mapping[str, Any]) -> dict[str, tuple[str, ...]]:
    """Story 6.9 (FR-25; audit CT-20): App scope name -> the structural lengths raw-length Issues never name
    (`checks.raw-length-value.structuralValues`, `scopes[i]` wins over the root; default `DEFAULT_STRUCTURAL_VALUES`).
    The schema direction `subset` already refused a value outside the default at load."""
    root = _settings(cfg).get(RAW_LENGTH_CHECK_KEY, {})
    declared = declared_scopes(cfg)
    out: dict[str, tuple[str, ...]] = {}
    for scope in app_scopes(cfg):
        own = _settings(declared[scope.index]).get(RAW_LENGTH_CHECK_KEY, {}) if scope.index is not None else {}
        values = own.get(STRUCTURAL_VALUES_KEY, root.get(STRUCTURAL_VALUES_KEY, DEFAULT_STRUCTURAL_VALUES))
        out[scope.name] = tuple(str(v) for v in values)
    return out
