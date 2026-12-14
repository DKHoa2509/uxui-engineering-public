"""`paths` of `design.config.json` (Story 5.1; FR-53; AD-9): where the seeded files and the Baseline live.

`paths.<key>` wins; else the alpha.1 name (`performanceBudgetRef`, `supportMatrixRef`, `exceptionRegisterRef`); else
`<paths.root>/<default name>` from the defaults module. Declaring an alpha.1 name and its `paths` key with different
values is `CONFIG_INVALID` (`path_conflicts`). Pure: no file is read.
"""
from __future__ import annotations

from typing import Any, Mapping

from .defaults import DEFAULT_PATHS_ROOT, DEFAULT_SEEDED_NAMES, LEGACY_PATH_KEYS
from .schema import json_pointer
from .scopes import normalize_root

PATHS_KEY = "paths"
ROOT_KEY = "root"
_LEGACY_BY_KEY = {key: legacy for legacy, key in LEGACY_PATH_KEYS.items()}


def _declared(cfg: Mapping[str, Any]) -> Mapping[str, Any]:
    value = cfg.get(PATHS_KEY)
    return value if isinstance(value, Mapping) else {}


def config_path(cfg: Mapping[str, Any], key: str) -> str:
    """Project-relative path of the seeded file or Baseline `key` (`exceptions`, `baseline`, `tokenBridge`, ...)."""
    if key not in DEFAULT_SEEDED_NAMES:
        raise KeyError(f"unknown paths key {key!r}")
    declared = _declared(cfg)
    if key in declared:
        return str(declared[key])
    legacy = _LEGACY_BY_KEY.get(key)
    if legacy is not None and legacy in cfg:
        return str(cfg[legacy])
    root = normalize_root(str(declared.get(ROOT_KEY, DEFAULT_PATHS_ROOT)))
    name = DEFAULT_SEEDED_NAMES[key]
    return name if root == normalize_root(DEFAULT_PATHS_ROOT) else f"{root}/{name}"


def config_paths(cfg: Mapping[str, Any]) -> dict[str, str]:
    """Every `paths` key but `root`, resolved by `config_path`."""
    return {key: config_path(cfg, key) for key in DEFAULT_SEEDED_NAMES}


def path_conflicts(cfg: Mapping[str, Any]) -> list[tuple[list[str], str]]:
    """(JSON Pointers of both keys, message) for each alpha.1 name declared with another value than its `paths` key."""
    declared = _declared(cfg)
    out: list[tuple[list[str], str]] = []
    for legacy, key in LEGACY_PATH_KEYS.items():
        if legacy in cfg and key in declared and normalize_root(str(cfg[legacy])) != normalize_root(str(declared[key])):
            pointers = [json_pointer([legacy]), json_pointer([PATHS_KEY, key])]
            out.append((pointers, f"{legacy} ({cfg[legacy]!r}) and {PATHS_KEY}/{key} ({declared[key]!r}) name the "
                                  f"same file with different values; keep one"))
    return out
