"""Browser suite and negative regression suite test helpers (Story 1.4): build fixtures, run suites like CI."""
from __future__ import annotations

from .suites import (
    CATALOG_REL,
    MISSING_CHROMIUM,
    ROOT,
    SUITE_SCRIPTS,
    SuiteRun,
    build_fixtures,
    load_catalog,
    run_suite,
    run_tool,
    suite_cases,
)

__all__ = [
    "CATALOG_REL",
    "MISSING_CHROMIUM",
    "ROOT",
    "SUITE_SCRIPTS",
    "SuiteRun",
    "build_fixtures",
    "load_catalog",
    "run_suite",
    "run_tool",
    "suite_cases",
]
