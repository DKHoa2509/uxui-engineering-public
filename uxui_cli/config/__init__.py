"""config barrel: `design.config.json` schema check, in-memory conversion of alpha.1 forms, defaults, Hosts and
Channel (AD-9; Stories 2.1b, 2.12).

Import only from here (`from uxui_cli.config import ...`). This package imports only `kernel` and
`frameworkdata` (barrels).
"""
from __future__ import annotations

from .agent_integration import (
    CHANNEL_CONFIG_KEY,
    HOSTS_CONFIG_KEY,
    config_channel,
    config_hosts,
    refuse_source_flags,
)
from .defaults import DEFAULT_CHANNEL, DEFAULT_HOSTS, build_default_config, default_agent_integration
from .defaults import NO_GIT_SKIPPED_DIRS, PROJECT_CONFIG_FILE, SOURCE_ADAPTER_SUFFIXES, UI_FILE_SUFFIXES  # review H-3
from .lifecycle_settings import DEFAULT_BACKUP_RETENTION, backup_retention
from .migrate import LEGACY_PIN_FIELDS, convert_config, ensure_config_object
from .schema import SCHEMA_FILES, load_schema, load_schemas, validate_design_config
from .verify_settings import DEFAULT_VERIFY_TIMEOUT_SECONDS, verify_timeout_seconds
from .verify_settings import DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, verify_git_timeout_seconds  # Story 3.5
# Story 5.1 (FR-53; AD-9): App scopes, `paths`, load-time checks, the File UI selection per App scope.
from .defaults import CONFIG_KEY_DEFAULTS, DEFAULT_CLASS_MERGE_FUNCTIONS, DEFAULT_OWNER, FRAMEWORK_TEST_STORY_GLOBS
from .defaults import IMPLICIT_APP_SCOPE_NAME, LEGACY_PATH_KEYS
from .defaults import DEFAULT_SEEDED_NAMES  # Story 5.7: default file names of the seeded `paths.*` keys
from .defaults import SEEDED_GENERATED_ROOTS  # `init` seeds only those that exist in the repo
from .globs import glob_matches
from .load import CONFIG_PATHS_FIELD, check_config, config_invalid, config_load_errors
from .paths_settings import config_path, config_paths
from .schema import config_errors, json_pointer
from .scopes import AppScope, app_scopes, assign_app_scope, declared_scopes, normalize_root
from .ui_selection import (OUT_OF_SCOPE_APP, EXCLUDE_GLOB, GENERATED_ROOT, OUTSIDE_SOURCE_ROOTS, Placement, Placer,
                           RUNTIME_DIR_WITHOUT_LOCK, SPARSE_CHECKOUT, SUBMODULE, UNRESOLVED_IMPORT, ScopeUiFiles, UiSelection, generated_roots,
                           is_ui_file, placement, select_ui_files)
from .markup_tags import holds_tag, holds_template_tag
from .template_files import is_template_candidate, template_ui_files, writes_html
from .ui_selection import svg_asset_count  # Story 6.2 follow-up: Envelope `svgAssetCount`
# Story 6.2 (FR-21, FR-22): Source adapter names, the import graph walk that makes imported test/story files File UI.
from .defaults import CSS_HTML_SOURCE_ADAPTER, JSX_SOURCE_ADAPTER
from .import_reach import ImportGraph, imported_framework_files, in_framework_globs
from .verify_settings import verify_workers
# Story 5.2 (FR-24; AD-9): workspace listing and Profile detection, shared by `context` and `verify` (pure).
from .defaults import (FRAMEWORK_PROFILES, PACKAGE_MANIFEST_FILE, PNPM_WORKSPACE_FILE, PROFILE_SIGNALS,
                       SHADCN_MANIFEST_FILE, SIGNAL_DEPENDENCY, SIGNAL_DIRECTORY, SIGNAL_ROOT_DEPENDENCY, SIGNAL_ROUTE,
                       STACK_DETECTION_BUDGET_SECONDS, STACK_SCAN_SKIPPED_DIRS, VIRTUAL_ENV_MARKER_FILE,
                       BUILD_OUTPUT_DIR_MANIFESTS, SECONDARY_SOURCE_DIRS, ProfileSignal)
from .globs import compile_glob, path_matches
from .profile_detection import (DETECTION_NONE, DETECTION_SIGNALS, MatchedSignal, ProfileDetection, dependency_names,
                                detect_profiles, profiles_by_app_scope, scope_manifest_dirs)
# Story 6.3 (FR-22, AD-11): the JSX element props the JSX Source adapter reads or counts.
from .defaults import CLASS_PROP_NAMES, CLASS_PROP_SUFFIX, CSS_IN_JS_ROOTS, DESIGN_VALUE_PROPS, READ_CLASS_PROPS
from .workspaces import Workspace, list_workspaces, workspace_patterns
# Story 5.3 (FR-24; E2E-03): installed Source adapters that read a set of File UI suffixes (pure).
from .adapter_fit import unsupported_suffixes, usable_adapters
# Story 5.5 (FR-54; AD-5, AD-9): Checks disabled by config per App scope; stricter-only parameters (pure).
from .check_settings import DisabledCheck, disabled_checks, structural_values
from .defaults import DEFAULT_STRUCTURAL_VALUES, RAW_LENGTH_CHECK_KEY, TOUCH_FONT_FLOORS  # Story 6.9
from .param_direction import DIRECTION_KEY, looser_parameter_errors
from .adapter_options import class_merge_functions  # Story 6.4
from .icon_set import icon_set_paths  # FND-008
# Story 6.9b (AD-10, AD-11): the lists of the Check `raw-literal-sweep` (no config key shortens any of them).
from .sweep_defaults import (CSS_COLOR_FUNCTIONS, CSS_COLOR_PROPERTIES, CSS_FAMILY_SUFFIXES, CSS_LENGTH_PROPERTIES,
                             CSS_LENGTH_UNITS, CSS_NAMED_COLORS, CSS_PROPERTY_NAMES, CSS_VALUE_KEYWORDS,
                             AMBIGUOUS_STYLE_KEYS, COLOR_PROP_NAMES, STYLE_OBJECT_PROPS,
                             GEOMETRY_KEYS, HEX_COLOR_LENGTHS, MARKUP_SUFFIXES, NOT_COLOR_ATTRIBUTES, NOT_COLOR_KEYWORDS,
                             STYLE_ELEMENT, STYLE_FACTORY_FUNCTIONS, STYLE_ONLY_KEYS, STYLE_PROP_NAMES, STYLE_SYSTEM_SPACING_KEYS,
                             STYLE_TEMPLATE_TAGS, SWEEP_CODE_SUFFIXES, SWEEP_CONFIG_NAME_PREFIXES, SWEEP_SUFFIXES)
from .check_minimum import CONTRAST_MINIMUM_FLOOR, check_minimums  # Story 7.3a: contrast thresholds, stricter only

__all__ = [
    "CONTRAST_MINIMUM_FLOOR",
    "check_minimums",
    "CSS_COLOR_FUNCTIONS",
    "CSS_COLOR_PROPERTIES",
    "CSS_FAMILY_SUFFIXES",
    "CSS_LENGTH_PROPERTIES",
    "CSS_LENGTH_UNITS",
    "CSS_NAMED_COLORS",
    "CSS_PROPERTY_NAMES",
    "CSS_VALUE_KEYWORDS",
    "GEOMETRY_KEYS",
    "AMBIGUOUS_STYLE_KEYS",
    "COLOR_PROP_NAMES",
    "STYLE_OBJECT_PROPS",
    "HEX_COLOR_LENGTHS",
    "STYLE_ONLY_KEYS",
    "TOUCH_FONT_FLOORS",
    "MARKUP_SUFFIXES",
    "NOT_COLOR_ATTRIBUTES",
    "NOT_COLOR_KEYWORDS",
    "STYLE_ELEMENT",
    "STYLE_FACTORY_FUNCTIONS",
    "STYLE_PROP_NAMES",
    "STYLE_SYSTEM_SPACING_KEYS",
    "STYLE_TEMPLATE_TAGS",
    "SWEEP_CODE_SUFFIXES",
    "SWEEP_CONFIG_NAME_PREFIXES",
    "SWEEP_SUFFIXES",
    "DIRECTION_KEY",
    "DisabledCheck",
    "disabled_checks",
    "structural_values",
    "DEFAULT_STRUCTURAL_VALUES",
    "RAW_LENGTH_CHECK_KEY",
    "looser_parameter_errors",
    "unsupported_suffixes",
    "class_merge_functions",
    "icon_set_paths",
    "usable_adapters",
    "DETECTION_NONE",
    "DETECTION_SIGNALS",
    "FRAMEWORK_PROFILES",
    "MatchedSignal",
    "PACKAGE_MANIFEST_FILE",
    "PNPM_WORKSPACE_FILE",
    "PROFILE_SIGNALS",
    "ProfileDetection",
    "ProfileSignal",
    "SHADCN_MANIFEST_FILE",
    "SIGNAL_DEPENDENCY",
    "SIGNAL_DIRECTORY",
    "SIGNAL_ROOT_DEPENDENCY",
    "SIGNAL_ROUTE",
    "STACK_DETECTION_BUDGET_SECONDS",
    "STACK_SCAN_SKIPPED_DIRS",
    "VIRTUAL_ENV_MARKER_FILE",
    "BUILD_OUTPUT_DIR_MANIFESTS",
    "SECONDARY_SOURCE_DIRS",
    "Workspace",
    "compile_glob",
    "dependency_names",
    "detect_profiles",
    "profiles_by_app_scope",
    "list_workspaces",
    "path_matches",
    "scope_manifest_dirs",
    "workspace_patterns",
    "OUT_OF_SCOPE_APP",
    "Placement",
    "Placer",
    "generated_roots",
    "placement",
    "AppScope",
    "CONFIG_KEY_DEFAULTS",
    "SEEDED_GENERATED_ROOTS",
    "CONFIG_PATHS_FIELD",
    "config_invalid",
    "DEFAULT_CLASS_MERGE_FUNCTIONS",
    "DEFAULT_OWNER",
    "EXCLUDE_GLOB",
    "FRAMEWORK_TEST_STORY_GLOBS",
    "GENERATED_ROOT",
    "IMPLICIT_APP_SCOPE_NAME",
    "LEGACY_PATH_KEYS",
    "OUTSIDE_SOURCE_ROOTS",
    "RUNTIME_DIR_WITHOUT_LOCK",
    "ScopeUiFiles",
    "UiSelection",
    "app_scopes",
    "declared_scopes",
    "assign_app_scope",
    "check_config",
    "config_errors",
    "config_load_errors",
    "config_path",
    "DEFAULT_SEEDED_NAMES",
    "config_paths",
    "glob_matches",
    "holds_tag",
    "holds_template_tag",
    "is_template_candidate",
    "is_ui_file",
    "template_ui_files",
    "writes_html",
    "json_pointer",
    "normalize_root",
    "select_ui_files",
    "svg_asset_count",
    "CSS_HTML_SOURCE_ADAPTER",
    "ImportGraph",
    "JSX_SOURCE_ADAPTER",
    "SPARSE_CHECKOUT",
    "SUBMODULE",
    "UNRESOLVED_IMPORT",
    "imported_framework_files",
    "in_framework_globs",
    "verify_workers",
    "CLASS_PROP_NAMES",
    "CLASS_PROP_SUFFIX",
    "CSS_IN_JS_ROOTS",
    "DESIGN_VALUE_PROPS",
    "READ_CLASS_PROPS",
    "CHANNEL_CONFIG_KEY",
    "DEFAULT_BACKUP_RETENTION",
    "DEFAULT_CHANNEL",
    "DEFAULT_HOSTS",
    "DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS",
    "DEFAULT_VERIFY_TIMEOUT_SECONDS",
    "HOSTS_CONFIG_KEY",
    "LEGACY_PIN_FIELDS",
    "NO_GIT_SKIPPED_DIRS",
    "PROJECT_CONFIG_FILE",
    "SCHEMA_FILES",
    "SOURCE_ADAPTER_SUFFIXES",
    "UI_FILE_SUFFIXES",
    "backup_retention",
    "build_default_config",
    "config_channel",
    "config_hosts",
    "convert_config",
    "default_agent_integration",
    "ensure_config_object",
    "load_schema",
    "load_schemas",
    "refuse_source_flags",
    "validate_design_config",
    "verify_git_timeout_seconds",
    "verify_timeout_seconds",
]
