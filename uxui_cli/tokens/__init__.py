"""tokens barrel: token model, sources, CSS/bundle outputs, contrast (AD-1, AD-14, AD-15; Story 1.2b).

Import only from here (`from uxui_cli.tokens import ...`). Every function that reads files takes the
token directory as a parameter; none locates the Framework root or reads `tools/common.py`. Story 4.1b:
`run_tokens(TokensRequest)` is the token summary service of MCP `uxui_tokens`. Story 6.8: `export_files` (pure output
file set of `uxui tokens export`) and `is_framework_token_file` (trusted-data test of a Framework token file).
"""
from __future__ import annotations

from .wcag import contrast, lum, ratio
from .control_box import check_control_box, control_boxes  # ADR 0003
from .css import BUNDLE_FILE, RUNTIME_CSS, block, build_outputs, css_val, resolved_bundle
from .model import META, NAME, REF, check_layers, css_name, flatten, resolve, valid_value
from .presets import (
    DEFAULT_PRESET,
    PRESET_CSS_FILE,
    PRESETS_DIR,
    build_all_preset_outputs,
    build_preset_css,
    preset_base_and_overlays,
    preset_catalog,
    preset_names,
    verify_presets,
)
from .sources import BASE, catalog, combinations, get_base, overlays
from .summary import TokensRequest, run_tokens, tokens_summary
from .export_set import TokenSet, token_set_from_dir, token_set_from_runtime  # Story 6.8
from .export import (  # Story 6.8
    EXPORT_GENERATOR,
    export_file_rel,
    export_files,
    is_framework_token_file,
    runtime_export_hashes,
    runtime_export_variants,
    sample_exports,
)
from .tailwind import FALLBACK_ROLE, TAILWIND_ROLES, theme_entries  # Story 6.8
from .bridge import (  # Story 7.1a: the Token bridge format (AD-14, AD-22)
    APPROVAL_DETAILS,
    TOKEN_BRIDGE_ERRORS_FIELD,
    TOKEN_BRIDGE_INVALID,
    TokenBridge,
    approval_problems,
    bridge_digest,
    framework_roles,
    load_token_bridge,
    seed_token_bridge,
    token_bridge_errors,
)
from .cascade import canonical_selector  # Audit 2026-12-22 item 24
from .color_mix import mix_weights  # Audit 2026-12-22 item 27: one arithmetic for token values and per-use contrast
from .color_value import COLOR, DIMENSION, Rgba, parse_color, value_kind  # Story 7.2 (AD-14)
from .consumer_values import (  # Story 7.2: Consumer token values per App scope, theme and density
    DEFAULT_DENSITY,
    DEFAULT_THEME,
    MAX_RESOLVE_STEPS,  # Story 7.2 follow-up: resolution limits
    MAX_RESOLVED_LENGTH,
    MAX_VAR_DEPTH,
    ResolvedToken,
    ScopeTokens,
    TokenSourceFacts,
    UndeclaredSelector,
    UnreadPart,  # Audit 2026-12-22 item 22
    resolve_scope_tokens,
)
from .bridge_types import bridge_type_errors  # Story 7.2
from .bridge import document_mapping  # Story 7.3a
from .summary import CONTRAST_PAIRS_REL  # Story 7.3a: `doctor` reads the pairs of the Runtime
from .role_colors import framework_colors  # Story 7.3b: Framework color roles per theme
from .pair_contrast import (  # Story 7.3a: Framework role pairs on Consumer token values
    BACKDROP_ROLE,
    ContrastPair,
    PairFailure,
    ScopeContrast,
    blend,
    contrast_pairs,
    contrast_ratio,
    evaluate_scope,
    missing_roles,
    required_roles,
    role_tokens,
)

__all__ = [
    "BACKDROP_ROLE",  # Story 7.3a
    "document_mapping",
    "CONTRAST_PAIRS_REL",
    "ContrastPair",
    "PairFailure",
    "ScopeContrast",
    "blend",
    "contrast_pairs",
    "contrast_ratio",
    "evaluate_scope",
    "missing_roles",
    "required_roles",
    "role_tokens",
    "APPROVAL_DETAILS",  # Story 7.1a
    "TOKEN_BRIDGE_ERRORS_FIELD",
    "TOKEN_BRIDGE_INVALID",
    "TokenBridge",
    "approval_problems",
    "bridge_digest",
    "framework_colors",  # Story 7.3b
    "framework_roles",
    "load_token_bridge",
    "seed_token_bridge",
    "token_bridge_errors",
    "COLOR",  # Story 7.2
    "DEFAULT_DENSITY",
    "MAX_RESOLVE_STEPS",
    "MAX_RESOLVED_LENGTH",
    "MAX_VAR_DEPTH",
    "DEFAULT_THEME",
    "DIMENSION",
    "ResolvedToken",
    "Rgba",
    "ScopeTokens",
    "TokenSourceFacts",
    "UndeclaredSelector",
    "UnreadPart",
    "bridge_type_errors",
    "mix_weights",
    "canonical_selector",
    "parse_color",
    "resolve_scope_tokens",
    "value_kind",
    "EXPORT_GENERATOR",
    "FALLBACK_ROLE",
    "TAILWIND_ROLES",
    "TokenSet",
    "export_file_rel",
    "export_files",
    "sample_exports",
    "runtime_export_hashes",  # Story 6.8 follow-up
    "runtime_export_variants",
    "is_framework_token_file",
    "theme_entries",
    "DEFAULT_PRESET",
    "PRESET_CSS_FILE",
    "PRESETS_DIR",
    "build_all_preset_outputs",
    "build_preset_css",
    "preset_base_and_overlays",
    "preset_catalog",
    "preset_names",
    "verify_presets",
    "token_set_from_dir",
    "token_set_from_runtime",
    "BASE",
    "BUNDLE_FILE",
    "META",
    "NAME",
    "REF",
    "RUNTIME_CSS",
    "TokensRequest",
    "block",
    "build_outputs",
    "catalog",
    "check_control_box",  # ADR 0003
    "control_boxes",
    "check_layers",
    "combinations",
    "contrast",
    "css_name",
    "css_val",
    "flatten",
    "get_base",
    "lum",
    "overlays",
    "ratio",
    "resolve",
    "resolved_bundle",
    "run_tokens",
    "tokens_summary",
    "valid_value",
]
