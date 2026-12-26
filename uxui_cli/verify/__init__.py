"""verify barrel: consumer verify service, the engine aggregation (Story 3.4b), its CSS/HTML/config checks and the `uxui verify` run (AD-1, AD-2; Stories 3.1, 4.1b).

Import only from here (`from uxui_cli.verify import ...`). This package imports only `tokens`, `rules`,
`config`, `frameworkdata` and `kernel` (barrels); never `context`, `lifecycle`, `release` or `tools/`.
"""
from __future__ import annotations

from .adapters import CSS_ADAPTER, CSS_FACT_KINDS, HTML_ADAPTER, HTML_FACT_KINDS, ConsumerHtml, SourceAdapter, css_facts, html_facts  # Story 6.1
from .checks import RULE_NOT_IN_RUNTIME, VERIFY_CHECKS, CheckContext, CheckDecl, css_issues, token_walk  # Story 6.1 (AD-10)
from .consumer_config import validate_consumer_config
from .config_source import ConfigSource, seeded_file  # Story 5.7: external-config path resolution
from .consumer_scan import JS_SYNTAX_NOT_CHECKED, SCAN_SCOPE, SOURCE_ADAPTERS, UNSUPPORTED_EXT, scan_consumer
from .consumer_report import verify_consumer  # Story 6.9b: moved out of `consumer_scan` (size)
from .facts import (  # Story 6.1 (AD-10): the versioned facts schema
    FACT_KINDS,
    FACTS_SCHEMA_VERSION,
    AtRuleFact,
    ClassTokenFact,
    CssValueToken,
    DeclarationFact,
    Diagnostic,
    ElementFact,
    Fact,
    SourceFacts,
)
from .facts_schema import FACTS_JSON_SCHEMA, fact_json, facts_document, facts_schema_errors
from .media_query import INITIAL_FONT_SIZE_PX, MediaWidth, breakpoint_px, media_widths  # Story 6.6 (CT-10)
from .fingerprint import FINGERPRINT_KEY, FINGERPRINT_VERSION, fingerprint_issues, issue_fingerprint, posix_nfc_path  # Story 3.7 (AD-12)
from .envelope_pages import FULL_PART, SUMMARY_PART, VERIFY_PARTS, envelope_part  # alpha.13
from .engine import CheckOutcome, FileOutcome, GapInput, RunOutcome, aggregate_run, merge_gaps
from .exceptions import (EXCEPTION_MAX_DAYS, RegisterContext, apply_exceptions, check_rules,  # Story 6.9
                         exception_report, load_register)
from .css_literals import structural_keys  # Story 6.9 (CT-20)
from .request import VERIFY_SCOPES, VerifyRequest, run_verify_request
from .run import PackageVerify, run_verify
from .baseline import (BASELINE_INVALID, BaselineEntry, RenderedBaseline, baseline_schema, load_baseline,  # Story 7.4
                       schema_errors as baseline_schema_errors)
from .baseline_run import project_baseline  # Story 7.4
from .sarif import SARIF_VERSION, envelope_to_sarif  # Story 3.7
from .scope import NARROW_SCOPES, ScopeFile, ScopeSelection, project_root_field, resolve_scope  # Story 3.5 (`verify.scope`)
# Story 6.3 (AD-11): the JSX/TSX Source adapter, its static import reader and the partly checked files.
from .adapters import (ADAPTER_DEPENDENCY_MISSING, JSX_ADAPTER, JSX_FACT_KINDS, TSX_GRAMMAR, TYPESCRIPT_GRAMMAR,
                       AdapterDependencyMissing, StaticImports, clear_parser_cache, grammar_for, jsx_facts,
                       static_imports)
from .facts import DIAGNOSTIC_KINDS, RECOVERED_PARSE_ERROR, UNANALYZED_EXPRESSION
from .file_results import NOT_RUN_FILES, PARTIAL_FILES, PARTIALLY_CHECKED_FILES, UNANALYZED_CLASS_EXPRESSIONS
# Stories 6.2/6.3 follow-up (AD-9): the static import graph and its specifier resolution.
from .import_graph import GraphBuild, build_import_graph
# Story 6.4 (AD-11): the Tailwind class resolver and the class strings of a run.
from .adapters import TAILWIND_PALETTE, TAILWIND_PALETTE_SOURCE, ResolvedClass, resolve_class
from .class_results import TAILWIND_CLASS_UNRESOLVED, TS_FILES_SCANNED, UNRESOLVED_TAILWIND_CLASSES
from .facts import UNRESOLVED_CLASS
from .alias_config import AliasConfig, alias_configs, load_alias_config, strip_jsonc
from .import_resolve import nearest_alias_config, resolve_specifier
# Story 7.3a (FR-57; AD-14): the scope-level `token-contrast` Check and its Envelope fields.
from .token_contrast import (CONTRAST_ISSUE_COUNT, NOT_APPLICABLE_REASON, PAIRS_EVALUATED, PAIRS_NOT_EVALUATED,
                             TOKEN_CONTRAST, TOKEN_CONTRAST_CHECK_ID)
# Story 7.3b (FR-57; AD-10, AD-14): the per-use contrast Checks and their Envelope field.
from .checks import CLASS_CONTRAST_CHECK_ID, DECLARATION_CONTRAST_CHECK_ID, USE_CONTRAST_CHECK_IDS
from .checks import lost_links, rule_places  # Story 7.3b follow-up; plan alpha.13, 1b
# A6-T1, A6-T2 (FR-57): what one color value paints, and where contrast was not evaluated.
from .contrast_diagnostics import CONTRAST_DIAGNOSTICS_LIMIT, Unevaluated, diagnostics_report
from .contrast_value import (IMAGE_OR_GRADIENT, INVALID_MIX, MAX_COLOR_VALUE_LENGTH, UNSUPPORTED_EXPRESSION, UNSUPPORTED_MIX,
                             VALUE_TOO_LONG, read_color)
from .use_contrast import CLASS_CONTRAST_NOT_EVALUATED
# Story 6.7 (AD-11): Tailwind configuration read statically.
from .adapters.tailwind_theme import TailwindTheme, default_theme
from .tailwind_config import (TAILWIND_CONFIG_PATHS, TAILWIND_CONFIG_UNRESOLVED, TAILWIND_UNRESOLVED, ModuleReader,
                              ScopeTailwind, apply_themes, build_theme, scope_tailwind)
# Story 6.7 follow-up: limits of the static reader (read cap, symlinks, evaluation budget), named for Tailwind here.
from .tailwind_config import BUDGET_REASON as TAILWIND_BUDGET_REASON
from .tailwind_config import KEY_TOO_LONG_REASON as TAILWIND_KEY_TOO_LONG_REASON
from .tailwind_config import MAX_KEY_LENGTH as TAILWIND_MAX_KEY_LENGTH
from .tailwind_config import MAX_TOTAL_SIZE as TAILWIND_MAX_TOTAL_SIZE
from .tailwind_config import OUTSIDE_REASON as TAILWIND_OUTSIDE_REASON
from .tailwind_config import SPREAD_KEY as TAILWIND_SPREAD_KEY
from .tailwind_config import SYMLINK_REASON as TAILWIND_SYMLINK_REASON
from .tailwind_config import Budget as TailwindBudget
from .tailwind_config import BudgetExceeded as TailwindBudgetExceeded
from .tailwind_config import JsModule as TailwindJsModule
from .tailwind_config import Unread as TailwindUnread
from .tailwind_config import config_layers as tailwind_config_layers
from .tailwind_config import read_candidate as read_tailwind_candidate
# Story 6.9b: the sweep and the one safe reader, for tests through this barrel (AD-1).
from .checks import SWEEP_CHECK_ID, sweep_issues
from .file_kinds import is_swept
from .safe_read import NOT_REGULAR_REASON, OUTSIDE_REASON, SYMLINK_REASON, read_project_file, too_large_reason
from .sweep import MATCH_RULES as SWEEP_MATCH_RULES
from .sweep import SWEEP_MAX_FILE_BYTES, SWEEP_MAX_LINE_CHARS, css_sweep, js_sweep, markup_sweep, sweep_file
# Story 6.10a (AD-21, AD-24): worker processes and the private verify cache (tests: seams, prefix, warning)
from .cache import CACHE_DIR_PREFIX
from .cache import WARN_PREFIX as CACHE_WARNING_PREFIX
from .checks import DESIGN_RULE_ID
from .workers import FileWork
from .workers import process_count as worker_process_count
# perf (changed/staged on large repos): the caches behind the import graph, Baseline and index reads (tests)
from .baseline import baseline_text
from .baseline_read import VERDICT_PREFIX as BASELINE_VERDICT_PREFIX
from .baseline_read import BASELINE_MAX_BYTES, baseline_of_bytes
from .cache import (BLOB_MAX_BYTES, BLOB_PREFIX, HASH_LEN, RACY_WINDOW_NS, cached_blob, graph_key, keep_blob, open_cache,
                    open_graph_memo, open_specifiers, seal, unseal)
# Story 7.6a: the run measures itself (cache use, file code sources; tests: rules and counts)
from .cache import CACHE_STATES, CacheTally, cache_field, cache_state
from .code_sources import FILE_CODE_SOURCES, file_code_sources
from .import_graph import project_import_graph, project_reader
from .deadline import RunCancelled, run_with_deadline, stop_if_cancelled
from .process_pool import map_chunks
from .redact import path_redactor
from .index_view import index_view as staged_index_view
from .review_summary import review_lines  # feedback on alpha.11

__all__ = [
    "CACHE_STATES",
    "CacheTally",
    "FILE_CODE_SOURCES",
    "cache_field",
    "cache_state",
    "file_code_sources",
    "CACHE_DIR_PREFIX",
    "CACHE_WARNING_PREFIX",
    "DESIGN_RULE_ID",
    "FileWork",
    "worker_process_count",
    "NOT_REGULAR_REASON",
    "OUTSIDE_REASON",
    "SWEEP_CHECK_ID",
    "SWEEP_MATCH_RULES",
    "SWEEP_MAX_FILE_BYTES",
    "SWEEP_MAX_LINE_CHARS",
    "css_sweep",
    "markup_sweep",
    "SYMLINK_REASON",
    "is_swept",
    "read_project_file",
    "sweep_file",
    "sweep_issues",
    "too_large_reason",
    "ConfigSource",
    "seeded_file",
    "TAILWIND_BUDGET_REASON",
    "TAILWIND_KEY_TOO_LONG_REASON",
    "TAILWIND_MAX_KEY_LENGTH",
    "TAILWIND_MAX_TOTAL_SIZE",
    "TAILWIND_OUTSIDE_REASON",
    "TAILWIND_SPREAD_KEY",
    "TAILWIND_SYMLINK_REASON",
    "TailwindBudget",
    "TailwindBudgetExceeded",
    "TailwindJsModule",
    "TailwindUnread",
    "read_tailwind_candidate",
    "tailwind_config_layers",
    "ModuleReader",
    "ScopeTailwind",
    "TAILWIND_CONFIG_PATHS",
    "TAILWIND_CONFIG_UNRESOLVED",
    "TAILWIND_UNRESOLVED",
    "TailwindTheme",
    "apply_themes",
    "build_theme",
    "default_theme",
    "scope_tailwind",
    "ResolvedClass",
    "TAILWIND_CLASS_UNRESOLVED",
    "TAILWIND_PALETTE",
    "TAILWIND_PALETTE_SOURCE",
    "TS_FILES_SCANNED",
    "UNRESOLVED_CLASS",
    "UNRESOLVED_TAILWIND_CLASSES",
    "resolve_class",
    "AliasConfig",
    "GraphBuild",
    "alias_configs",
    "build_import_graph",
    "load_alias_config",
    "nearest_alias_config",
    "resolve_specifier",
    "strip_jsonc",
    "ADAPTER_DEPENDENCY_MISSING",
    "AdapterDependencyMissing",
    "DIAGNOSTIC_KINDS",
    "JSX_ADAPTER",
    "JSX_FACT_KINDS",
    "NOT_RUN_FILES",
    "PARTIAL_FILES",
    "PARTIALLY_CHECKED_FILES",
    "RECOVERED_PARSE_ERROR",
    "StaticImports",
    "TSX_GRAMMAR",
    "TYPESCRIPT_GRAMMAR",
    "UNANALYZED_CLASS_EXPRESSIONS",
    "UNANALYZED_EXPRESSION",
    "clear_parser_cache",
    "grammar_for",
    "js_sweep",
    "jsx_facts",
    "static_imports",
    "posix_nfc_path",
    "issue_fingerprint",
    "fingerprint_issues",
    "envelope_to_sarif",
    "css_facts",
    "SARIF_VERSION",
    "html_facts",
    "facts_document",
    "fact_json",
    "facts_schema_errors",
    "FACTS_JSON_SCHEMA",
    "FACTS_SCHEMA_VERSION",
    "FACT_KINDS",
    "AtRuleFact",
    "ClassTokenFact",
    "CssValueToken",
    "DeclarationFact",
    "Diagnostic",
    "ElementFact",
    "Fact",
    "SourceFacts",
    "CheckContext",
    "CSS_FACT_KINDS",
    "HTML_FACT_KINDS",
    "RULE_NOT_IN_RUNTIME",
    "FINGERPRINT_VERSION",
    "FINGERPRINT_KEY",
    "CSS_ADAPTER",
    "HTML_ADAPTER",
    "VERIFY_CHECKS",
    "INITIAL_FONT_SIZE_PX",
    "MediaWidth",
    "breakpoint_px",
    "media_widths",
    "CheckDecl",
    "JS_SYNTAX_NOT_CHECKED",
    "NARROW_SCOPES",
    "SCAN_SCOPE",
    "SOURCE_ADAPTERS",
    "UNSUPPORTED_EXT",
    "VERIFY_SCOPES",
    "CheckOutcome",
    "ConsumerHtml",
    "EXCEPTION_MAX_DAYS",
    "RegisterContext",
    "apply_exceptions",
    "check_rules",
    "exception_report",
    "load_register",
    "structural_keys",
    "FileOutcome",
    "GapInput",
    "PackageVerify",
    "RunOutcome",
    "ScopeFile",
    "ScopeSelection",
    "SourceAdapter",
    "VerifyRequest",
    "aggregate_run",
    "css_issues",
    "merge_gaps",
    "project_root_field",
    "resolve_scope",
    "run_verify",
    "BASELINE_INVALID",
    "BaselineEntry",
    "RenderedBaseline",
    "load_baseline",
    "baseline_schema",
    "baseline_schema_errors",
    "project_baseline",
    "run_verify_request",
    "scan_consumer",
    "token_walk",
    "validate_consumer_config",
    "verify_consumer",
    "BASELINE_VERDICT_PREFIX",
    "BASELINE_MAX_BYTES",
    "BLOB_MAX_BYTES",
    "BLOB_PREFIX",
    "HASH_LEN",
    "RACY_WINDOW_NS",
    "baseline_of_bytes",
    "baseline_text",
    "cached_blob",
    "graph_key",
    "staged_index_view",
    "keep_blob",
    "open_cache",
    "open_graph_memo",
    "open_specifiers",
    "RunCancelled",
    "map_chunks",
    "path_redactor",
    "run_with_deadline",
    "stop_if_cancelled",
    "project_import_graph",
    "project_reader",
    "seal",
    "unseal",
    "lost_links",
    "review_lines", "FULL_PART", "SUMMARY_PART", "VERIFY_PARTS", "envelope_part",  # alpha.13
]
