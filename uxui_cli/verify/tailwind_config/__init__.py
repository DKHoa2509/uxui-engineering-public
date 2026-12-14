"""Tailwind configuration read statically (Story 6.7; FR-23; AD-2, AD-9, AD-11): candidates, themes, unread parts.

Never runs consumer code: `tailwind.config.*`, presets, `postcss.config.*` are parsed with the JSX/TSX adapter's
tree-sitter grammars (`js_values`), CSS `@config`/`@theme` with tinycss2 (`css_sources`).
"""
from __future__ import annotations

from .apply import ThemedFacts, apply_themes
from .budget import BUDGET_REASON, KEY_TOO_LONG_REASON, MAX_KEY_LENGTH, MAX_TOTAL_SIZE, Budget, BudgetExceeded
from .js_values import SPREAD_KEY, JsModule, Unread
from .modules import ModuleReader, resolve_path
from .run_setup import (OUTSIDE_REASON, SYMLINK_REASON, TAILWIND_CONFIG_NOT_RUN, TAILWIND_CONFIG_PATHS,
                        TAILWIND_CONFIG_UNRESOLVED, TAILWIND_UNRESOLVED, TailwindSetup, read_candidate, tailwind_setup)
from .scope_setup import ScopeTailwind, scope_tailwind
from .theme_build import UnresolvedPart, build_theme, config_layers, css_theme

__all__ = [
    "BUDGET_REASON",
    "Budget",
    "BudgetExceeded",
    "KEY_TOO_LONG_REASON",
    "MAX_KEY_LENGTH",
    "MAX_TOTAL_SIZE",
    "OUTSIDE_REASON",
    "SPREAD_KEY",
    "SYMLINK_REASON",
    "JsModule",
    "ModuleReader",
    "ScopeTailwind",
    "TAILWIND_CONFIG_NOT_RUN",
    "TAILWIND_CONFIG_PATHS",
    "TAILWIND_CONFIG_UNRESOLVED",
    "TAILWIND_UNRESOLVED",
    "TailwindSetup",
    "ThemedFacts",
    "Unread",
    "UnresolvedPart",
    "apply_themes",
    "build_theme",
    "config_layers",
    "css_theme",
    "read_candidate",
    "resolve_path",
    "scope_tailwind",
    "tailwind_setup",
]
