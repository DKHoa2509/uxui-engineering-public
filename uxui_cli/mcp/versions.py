"""MCP protocol version table (AD-17, Story 4.1b).

`initialize` answers the version the client asked for when the table has it, else the newest version the
table serves through `initialize`. Adding a row changes no tool or resource module. alpha.1 served only
`2024-11-05` and always answered it; with this one row the reply is the same.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ProtocolVersion:
    version: str  # `YYYY-MM-DD` revision of the MCP specification
    via_initialize: bool = True  # negotiated by the `initialize` handshake (AD-17: stateless revisions are not)


# Newest first. Story 11.1 adds `2025-11-25` (handshake) and `2026-07-28` (stateless, `server/discover`).
PROTOCOL_VERSIONS: list[ProtocolVersion] = [
    ProtocolVersion("2024-11-05"),
]


def negotiate_version(params: Any) -> str:
    """Version `initialize` answers: the requested one if the table serves it by handshake, else the newest such."""
    served = [row.version for row in PROTOCOL_VERSIONS if row.via_initialize]
    requested = params.get("protocolVersion") if isinstance(params, Mapping) else None
    return requested if requested in served else served[0]
