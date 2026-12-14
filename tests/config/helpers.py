"""Shared fixtures of the Story 5.1 config tests: the alpha.1 `init` config and schema walking."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

FIXTURES = Path(__file__).resolve().parent / "fixtures"
# The config alpha.1 `uxui init` wrote (a1e18fb `uxui_cli/migration.py:build_default_config`, keys sorted).
ALPHA1_INIT = FIXTURES / "alpha1-init.design.config.json"
KIND, WHY, DIRECTION = "x-uxui-kind", "x-uxui-why", "x-uxui-direction"
KINDS = frozenset({"scope", "gap", "parameter", "operational"})


def alpha1_config() -> dict[str, Any]:
    cfg: dict[str, Any] = json.loads(ALPHA1_INIT.read_text(encoding="utf-8"))
    return cfg


def schema_keys(node: dict[str, Any], prefix: str = "") -> Iterator[tuple[str, dict[str, Any], bool]]:
    """(key path, subschema, required in its object) of every key of the schema; `{"not": {}}` keys are refused."""
    required = set(node.get("required", ()))
    for name, sub in node.get("properties", {}).items():
        if sub.get("not") == {}:
            continue
        path = f"{prefix}{name}"
        yield path, sub, name in required
        yield from _children(sub, path)
    for sub in node.get("patternProperties", {}).values():
        path = f"{prefix}*"
        yield path, sub, False
        yield from _children(sub, path)


def _children(sub: dict[str, Any], path: str) -> Iterator[tuple[str, dict[str, Any], bool]]:
    if isinstance(sub.get("items"), dict) and ("properties" in sub["items"]):
        yield from schema_keys(sub["items"], f"{path}[].")
    if "properties" in sub or "patternProperties" in sub:
        yield from schema_keys(sub, f"{path}.")
