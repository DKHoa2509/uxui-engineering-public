"""mcp barrel: the optional read-only stdio MCP server (FR-13, FR-14; AD-1, AD-17, AD-23; Story 4.1b).

Import only from here (`from uxui_cli.mcp import ...`). `cli` starts the server (`uxui mcp serve`); nothing
else imports `mcp`. This package imports only the `verify`, `context`, `hosts`, `tokens`, `frameworkdata` and
`kernel` barrels; every tool calls a domain service with that domain's typed request.
"""
from __future__ import annotations

from .prompts import PROMPTS_SPEC
from .resources import RESOURCES_SPEC
from .server import UxuiMcpServer
from .stdio import MAX_LINE_BYTES
from .tool_specs import TOOLS_SPEC
from .tools import TOOL_HANDLERS
from .versions import PROTOCOL_VERSIONS, ProtocolVersion, negotiate_version

__all__ = [
    "MAX_LINE_BYTES",
    "PROMPTS_SPEC",
    "PROTOCOL_VERSIONS",
    "RESOURCES_SPEC",
    "TOOLS_SPEC",
    "TOOL_HANDLERS",
    "ProtocolVersion",
    "UxuiMcpServer",
    "negotiate_version",
]
