"""Typed requests of the `context` service functions (AD-23, Story 4.1a).

Every default of a `status`, `doctor`, `context` or `rules` parameter lives here, never in `cli` or `mcp`.
The values are the alpha.1 CLI defaults (`uxui_cli/main.py` before Story 4.1a).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, ClassVar, TypeVar

from ..config import PROJECT_CONFIG_FILE
from ..kernel import TRANSPORT_CLI_ONLY_FLAGS, request_arg

# Rule levels of the Rule index; `uxui rules --level` accepts exactly these.
RULE_LEVELS: tuple[str, ...] = ("MUST", "SHOULD", "MAY")
# FR-14 [ASSUMPTION: 50 per page] (Story 4.4, MV-08): most Rules one `rules` result holds; the rest come page by
# page through `nextCursor`. 50 full Rules stay far below what one MCP text result can carry; not a config key.
RULES_PAGE_SIZE = 50
# A project argument left out means the current directory (alpha.1 `--project` default).
DEFAULT_PROJECT = Path(".")
# Story 4.3: the CLI flag is `--project`, the MCP argument `projectPath` (alpha.1 names).
PROJECT_ARG = request_arg(mcp_name="projectPath")


@dataclass(frozen=True)
class StatusRequest:
    CLI_ONLY_FLAGS: ClassVar[Mapping[str, str]] = TRANSPORT_CLI_ONLY_FLAGS
    project: Path = field(default=DEFAULT_PROJECT, metadata=PROJECT_ARG)


@dataclass(frozen=True)
class DoctorRequest:
    CLI_ONLY_FLAGS: ClassVar[Mapping[str, str]] = TRANSPORT_CLI_ONLY_FLAGS
    project: Path = field(default=DEFAULT_PROJECT, metadata=PROJECT_ARG)
    # Story 5.8 (FR-24): `--config`, the config the App scope / Source adapter / Host findings read (absolute, or
    # relative to the project root), as `verify --config` (Story 5.7). MCP reads the project's default config file.
    config_rel: str = field(default=PROJECT_CONFIG_FILE, metadata=request_arg(
        cli_flag="--config", cli_only="MCP reads only the project's default config file"))


@dataclass(frozen=True)
class ContextRequest:
    CLI_ONLY_FLAGS: ClassVar[Mapping[str, str]] = TRANSPORT_CLI_ONLY_FLAGS
    project: Path = field(default=DEFAULT_PROJECT, metadata=PROJECT_ARG)
    task: str | None = None
    # Story 5.4 (FR-53; AD-9, AD-23): `--app-scope` / `appScope`: the Rules of that App scope (its detected Profiles,
    # its declared `profiles` and Profile `all`); None keeps the alpha.1 Rule set (root `profiles`).
    app_scope: str | None = None
    # alpha.1 `uxui context` stops on a Pin or API mismatch. Since Story 4.1b MCP `uxui_context` uses this
    # default too (alpha.1 MCP passed False and listed the mismatch under `gaps`): CLI and MCP share one default.
    strict_pin: bool = field(default=True, metadata=request_arg(
        internal="fixed: `uxui context` has no flag for it and MCP uses the same default (Story 4.1b)"))
    # Story 9.4 (FR-27): False = each Rule entry without its free-text fields (title kept), shared text once in
    # `rulesCommon`; True = the alpha.1 Rule entries. `uxui context --full`, MCP `full`.
    full: bool = False


@dataclass(frozen=True)
class RulesRequest:
    CLI_ONLY_FLAGS: ClassVar[Mapping[str, str]] = TRANSPORT_CLI_ONLY_FLAGS
    project: Path = field(default=DEFAULT_PROJECT, metadata=PROJECT_ARG)
    profile: str | None = None
    task: str | None = None
    level: str | None = field(default=None, metadata=request_arg(choices=RULE_LEVELS))
    rule_id: str | None = field(default=None, metadata=request_arg(cli_flag="--id"))  # alpha.1 `uxui rules --id`
    cursor: str | None = None  # `nextCursor` of the previous page (Story 4.4); left out = first page
    page_size: int = field(default=RULES_PAGE_SIZE, metadata=request_arg(
        internal="fixed: Rules per page; neither `uxui rules` nor `uxui_rules` takes it (Story 4.4)"))


R = TypeVar("R")


def request_from(cls: type[R], values: Mapping[str, Any]) -> R:
    """`cls` (a request dataclass) built from the entries of `values` named like its fields; a missing entry
    keeps the field default.

    `cli` passes its parsed options (`vars(args)`, service options parsed with `argparse.SUPPRESS`). Since
    Story 4.1b it builds the `verify` and `hosts` requests with it too.
    """
    return cls(**{f.name: values[f.name] for f in fields(cls) if f.name in values})
