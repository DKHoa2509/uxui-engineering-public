"""`raw-literal-sweep` lexers and run (Story 6.9b; FR-22, FR-23; AD-2, AD-10, AD-11, AD-13). Internal to `verify`:
`consumer_scan`, `exceptions` setup and tests import from here only."""
from __future__ import annotations

from .candidates import APP_SCOPE_GROUP, SUFFIX_GROUP, Candidates, sweep_candidates
from .hits import MATCH_A, MATCH_B, MATCH_C, MATCH_CSS, MATCH_D, MATCH_RULES, SweepHit
from .lexer_css import css_sweep
from .lexer_js import js_sweep
from .lexer_markup import markup_sweep
from .run import (SWEPT_FILE_COUNT, SweepInputs, SweepRun, SweptSummary, disabled_scopes, merge_issues, merge_partial,
                  plan_sweep, summarize)
from .scan import (SWEEP_MAX_FILE_BYTES, SWEEP_MAX_LINE_CHARS, SweptFile, TokenFile, holds_jsx, lexer_of,
                   sweep_file)

__all__ = [
    "APP_SCOPE_GROUP",
    "Candidates",
    "MATCH_A",
    "MATCH_B",
    "MATCH_C",
    "MATCH_CSS",
    "MATCH_D",
    "MATCH_RULES",
    "SUFFIX_GROUP",
    "SWEEP_MAX_FILE_BYTES",
    "SWEEP_MAX_LINE_CHARS",
    "SWEPT_FILE_COUNT",
    "SweepHit",
    "SweepInputs",
    "SweepRun",
    "SweptFile",
    "SweptSummary",
    "TokenFile",
    "css_sweep",
    "disabled_scopes",
    "holds_jsx",
    "js_sweep",
    "lexer_of",
    "markup_sweep",
    "merge_issues",
    "merge_partial",
    "plan_sweep",
    "summarize",
    "sweep_candidates",
    "sweep_file",
]
