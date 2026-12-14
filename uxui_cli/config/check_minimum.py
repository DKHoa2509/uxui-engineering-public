"""The contrast threshold a repo sets per Check and App scope (Story 7.3a; FR-57; AD-5, AD-9).

`checks.<checkId>.minimum` (a `scopes[i].checks.<checkId>` entry wins for that App scope) only raises a contrast
threshold: the schema declares it `x-uxui-direction: min` with the default `CONTRAST_MINIMUM_FLOOR`, so a lower value is
`CONFIG_INVALID` at load (`param_direction`). Only the contrast Checks read it. Pure: the config is read in memory.
"""
from __future__ import annotations

from typing import Any, Mapping

from .defaults import CONTRAST_MINIMUM_FLOOR  # noqa: F401  (re-exported by the barrel)
from .scopes import app_scopes, declared_scopes

CHECKS_KEY = "checks"
MINIMUM_KEY = "minimum"


def _minimum(decl: Mapping[str, Any], check_id: str) -> float | None:
    checks = decl.get(CHECKS_KEY)
    entry = checks.get(check_id) if isinstance(checks, Mapping) else None
    value = entry.get(MINIMUM_KEY) if isinstance(entry, Mapping) else None
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def check_minimums(cfg: Mapping[str, Any], check_id: str) -> dict[str, float | None]:
    """App scope name -> `checks.<check_id>.minimum` (None: not set; every App scope present, in config order)."""
    declared = declared_scopes(cfg)
    root = _minimum(cfg, check_id)
    out: dict[str, float | None] = {}
    for scope in app_scopes(cfg):
        own = _minimum(declared[scope.index], check_id) if scope.index is not None else None
        out[scope.name] = own if own is not None else root
    return out
