"""`mcp serve`: start the read-only stdio MCP server (`cli` → `mcp` is the one allowed edge, AD-1)."""
from __future__ import annotations

import argparse

from ...frameworkdata import source_checkout_root
from ...mcp import UxuiMcpServer
from ...release import run_package_verify
from .lifecycle import trust_catalog_of


def mcp_serve_cmd(args: argparse.Namespace, as_json: bool) -> int:
    del as_json  # the server writes JSON-RPC only
    # `mcp` may not import `release` (AD-1): cli passes Verify gói in.
    srv = UxuiMcpServer(args.project, allow_external_paths=args.allow_external_paths,
                        package_verify=lambda: run_package_verify(source_checkout_root()),
                        trust_catalog=trust_catalog_of(args))
    return srv.serve_stdio(max_line_bytes=args.max_line_bytes)
