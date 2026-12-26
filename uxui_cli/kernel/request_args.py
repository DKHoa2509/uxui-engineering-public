"""Argument metadata of the typed service requests (AD-23, Story 4.3).

A request type is the one place that names its parameters for both front ends: each field's MCP argument
(camelCase of the field) and CLI flag (`--` + kebab-case of the field), unless the field declares an alpha.1
alias; the values it accepts; and the fields or flags only one side has, each with its reason. `mcp` builds
each tool's `inputSchema` from these declarations; tests check the CLI flags against them.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import Field, dataclass
from types import MappingProxyType
from typing import Any

ARG_METADATA_KEY = "uxui.requestArg"  # key of `dataclasses.field(metadata=...)`

# CLI flags of every command that no MCP argument mirrors; request types with a CLI command declare them as
# `CLI_ONLY_FLAGS`. A flag listed here that a command does not have yet is simply never looked up.
TRANSPORT_CLI_ONLY_FLAGS: Mapping[str, str] = MappingProxyType({
    "--json": "MCP always returns the Envelope as JSON",
    "--format": "MCP always returns JSON; `part` of uxui_verify says how much of the Envelope",
    "--verbose": "global flag: diagnostics go to stderr, never into a result",
})


@dataclass(frozen=True)
class RequestArg:
    mcp_name: str | None = None  # MCP argument when not the camelCase of the field (alpha.1 `projectPath`)
    cli_flag: str | None = None  # CLI flag when not `--` + kebab-case of the field (alpha.1 `--id`, `--package`)
    choices: tuple[str, ...] | None = None  # accepted values: CLI `choices`, MCP `enum`
    required: bool = False  # MCP `required`; only tools without a CLI command have such a field
    cli_only: str | None = None  # reason the CLI flag of this field has no MCP argument
    internal: str | None = None  # reason this field is neither a CLI flag nor an MCP argument


def request_arg(**declared: Any) -> dict[str, RequestArg]:
    """`metadata=` value for `dataclasses.field` declaring a `RequestArg`."""
    return {ARG_METADATA_KEY: RequestArg(**declared)}


def arg_of(f: Field[Any]) -> RequestArg:
    """The `RequestArg` a request field declares (all defaults when it declares none)."""
    meta = f.metadata.get(ARG_METADATA_KEY)
    return meta if isinstance(meta, RequestArg) else RequestArg()


def mcp_arg_name(f: Field[Any]) -> str:
    """MCP argument of a request field: the declared alias, else camelCase (`rule_id` → `ruleId`)."""
    alias = arg_of(f).mcp_name
    if alias is not None:
        return alias
    head, *rest = f.name.split("_")
    return head + "".join(w.capitalize() for w in rest)


def cli_flag_name(f: Field[Any]) -> str:
    """CLI flag of a request field: the declared alias, else `--` + kebab-case (`package_mode` → `--package-mode`)."""
    alias = arg_of(f).cli_flag
    return alias if alias is not None else "--" + f.name.replace("_", "-")


def is_mcp_arg(f: Field[Any]) -> bool:
    """Whether the field is published as an MCP argument (not `cli_only`, not `internal`)."""
    meta = arg_of(f)
    return meta.cli_only is None and meta.internal is None
