"""Lifecycle before/after comparison across a code move (Story 2.1a): fixed command script, normalized records."""
from __future__ import annotations

from .source import LIFECYCLE_DIR, imported_from_barrel, lifecycle_files, lifecycle_module, lifecycle_text
from .scenario import PRE_MOVE_COMMIT, alpha1_view, VOLATILE_KEYS, pre_move_code_root, releases_from_fixture, repo_hashes, run_script, script

__all__ = [
    "LIFECYCLE_DIR",
    "imported_from_barrel",
    "lifecycle_files",
    "lifecycle_module",
    "lifecycle_text",
    "PRE_MOVE_COMMIT",
    "alpha1_view",
    "VOLATILE_KEYS",
    "pre_move_code_root",
    "releases_from_fixture",
    "repo_hashes",
    "run_script",
    "script",
]
