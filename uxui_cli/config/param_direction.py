"""Check and Source adapter parameters take only values stricter than or equal to the Framework default (Story 5.5;
FR-54; AD-5, AD-9).

Every parameter of the schema (`x-uxui-kind: parameter`) declares `x-uxui-direction`: `min` (a larger value is
stricter), `max` (a smaller value is stricter), `subset` (the list may only drop items), `superset` (the list is
unioned with the default, so no value is looser). The Framework default (`defaults.CONFIG_KEY_DEFAULTS`, by schema key
path) is the floor or the ceiling. A looser value is a load error (`CONFIG_INVALID`) naming the JSON Pointer of the
key and the default. The rule is the same for the root, for `scopes[i]` (a key of an App scope is compared with the
default of the root key of the same name when it has none of its own) and for a file passed with `--config` (every
config goes through `load.check_config`). Pure.
"""
from __future__ import annotations

import re
from typing import Any, Iterator, Mapping

from .defaults import CONFIG_KEY_DEFAULTS
from .schema import json_pointer

DIRECTION_KEY = "x-uxui-direction"
MIN, MAX, SUBSET, SUPERSET = "min", "max", "subset", "superset"
SCOPE_ITEM_PREFIX = "scopes[]."


def _sub_schema(node: Mapping[str, Any], key: str) -> tuple[Mapping[str, Any] | None, str]:
    props = node.get("properties") or {}
    if key in props:
        return props[key], key
    for pattern, sub in (node.get("patternProperties") or {}).items():
        if re.search(pattern, key):
            return sub, "*"
    return None, key


def _parameters(node: Mapping[str, Any], value: Any, path: str,
                parts: list[Any]) -> Iterator[tuple[str, list[Any], str, Any]]:
    """(schema key path, JSON Pointer parts, direction, value) of every parameter value declared in `value`."""
    if DIRECTION_KEY in node:
        yield path, parts, str(node[DIRECTION_KEY]), value
        return
    if isinstance(value, Mapping):
        for key, child in value.items():
            sub, name = _sub_schema(node, str(key))
            if sub is not None:
                yield from _parameters(sub, child, f"{path}.{name}" if path else name, [*parts, key])
    elif isinstance(value, list) and isinstance(node.get("items"), Mapping):
        for i, child in enumerate(value):
            yield from _parameters(node["items"], child, f"{path}[]", [*parts, i])


def _default(path: str, defaults: Mapping[str, Any]) -> Any:
    if path in defaults:
        return defaults[path]
    if path.startswith(SCOPE_ITEM_PREFIX):
        return defaults.get(path[len(SCOPE_ITEM_PREFIX):])
    return None


def _looser(direction: str, value: Any, default: Any) -> bool:
    if direction == MIN:
        return bool(value < default)
    if direction == MAX:
        return bool(value > default)
    if direction == SUBSET:
        return bool(set(value) - set(default))
    return False  # SUPERSET: unioned with the default, never looser


def looser_parameter_errors(cfg: Mapping[str, Any], schema: Mapping[str, Any], *,
                            defaults: Mapping[str, Any] = CONFIG_KEY_DEFAULTS) -> list[tuple[list[str], str]]:
    """Load errors of a schema-valid `cfg`: every parameter value looser than its Framework default."""
    errors: list[tuple[list[str], str]] = []
    for path, parts, direction, value in _parameters(schema, cfg, "", []):
        default = _default(path, defaults)
        if default is None or value is None or not _looser(direction, value, default):
            continue
        slashed = "/".join(map(str, parts))
        # Story 6.9: a `subset` list names the values it adds (e.g. `13px` added to the structural values).
        extra = f"; not in the default: {sorted(set(value) - set(default))!r}" if direction == SUBSET else ""
        errors.append(([json_pointer(parts)], f"{slashed}: {value!r} is looser than the Framework default "
                                              f"{default!r} ({DIRECTION_KEY} {direction}: only stricter values{extra})"))
    return errors
