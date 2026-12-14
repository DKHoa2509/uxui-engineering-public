"""Barrel of `verify.baseline` (Stories 7.4, 7.5a; FR-52; AD-10, AD-12, AD-13, AD-22): the Baseline file verify owns
and the filter of a verify report through it."""
from __future__ import annotations

from .document import (BASELINE_SCHEMA_NAME, BASELINE_SCHEMA_VERSION, BaselineEntry, baseline_text, entries_of,
                       occurrence_of, recordable)
from .filter import BASELINE_GAPS, BASELINED_ISSUES, baseline_gaps, filter_report
from .load import (BASELINE_ERRORS_FIELD, BASELINE_INVALID, Baseline, baseline_invalid, baseline_schema,
                   load_baseline, schema_errors)
from .plan import RenderedBaseline, render_baseline, scope_counts
from .scope import ScopeOf, scope_of_file

__all__ = [
    "BASELINED_ISSUES",
    "BASELINE_GAPS",
    "BASELINE_ERRORS_FIELD",
    "BASELINE_INVALID",
    "BASELINE_SCHEMA_NAME",
    "BASELINE_SCHEMA_VERSION",
    "Baseline",
    "BaselineEntry",
    "RenderedBaseline",
    "baseline_gaps",
    "baseline_invalid",
    "baseline_schema",
    "baseline_text",
    "entries_of",
    "filter_report",
    "load_baseline",
    "occurrence_of",
    "recordable",
    "render_baseline",
    "schema_errors",
    "scope_counts",
    "scope_of_file",
    "ScopeOf",
]
