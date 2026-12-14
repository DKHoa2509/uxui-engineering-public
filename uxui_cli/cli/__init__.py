"""`cli` barrel (AD-1): the `uxui` command line. Composition root: wires `lifecycle`, `verify`, `context`,
`release`, `hosts` and `mcp` together. `uxui_cli/main.py` is the thin entry (`uxui = uxui_cli.main:main`).
"""
from __future__ import annotations

from ..frameworkdata import bundled_trust_catalog
from .commands import COMMAND_HANDLERS, command_key
from .output import emit
from .parser import build_parser
from .run import main

__all__ = ["COMMAND_HANDLERS", "build_parser", "bundled_trust_catalog", "command_key", "emit", "main"]
