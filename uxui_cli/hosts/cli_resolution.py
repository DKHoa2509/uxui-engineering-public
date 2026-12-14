"""Story 8.6 (FR-28; AD-2, AD-16): the one declaration of how an agent finds the `uxui` CLI, and the Host MCP configs.

`CLI_RESOLUTION_ORDER` is read by the Claude Code launcher generator (`launcher_render.py`), by `doctor` (`context`)
and by later stories (the Managed block, Story 8.7). Everything here is pure: the caller passes the environment and
the home directory, and checks the file system itself.
"""
from __future__ import annotations

import json
import ntpath
import posixpath
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

UXUI_BIN_ENV = "UXUI_BIN"
PATH_ENV = "PATH"
CLI_COMMAND = "uxui"
# `uv tool install` and `pipx install` put console scripts in `~/.local/bin` (docs.astral.sh/uv/concepts/tools,
# pipx.pypa.io/stable/installation); on Windows `%USERPROFILE%\.local\bin`.
USER_BIN_PARTS = (".local", "bin")
WINDOWS_CLI_FILE = "uxui.exe"
# Names a PATH lookup tries on Windows, in default PATHEXT order (.EXE before .BAT before .CMD).
WINDOWS_PATH_NAMES = ("uxui.exe", "uxui.bat", "uxui.cmd")
# An empty PATH entry means the current directory (POSIX); it is kept so the location check can refuse it.
EMPTY_PATH_ENTRY = "."

STEP_ENV = "env"
STEP_PATH = "path"
STEP_USER_BIN = "user-bin"


@dataclass(frozen=True)
class ResolutionStep:
    step: str
    description: str


# The resolution order, declared once (AC 1). The launcher's step functions are keyed by `step`.
CLI_RESOLUTION_ORDER: tuple[ResolutionStep, ...] = (
    ResolutionStep(STEP_ENV, f"the {UXUI_BIN_ENV} environment variable naming an executable file"),
    ResolutionStep(STEP_PATH, f"the `{CLI_COMMAND}` command on {PATH_ENV}"),
    ResolutionStep(STEP_USER_BIN, "~/.local/bin/uxui (uv tool / pipx; %USERPROFILE%\\.local\\bin\\uxui.exe on Windows)"),
)


def cli_resolution_text() -> str:
    """The order as one English sentence (launcher stderr, `doctor` message)."""
    return "; ".join(f"({i}) {s.description}" for i, s in enumerate(CLI_RESOLUTION_ORDER, 1))


@dataclass(frozen=True)
class CliCandidate:
    step: str
    path: str


def cli_candidates(env: Mapping[str, str], home: str, *, windows: bool) -> list[CliCandidate]:
    """Every path the order names, in order. Pure: nothing is checked on disk."""
    join = ntpath.join if windows else posixpath.join
    names = WINDOWS_PATH_NAMES if windows else (CLI_COMMAND,)
    by_step: dict[str, list[CliCandidate]] = {
        STEP_ENV: [CliCandidate(STEP_ENV, env[UXUI_BIN_ENV])] if env.get(UXUI_BIN_ENV) else [],
        STEP_PATH: [CliCandidate(STEP_PATH, join(d or EMPTY_PATH_ENTRY, n))
                    for d in env.get(PATH_ENV, "").split(";" if windows else ":") for n in names] if env.get(PATH_ENV) else [],
        STEP_USER_BIN: [CliCandidate(STEP_USER_BIN, join(home, *USER_BIN_PARTS, WINDOWS_CLI_FILE if windows else CLI_COMMAND))]
                       if home else [],
    }
    return [c for s in CLI_RESOLUTION_ORDER for c in by_step[s.step]]


@dataclass(frozen=True)
class McpServerDecl:
    """One MCP server a Host config in the project declares: what the Host would start."""

    host: str
    config_file: str
    name: str
    command: str
    args: tuple[str, ...]


# Key of the server table in each config format (Claude Code `.mcp.json`, Gemini CLI `settings.json`: `mcpServers`;
# Codex `config.toml`: `[mcp_servers.<name>]`).
_JSON_SERVERS_KEY = "mcpServers"
_TOML_SERVERS_KEY = "mcp_servers"


def _servers_table(config_file: str, text: str) -> Any:
    if config_file.endswith(".toml"):
        return tomllib.loads(text).get(_TOML_SERVERS_KEY)
    doc = json.loads(text)
    return doc.get(_JSON_SERVERS_KEY) if isinstance(doc, dict) else None


def mcp_server_decls(host: str, config_file: str, text: str) -> list[McpServerDecl]:
    """Servers of one Host MCP config (pure). Raises `ValueError` when the file does not parse; entries without a
    string `command` are skipped (the Host cannot start them either)."""
    table = _servers_table(config_file, text)
    out: list[McpServerDecl] = []
    for name, entry in sorted(table.items()) if isinstance(table, dict) else ():
        if not isinstance(entry, dict) or not isinstance(entry.get("command"), str):
            continue
        args = entry.get("args")
        out.append(McpServerDecl(host, config_file, str(name), entry["command"],
                                 tuple(a for a in args if isinstance(a, str)) if isinstance(args, list) else ()))
    return out
