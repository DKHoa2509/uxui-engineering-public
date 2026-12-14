"""Load-time checks of `design.config.json` every command applies (Story 5.1; FR-53; AD-9, AD-22).

`check_config` stops any command with `CONFIG_INVALID` (status `ERROR`, exit 2) and the Envelope field
`configPaths` (JSON Pointers of the keys in error) on: a config that is not a JSON object, a schema error, two App
scopes with the same name or the same `sourceRoots` element, and an alpha.1 `*Ref` name declared with another value
than its `paths` key, and (Story 5.5) a Check or Source adapter parameter looser than its Framework default
(`param_direction`). `INVALID_INPUT` stays for CLI arguments. Pure: no file is read or written.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from ..kernel import InvalidError
from .param_direction import looser_parameter_errors
from .paths_settings import path_conflicts
from .schema import config_errors, json_pointer, load_schema
from .scopes import SCOPES_KEY, declared_scopes, normalize_root

CONFIG_INVALID = "CONFIG_INVALID"
CONFIG_PATHS_FIELD = "configPaths"
SCHEMA_PREFIX = "Config schema: "


def scope_errors(cfg: Mapping[str, Any]) -> list[tuple[list[str], str]]:
    """Two App scopes with one name, or one `sourceRoots` element in two App scopes (AD-9: one scope per file)."""
    out: list[tuple[list[str], str]] = []
    names: dict[str, int] = {}
    roots: dict[str, tuple[int, int]] = {}
    for i, decl in enumerate(declared_scopes(cfg)):
        name = str(decl.get("name"))
        if name in names:
            out.append(([json_pointer([SCOPES_KEY, names[name], "name"]), json_pointer([SCOPES_KEY, i, "name"])],
                        f"{SCOPES_KEY}/{i}/name: App scope name {name!r} is declared twice"))
        names.setdefault(name, i)
        for j, root in enumerate(decl.get("sourceRoots", ())):
            key = normalize_root(str(root))
            first = roots.get(key)
            if first is not None and first[0] != i:
                out.append(([json_pointer([SCOPES_KEY, first[0], "sourceRoots", first[1]]),
                             json_pointer([SCOPES_KEY, i, "sourceRoots", j])],
                            f"{SCOPES_KEY}/{i}/sourceRoots/{j}: source root {key!r} is in two App scopes"))
            roots.setdefault(key, (i, j))
    return out


def config_invalid(prefix: str, errors: Sequence[tuple[list[str], str]]) -> InvalidError:
    """The `CONFIG_INVALID` error naming every key in error (`configPaths`, sorted, unique), to raise."""
    pointers = sorted({p for ptrs, _ in errors for p in ptrs})
    return InvalidError(prefix + "; ".join(message for _, message in errors), reason_code=CONFIG_INVALID,
                       fields={CONFIG_PATHS_FIELD: pointers})


def config_load_errors(cfg: Any, *, schemas: Mapping[int, dict[str, Any]] | None = None) -> list[tuple[list[str], str]]:
    """Schema errors, then (on a schema-valid config) App scope and `paths` errors."""
    errors = config_errors(cfg, schemas=schemas)
    if errors:
        return errors
    sv = cfg["schemaVersion"]  # schema-valid, so an object with a supported version
    schema = schemas[sv] if schemas is not None else load_schema(sv)
    # Story 5.5 (AD-9): a Check/adapter parameter looser than its Framework default.
    return [*scope_errors(cfg), *path_conflicts(cfg), *looser_parameter_errors(cfg, schema)]


def check_config(cfg: Any, *, schemas: Mapping[int, dict[str, Any]] | None = None,
                 prefix: str = SCHEMA_PREFIX) -> dict[str, Any]:
    """`cfg` when it loads, else `CONFIG_INVALID` (see the module text)."""
    errors = config_load_errors(cfg, schemas=schemas)
    if errors or not isinstance(cfg, dict):  # config_errors reports a non-object, so both hold together
        raise config_invalid(prefix, errors)
    return cfg
