"""Fixed lifecycle command script with normalized records, and a view of the `lifecycle` package source (Story 2.1a)."""
from __future__ import annotations

from .source import LIFECYCLE_DIR, imported_from_barrel, lifecycle_files, lifecycle_module, lifecycle_text
from .scenario import VOLATILE_KEYS, releases_from_fixture, repo_hashes, run_script, script

__all__ = [
    "LIFECYCLE_DIR",
    "imported_from_barrel",
    "lifecycle_files",
    "lifecycle_module",
    "lifecycle_text",
    "VOLATILE_KEYS",
    "releases_from_fixture",
    "repo_hashes",
    "run_script",
    "script",
]
