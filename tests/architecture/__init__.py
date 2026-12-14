"""AD-1 / AD-2 / AD-5 architecture scans used by tests/test_architecture_*.py (Story 1.2a)."""
from __future__ import annotations

from .import_rules import (
    CHILD_BARRELS,
    FOUNDATION,
    MODULE_ALIASES,
    SPINE_EDGES,
    TEMP_EDGES,
    TEMP_EDGES_EMPTY_FROM,
)
from .imports import Edge, Rules, check_edges, check_rules, classify, collect_edges, edges_of_source, shell_errors
from .source_scan import git_subprocess_calls, reason_code_literals, self_exit_codes, shell_true_calls

__all__ = [
    "CHILD_BARRELS",
    "FOUNDATION",
    "MODULE_ALIASES",
    "SPINE_EDGES",
    "TEMP_EDGES",
    "TEMP_EDGES_EMPTY_FROM",
    "Edge",
    "Rules",
    "check_edges",
    "check_rules",
    "classify",
    "collect_edges",
    "edges_of_source",
    "git_subprocess_calls",
    "reason_code_literals",
    "self_exit_codes",
    "shell_errors",
    "shell_true_calls",
]
