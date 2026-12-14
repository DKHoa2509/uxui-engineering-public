"""`adapterOptions` of `design.config.json` (Story 6.4; FR-22; AD-9): the class-merge functions the JSX adapter reads.

The set in force is the union of the Framework defaults (`DEFAULT_CLASS_MERGE_FUNCTIONS`: `cn`, `cva`, `clsx`,
`twMerge`) with `adapterOptions.jsx.classMergeFunctions` (schema direction `superset`): a config can add a function
(`tw`, `tw.merge`), never remove a default, so `[]` or `["tw"]` still reads `cn()` and `cva()`. The value is checked
against the v2 schema's own subschema; a bad one is `CONFIG_INVALID`.
"""
from __future__ import annotations

from typing import Any, Mapping

from jsonschema import Draft202012Validator

from ..kernel import InvalidError
from .defaults import DEFAULT_CLASS_MERGE_FUNCTIONS
from .schema import load_schema

ADAPTER_OPTIONS_KEY = "adapterOptions"
JSX_OPTIONS_KEY = "jsx"
CLASS_MERGE_FUNCTIONS_KEY = "classMergeFunctions"
# Schema version that declares `adapterOptions`.
_ADAPTER_OPTIONS_SCHEMA_VERSION = 2


def class_merge_functions(cfg: Mapping[str, Any], *,
                          schemas: Mapping[int, dict[str, Any]] | None = None) -> tuple[str, ...]:
    """The class-merge functions in force: the defaults, then each declared name not among them (config order)."""
    options = cfg.get(ADAPTER_OPTIONS_KEY)
    if options is None:
        return DEFAULT_CLASS_MERGE_FUNCTIONS
    schema = schemas[_ADAPTER_OPTIONS_SCHEMA_VERSION] if schemas is not None else load_schema(
        _ADAPTER_OPTIONS_SCHEMA_VERSION)
    errors = sorted(Draft202012Validator(schema["properties"][ADAPTER_OPTIONS_KEY]).iter_errors(options),
                    key=lambda e: list(map(str, e.path)))
    if errors:
        detail = "; ".join(f"{'/'.join([ADAPTER_OPTIONS_KEY, *map(str, e.path)])}: {e.message}" for e in errors)
        raise InvalidError("Config schema: " + detail, reason_code="CONFIG_INVALID")
    declared = options.get(JSX_OPTIONS_KEY, {}).get(CLASS_MERGE_FUNCTIONS_KEY, [])
    return (*DEFAULT_CLASS_MERGE_FUNCTIONS, *(n for n in declared if n not in DEFAULT_CLASS_MERGE_FUNCTIONS))
