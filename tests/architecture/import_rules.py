"""Tracked data of the AD-1 import test: spine graph, module alias table, temporary edges.

Edit rules (Story 1.2a):
- A story that creates a new flat shell adds its alias entry here (e.g. Story 1.2c:
  `uxui_cli/release_builder.py` becomes a `release` shell). Entries of deleted modules are removed.
- An edge not in the spine that cannot be removed while R1 moves code goes in TEMP_EDGES with
  the ID of the story that removes it. TEMP_EDGES must be empty once VERSION >= 4.0.0-alpha.2.
"""
from __future__ import annotations

# AD-1 diagram: node -> nodes it may import (besides itself and the foundation below).
SPINE_EDGES: dict[str, frozenset[str]] = {
    # cli is the composition root: it may import the mcp barrel to start `uxui mcp serve` (owner, 2026-12-12).
    "cli": frozenset({"lifecycle", "verify", "context", "release", "hosts", "tokens", "mcp"}),
    "mcp": frozenset({"verify", "context", "hosts", "tokens", "inspect"}),
    "lifecycle": frozenset({"hosts", "config"}),
    "verify": frozenset({"tokens", "rules", "config"}),
    "context": frozenset({"rules", "config", "hosts", "inspect", "tokens"}),
    "hosts": frozenset({"rules"}),
    "release": frozenset({"hosts", "tokens", "rules"}),
    "tokens": frozenset({"config"}),
    "rules": frozenset(),
    "config": frozenset(),
    "frameworkdata": frozenset(),
    "kernel": frozenset(),
    "tools": frozenset({"release", "verify", "hosts", "tokens", "rules"}),
}

# Every package may import these; `frameworkdata` imports only `kernel`; `kernel` imports nothing.
FOUNDATION: dict[str, frozenset[str]] = {
    "kernel": frozenset(),
    "frameworkdata": frozenset({"kernel"}),
}

# Child barrels importable from outside their package: dotted name -> (node, allowed importers).
# `cli` may already import the whole `lifecycle` barrel. Since Story 4.1a `status`/`doctor` live in `context`,
# which reads Consumer repo state through this child barrel.
CHILD_BARRELS: dict[str, tuple[str, frozenset[str]]] = {
    "uxui_cli.lifecycle.inspect": ("inspect", frozenset({"cli", "mcp", "context"})),
}

# Flat alpha.1 modules -> AD-1 node. `True` marks a shell: it may only re-export the node's barrel.
MODULE_ALIASES: dict[str, tuple[str, bool]] = {
    "uxui_cli/__init__.py": ("kernel", True),
    "uxui_cli/constants.py": ("kernel", True),
    # Not a shell: the thin entry re-exports the `cli` barrel (`main`, `build_parser`) and keeps the
    # `if __name__ == "__main__"` guard of `python -m uxui_cli.main`. The code lives in `uxui_cli/cli/` (node `cli`).
    "uxui_cli/main.py": ("cli", False),
    # Story 1.2c: shell that re-exports the `release` barrel.
    "uxui_cli/release_builder.py": ("release", True),
}

# (source module, target module, story that removes the edge)
# Story 2.1c removed the last two (`lifecycle` -> `context`, `mcp_server` -> flat `lifecycle.py`).
TEMP_EDGES: tuple[tuple[str, str, str], ...] = ()

# First version at which TEMP_EDGES must be empty (R1 release, PRD §7.1).
TEMP_EDGES_EMPTY_FROM = "4.0.0-alpha.2"
