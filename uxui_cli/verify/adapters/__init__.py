"""Source adapters of `verify` (Story 6.1, AD-10): pure functions from one file's text to its facts.

Internal to `verify`: the engine and the barrel import from here. No adapter reads the disk.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping

from ..facts import SourceFacts
from ..file_kinds import CSS_EXT, HTM_EXT, HTML_EXT, JSX_EXT, TS_EXT
from .css import ALLOWED_AT, CSS_FACT_KINDS, css_facts, value_tokens
from .html import HTML_FACT_KINDS, ConsumerHtml, html_facts
from .jsx import JSX_FACT_KINDS, jsx_facts
from .jsx_imports import StaticImports, static_imports
from .tailwind import ResolvedClass, is_important, is_non_design, resolve_class  # Story 6.4
from .tailwind_palette import TAILWIND_PALETTE, TAILWIND_PALETTE_SOURCE
from .jsx_parse import (ADAPTER_DEPENDENCY_MISSING, TSX_GRAMMAR, TYPESCRIPT_GRAMMAR, AdapterDependencyMissing,
                        clear_parser_cache, grammar_for)
# Story 6.9b: what the `raw-literal-sweep` lexer shares with the JSX/TSX and CSS adapters (positions, parsing).
from .css import CUSTOM_PROPERTY_PREFIX, declared_name
from .css_at_rules import THEME_AT, known_at_rule, theme_content
from .html_marks import HOLE
from .css_nesting import NESTING_TOO_DEEP_MESSAGE
from .jsx_css import PLACEHOLDER, REACT_UNITLESS, css_property
from .jsx_callee import callee, is_text_method
from .class_tokens import MODULE_CLASS_MESSAGE, TERNARY_CHOICE
from .jsx_values import LocalValues, is_css_module
from .jsx_markup import markup_diagnostics
from .jsx_operands import operands
from .jsx_props import CLASS_MARKERS
from .jsx_type_arguments import typed_templates
from .jsx_parse import (COLUMN_BASE, LINE_BASE, Position, SourceText, has_real_syntax_error,
                        is_ts_export_type_star_error, language, parse_tree, walk)

# A Source adapter: (file text, project-relative path) -> facts.
SourceAdapter = Callable[[str, str], SourceFacts]
# Source adapter names, the keys of the Envelope `filesByAdapter`, by file suffix (R1: CSS and HTML; Story 6.3: JSX).
CSS_ADAPTER = "css"
HTML_ADAPTER = "html"
JSX_ADAPTER = "jsx"
# Story 6.2: `.htm` is read by the HTML adapter. Story 6.4: `.ts`/`.mts`/`.cts` by the JSX adapter (class strings).
ADAPTER_BY_SUFFIX: Mapping[str, str] = {CSS_EXT: CSS_ADAPTER, HTML_EXT: HTML_ADAPTER, HTM_EXT: HTML_ADAPTER,
                                        **{ext: JSX_ADAPTER for ext in (*JSX_EXT, *TS_EXT)}}
# Fact kinds each adapter emits: a Check runs on a file when its adapter emits a kind the Check declares.
FACT_KINDS_BY_SUFFIX: Mapping[str, frozenset[str]] = {CSS_EXT: CSS_FACT_KINDS, HTML_EXT: HTML_FACT_KINDS,
                                                      HTM_EXT: HTML_FACT_KINDS,
                                                      **{ext: JSX_FACT_KINDS for ext in (*JSX_EXT, *TS_EXT)}}

__all__ = [
    "markup_diagnostics",
    "CLASS_MARKERS",
    "callee",
    "is_text_method",
    "walk",
    "LocalValues",
    "is_css_module",
    "MODULE_CLASS_MESSAGE",
    "TERNARY_CHOICE",
    "COLUMN_BASE",
    "CUSTOM_PROPERTY_PREFIX",
    "LINE_BASE",
    "NESTING_TOO_DEEP_MESSAGE",
    "PLACEHOLDER",
    "Position",
    "REACT_UNITLESS",
    "SourceText",
    "THEME_AT",
    "theme_content",
    "operands",
    "typed_templates",
    "css_property",
    "declared_name",
    "has_real_syntax_error",
    "is_important",
    "is_non_design",
    "is_ts_export_type_star_error",
    "known_at_rule",
    "language",
    "parse_tree",
    "ResolvedClass",
    "TAILWIND_PALETTE",
    "TAILWIND_PALETTE_SOURCE",
    "resolve_class",
    "ADAPTER_BY_SUFFIX",
    "ADAPTER_DEPENDENCY_MISSING",
    "AdapterDependencyMissing",
    "JSX_ADAPTER",
    "JSX_FACT_KINDS",
    "StaticImports",
    "TSX_GRAMMAR",
    "TYPESCRIPT_GRAMMAR",
    "clear_parser_cache",
    "grammar_for",
    "jsx_facts",
    "static_imports",
    "ALLOWED_AT",
    "CSS_ADAPTER",
    "CSS_FACT_KINDS",
    "ConsumerHtml",
    "FACT_KINDS_BY_SUFFIX",
    "HOLE",
    "HTML_ADAPTER",
    "HTML_FACT_KINDS",
    "SourceAdapter",
    "css_facts",
    "html_facts",
    "value_tokens",
]
