"""Defaults of `design.config.json` (AD-9: the one defaults module): the config `init` writes when none exists, the
`agentIntegration` block a config without one is read with (Story 2.12), and (Story 5.1) the default of every key of
the schema (`CONFIG_KEY_DEFAULTS`), the Framework test/story globs and the seeded file names under `paths.root`."""
from __future__ import annotations

import os
from typing import Any, Mapping, NamedTuple

from ..kernel import require
from .schema import validate_design_config

# alpha.1 Host list used when the caller passes none (`init` without `--agents`, a config without `agentIntegration`).
DEFAULT_HOSTS: tuple[str, ...] = ("claude", "codex", "gemini")
# alpha.1 default of `init --channel` and of its v1 -> v2 migration: the Channel a config without one registers.
DEFAULT_CHANNEL = "preview"

# --- File UI (PRD §3, AD-9; review H-3) -----------------------------------------------------------------------------
# The Framework's File UI suffix list, lower case, compared case-insensitively. No config key reads, shortens or
# extends it. A standalone `.svg` is an asset, not File UI (owner decision 2026-12-12).
UI_FILE_SUFFIXES: frozenset[str] = frozenset({
    ".tsx", ".jsx", ".css", ".html", ".htm", ".vue", ".svelte", ".astro", ".mdx",
    ".scss", ".sass", ".less", ".pcss", ".postcss", ".styl", ".stylus",
})
# Story 6.2 follow-up: the suffix of a standalone SVG asset (not File UI, not swept), counted in `svgAssetCount`.
SVG_ASSET_SUFFIX = ".svg"
# Source adapter names (values of `adapters`, root and `scopes[i]`).
CSS_HTML_SOURCE_ADAPTER = "css-html"
JSX_SOURCE_ADAPTER = "jsx"
# Source adapter -> the suffixes it reads; every other File UI is `UNSUPPORTED` (no config key removes a suffix).
# Story 6.2 (FR-21): `.htm` is read by the HTML adapter; `jsx` (Story 6.3) reads `.tsx`/`.jsx` and the JS group
# `.js`/`.mjs`/`.cjs` (not File UI: never `UNSUPPORTED`, never in the File UI denominator).
SOURCE_ADAPTER_SUFFIXES: dict[str, tuple[str, ...]] = {
    CSS_HTML_SOURCE_ADAPTER: (".css", ".html", ".htm"),
    JSX_SOURCE_ADAPTER: (".tsx", ".jsx", ".js", ".mjs", ".cjs"),
}
# The project config file. Any other `--config` (even inside the repo) is the gap `EXTERNAL_CONFIG` (AD-5).
PROJECT_CONFIG_FILE = "design.config.json"
# Without git, the File UI of a project are the files under its root except these directories (VCS metadata and
# the usual build and dependency output); with git, the files git lists (tracked, and untracked not ignored).
NO_GIT_SKIPPED_DIRS: frozenset[str] = frozenset({".git", "node_modules", "dist", "build", "out", ".next"})

# --- Story 5.1 (FR-53, AD-9) ------------------------------------------------------------------------------------------
# Framework globs of test and story files: defaults, not values of `excludeGlobs`, so leaving these files out is not a
# conformance gap (a repo glob is: `SCOPE_EXCLUDED`). Project-relative POSIX globs, `**` spans directories.
FRAMEWORK_TEST_STORY_GLOBS: tuple[str, ...] = ("**/*.test.*", "**/*.spec.*", "**/*.stories.*", "**/__tests__/**")
# Name of the App scope a config without `scopes` is read as (one implicit App scope from the alpha.1 keys).
IMPLICIT_APP_SCOPE_NAME = "default"
# `paths.root`: the project root. Each seeded file and the Baseline default to `<paths.root>/<name>` below; the three
# alpha.1 names keep the alpha.1 files where `init` drafted them.
DEFAULT_PATHS_ROOT = "."
DEFAULT_SEEDED_NAMES: dict[str, str] = {
    "exceptions": "governance/exceptions.json",
    "performanceBudget": "testing/performance-budget.json",
    "supportMatrix": "testing/support-matrix.json",
    "baseline": "governance/uxui-baseline.json",
    "tokenBridge": "governance/token-bridge.json",
}
# alpha.1 names of three `paths` keys (AD-9): read as those keys; both with other values is `CONFIG_INVALID`.
LEGACY_PATH_KEYS: dict[str, str] = {
    "performanceBudgetRef": "performanceBudget",
    "supportMatrixRef": "supportMatrix",
    "exceptionRegisterRef": "exceptions",
}
# Story 7.3a (FR-57): floor of `checks.<checkId>.minimum` (schema direction `min`), the highest `minimum` of the
# Framework's contrast pairs (4.5:1, WCAG AA normal text): a lower value would lower some pair's threshold (a test
# compares it with the Runtime's `tokens/contrast-pairs.json`).
CONTRAST_MINIMUM_FLOOR = 4.5
# Class-merge functions the JSX adapter always reads (Story 6.4); `adapterOptions.jsx.classMergeFunctions` only adds.
DEFAULT_CLASS_MERGE_FUNCTIONS: tuple[str, ...] = ("cn", "cva", "clsx", "twMerge")
# Story 6.9 (FR-25; audit CT-20): structural lengths no raw-length Issue names (the `.sr-only` pattern, full width,
# full viewport height: `100vh`, `100dvh`, `100svh` only (`100svh`: feedback on alpha.10, point 3; RSP-003 asks for it);
# `checks.raw-length-value.structuralValues` may only drop items (schema direction `subset`), never add one.
RAW_LENGTH_CHECK_KEY = "raw-length-value"
DEFAULT_STRUCTURAL_VALUES: tuple[str, ...] = ("0", "1px", "-1px", "100%", "100vh", "100dvh",
                                              "100svh")
# RSP-004, A11Y-003 (feedback on alpha.10, points 2, 3): Safari zooms into a field whose text is under 16px, so
# `font-size: max(16px, var(--ds-…))` keeps the token and the floor. The floor alone is no raw length there.
TOUCH_FONT_FLOORS: tuple[str, ...] = ("16px", "1rem")
# --- Story 6.3 (FR-22, AD-11): props of a JSX element the JSX Source adapter reads or counts ---------------------
# Class props: these names, or a name ending in `CLASS_PROP_SUFFIX`. Only `READ_CLASS_PROPS` are read (static class
# strings -> `class_token`); any other class prop (`classNames`, `iconClassName`) is counted as unanalyzed.
CLASS_PROP_NAMES: tuple[str, ...] = ("className", "class", "classNames")
CLASS_PROP_SUFFIX = "ClassName"
READ_CLASS_PROPS: tuple[str, ...] = ("className", "class")
# Props whose literal value is a CSS value of the property of the same name (`fill="#f00"` -> `fill: #f00`).
DESIGN_VALUE_PROPS: tuple[str, ...] = ("fill", "stroke", "color")
# Root identifiers of CSS-in-JS tags and calls (styled-components, emotion): `styled.div`, `styled(X)`, `css`, ...
CSS_IN_JS_ROOTS: tuple[str, ...] = ("styled", "css", "keyframes", "createGlobalStyle", "injectGlobal")
# Bounds of verify and of the git calls it makes (audit MV-15: alpha.1 gave its verifier 90 s; Story 3.5: alpha.1
# hard-coded 15 s for `git status`), and Backup slots `update` keeps (alpha.1 decision D-09, PRD FR-6).
DEFAULT_VERIFY_TIMEOUT_SECONDS = 90
DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS = 15
DEFAULT_BACKUP_RETENTION = 2
# Owner `init` writes when `--owner` is not given.
DEFAULT_OWNER = "Project Owner"

# --- Story 5.2 (FR-24; AD-9): stack detection and Profile signals -------------------------------------------------
# The Framework Profiles (`profiles/*.md`, the schema enum of `profiles`), in the order results list them.
FRAMEWORK_PROFILES: tuple[str, ...] = (
    "saas-erp-crm", "mobile-pos", "ecommerce", "booking-services", "landing-content", "ai-native",
)
PACKAGE_MANIFEST_FILE = "package.json"
PNPM_WORKSPACE_FILE = "pnpm-workspace.yaml"
SHADCN_MANIFEST_FILE = "components.json"
# Directories stack detection never enters (cut while walking, audit MV-11): dependency, build and cache output.
STACK_SCAN_SKIPPED_DIRS: frozenset[str] = frozenset({
    ".git", ".uxui", "node_modules", "vendor", "dist", "build", "out", ".next", ".nuxt", ".svelte-kit", ".turbo",
    "coverage", "storybook-static", "__pycache__", ".venv", "venv", "site-packages", ".tox", ".nox", ".pytest_cache",
    "Pods",
})
# A directory holding this file is a Python virtual environment whatever its name (`env`, `py311`); PEP 405.
VIRTUAL_ENV_MARKER_FILE = "pyvenv.cfg"
# `target` is build output next to one of these manifests (Rust, Maven); elsewhere it may be source (a "target" page).
BUILD_OUTPUT_DIR_MANIFESTS: dict[str, frozenset[str]] = {"target": frozenset({"Cargo.toml", "pom.xml"})}
# First-level directories that hold served assets, documents or tests: proposed as source roots of a package without
# `src/` only when no other directory holds File UI.
SECONDARY_SOURCE_DIRS: frozenset[str] = frozenset({"public", "static", "assets", "docs", "test", "tests", "e2e"})
# Time stack detection may take on the target monorepo (Story 5.2: about 18,000 source files, under 10 s); the
# benchmark test reads it here.
STACK_DETECTION_BUDGET_SECONDS = 10
# Kinds of Profile signal: a dependency of the App scope's nearest `package.json`, of the workspace root
# `package.json`, a glob over the App scope's project-relative file paths (routes), or a directory name on them.
SIGNAL_DEPENDENCY = "dependency"
SIGNAL_ROOT_DEPENDENCY = "root-dependency"
SIGNAL_ROUTE = "route"
SIGNAL_DIRECTORY = "directory"


class ProfileSignal(NamedTuple):
    kind: str
    value: str  # dependency name (`fnmatch` pattern), route glob, or directory path (one or more segments)
    profile: str


def _signals(profile: str, kind: str, *values: str) -> tuple[ProfileSignal, ...]:
    return tuple(ProfileSignal(kind, v, profile) for v in values)


# Signal -> Profile table (AD-9). A wrong detection is fixed here, never by a repo's config. The result only steers
# `context`, agent guidance and `doctor`: it never changes which Checks `verify` runs or its status.
PROFILE_SIGNALS: tuple[ProfileSignal, ...] = (
    *_signals("saas-erp-crm", SIGNAL_DEPENDENCY, "@tanstack/react-table", "ag-grid-react", "ag-grid-community",
              "@mui/x-data-grid", "react-admin", "@refinedev/core"),
    *_signals("saas-erp-crm", SIGNAL_ROOT_DEPENDENCY, "react-admin", "@refinedev/core"),
    *_signals("saas-erp-crm", SIGNAL_DIRECTORY, "erp", "crm", "admin"),
    *_signals("mobile-pos", SIGNAL_DEPENDENCY, "react-native", "expo", "@capacitor/core", "@ionic/react",
              "html5-qrcode", "@zxing/browser", "@zxing/library"),
    *_signals("mobile-pos", SIGNAL_ROOT_DEPENDENCY, "react-native", "expo"),
    *_signals("mobile-pos", SIGNAL_DIRECTORY, "pos"),
    *_signals("ecommerce", SIGNAL_DEPENDENCY, "@stripe/react-stripe-js", "@shopify/hydrogen",
              "@shopify/hydrogen-react", "@medusajs/medusa-js"),
    *_signals("ecommerce", SIGNAL_ROUTE, "**/app/**/checkout/**", "**/pages/**/checkout*", "**/app/**/cart/**",
              "**/pages/**/cart*"),
    *_signals("booking-services", SIGNAL_DEPENDENCY, "@fullcalendar/*", "react-big-calendar", "@calcom/embed-react"),
    *_signals("booking-services", SIGNAL_ROUTE, "**/app/**/booking/**", "**/pages/**/booking*",
              "**/app/**/appointments/**", "**/pages/**/appointments*"),
    *_signals("landing-content", SIGNAL_DEPENDENCY, "astro", "gatsby", "@next/mdx", "@mdx-js/react", "contentlayer"),
    *_signals("landing-content", SIGNAL_DIRECTORY, "landing"),
    *_signals("landing-content", SIGNAL_ROUTE, "**/app/**/blog/**", "**/pages/**/blog*"),
    *_signals("ai-native", SIGNAL_DEPENDENCY, "ai", "@ai-sdk/*", "openai", "@anthropic-ai/sdk", "langchain",
              "@langchain/*", "@copilotkit/*"),
    *_signals("ai-native", SIGNAL_ROUTE, "**/app/**/chat/**", "**/pages/**/chat*"),
)


def default_verify_workers() -> int:
    """`verify.workers` when the config does not say: the number of CPU cores (AD-24), at least 1."""
    return os.cpu_count() or 1


def default_agent_integration(*, hosts: list[str] | None = None, channel: str | None = None,
                              mcp_enabled: bool = False) -> dict[str, Any]:
    """`agentIntegration` with the alpha.1 defaults (`hooksEnabled` and `telemetry` off, MCP read-only)."""
    return {
        "hosts": list(hosts) if hosts is not None else list(DEFAULT_HOSTS),
        "discoveryMode": "project",
        "hooksEnabled": False,
        "telemetry": False,
        "channel": channel or DEFAULT_CHANNEL,
        "mcp": {
            "enabled": bool(mcp_enabled),
            "mode": "read-only",
        },
    }

# Generated roots `init` proposes (alpha.1: `vendor`, which holds the Runtime). The seed keeps only those that exist in
# the repo (`context.detect_stack` `suggestedGeneratedRoots`): verify stops with `MISSING_PATH` on a missing root.
SEEDED_GENERATED_ROOTS: tuple[str, ...] = ("vendor",)


def build_default_config(
    *,
    product: str,
    owner: str,
    platform: str = "web",
    profiles: list[str] | None = None,
    tier: str = "standard",
    hosts: list[str] | None = None,
    source_roots: list[str] | None = None,
    adapters: list[str] | None = None,
    scopes: list[dict[str, Any]] | None = None,
    generated_roots: list[str] | None = None,
    channel: str | None = None,
    mcp_enabled: bool = False,
    schemas: Mapping[int, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """The config `init` creates. Story 2.12 (AD-9): no `rulebookVersion`, `packagePath`, `packageManifestSha256`;
    version and Pin live in the Lock only. Story 5.3: `adapters` (None: `css-html`) and `scopes` (None or empty: no
    `scopes` key, one implicit App scope) come from the stack proposal `context` builds. `generated_roots` (None: the
    alpha.1 `vendor`): the seed lists only the generated roots that exist in the repo, as verify refuses a missing one."""
    is_no_ui = platform == "no-ui"
    cfg: dict[str, Any] = {
        "schemaVersion": 2,
        "product": product,
        "owner": owner,
        "status": "draft",
        "tier": tier,
        "platform": platform,
        "profiles": [] if is_no_ui else (profiles or ["saas-erp-crm"]),
        "sourceRoots": [] if is_no_ui else (source_roots or ["src"]),
        "generatedRoots": list(generated_roots) if generated_roots is not None else list(SEEDED_GENERATED_ROOTS),
        "modes": {
            "brands": ["default"],
            "densities": ["comfortable", "compact"],
            "themes": ["light", "dark"],
        },
        "adapters": [] if is_no_ui else (list(adapters) if adapters is not None else ["css-html"]),
        "accessibility": {
            "target": "not-applicable" if is_no_ui else "WCAG-2.2-AA",
            "scope": ["no-ui-backend-only"] if is_no_ui else ["primary-web-surfaces"],
        },
        "performanceBudgetRef": "testing/performance-budget.json",
        "supportMatrixRef": "testing/support-matrix.json",
        "exceptionRegisterRef": "governance/exceptions.json",
        "agentIntegration": default_agent_integration(hosts=hosts, channel=channel, mcp_enabled=mcp_enabled),
    }
    if scopes and not is_no_ui:
        cfg["scopes"] = [dict(s) for s in scopes]
    errs = validate_design_config(cfg, schemas=schemas)
    require(not errs, "Generated default config invalid: " + "; ".join(errs))
    return cfg


# Default of every key of the v2 schema, by key path (`a.b`; `[]` an array item; `*` any Check ID). `None`: the key is
# absent unless declared (the alpha.1 Pin fields; `product`, which `init` derives from the project directory name;
# `configPath`, which adds no Tailwind config candidate; a disabled Check's `reason` and `replacedBy`, Story 5.5;
# `workers`, resolved by `default_verify_workers`). A key of an App scope defaults to the root key of the same name, then to this table (Story 5.1). tests/config checks every key
# of the schema is here, except the keys an array item must declare (`scopes[].name`, `projectRules[].*`).
_AI = default_agent_integration()
CONFIG_KEY_DEFAULTS: dict[str, Any] = {
    "schemaVersion": 2, "rulebookVersion": None, "packagePath": None, "packageManifestSha256": None,
    "product": None, "owner": DEFAULT_OWNER, "status": "draft", "tier": "standard", "platform": "web",
    "profiles": [], "sourceRoots": ["src"], "generatedRoots": list(SEEDED_GENERATED_ROOTS), "excludeGlobs": [], "adapters": ["css-html"],
    "modes": {"brands": ["default"], "densities": ["comfortable", "compact"], "themes": ["light", "dark"]},
    "modes.themes": ["light", "dark"], "modes.densities": ["comfortable", "compact"], "modes.brands": ["default"],
    "modes.preset": "default",
    "accessibility": {"target": "WCAG-2.2-AA", "scope": ["primary-web-surfaces"]},
    "accessibility.target": "WCAG-2.2-AA", "accessibility.scope": ["primary-web-surfaces"],
    **{legacy: DEFAULT_SEEDED_NAMES[key] for legacy, key in LEGACY_PATH_KEYS.items()},
    "paths": {"root": DEFAULT_PATHS_ROOT, **DEFAULT_SEEDED_NAMES}, "paths.root": DEFAULT_PATHS_ROOT,
    **{f"paths.{key}": name for key, name in DEFAULT_SEEDED_NAMES.items()},
    "projectRules": [],
    "scopes": [], "scopes[].sourceRoots": ["src"], "scopes[].profiles": [], "scopes[].adapters": ["css-html"],
    "scopes[].inScope": True, "scopes[].outOfScopeReason": None, "scopes[].excludeGlobs": [],
    "scopes[].modes": {"brands": ["default"], "densities": ["comfortable", "compact"], "themes": ["light", "dark"]},
    "scopes[].modes.themes": ["light", "dark"], "scopes[].modes.densities": ["comfortable", "compact"],
    "scopes[].modes.brands": ["default"], "scopes[].modes.preset": "default",
    "iconSet": None, "iconSet.name": None, "iconSet.version": None, "iconSet.license": None, "iconSet.paths": [],
    "adapterOptions": {}, "adapterOptions.jsx": {}, "adapterOptions.tailwind": {},
    "adapterOptions.jsx.classMergeFunctions": list(DEFAULT_CLASS_MERGE_FUNCTIONS),
    "adapterOptions.tailwind.configPath": None,
    "scopes[].adapterOptions": {}, "scopes[].adapterOptions.tailwind": {},  # Story 6.7
    "scopes[].adapterOptions.tailwind.configPath": None,
    "checks": {}, "checks.*": {}, "checks.*.enabled": True, "checks.*.reason": None, "checks.*.replacedBy": None,
    "scopes[].checks": {}, "scopes[].checks.*": {}, "scopes[].checks.*.enabled": True,  # Story 5.5
    "scopes[].checks.*.reason": None, "scopes[].checks.*.replacedBy": None,
    **{f"{p}checks.{RAW_LENGTH_CHECK_KEY}{k}": v for p in ("", "scopes[].")  # Story 6.9
       for k, v in (("", {}), (".structuralValues", list(DEFAULT_STRUCTURAL_VALUES)))},
    "checks.*.minimum": CONTRAST_MINIMUM_FLOOR, "scopes[].checks.*.minimum": CONTRAST_MINIMUM_FLOOR,  # Story 7.3a
    "verify": {}, "verify.timeoutSeconds": DEFAULT_VERIFY_TIMEOUT_SECONDS,
    "verify.gitTimeoutSeconds": DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, "verify.workers": None,
    "lifecycle": {}, "lifecycle.backupRetention": DEFAULT_BACKUP_RETENTION,
    "agentIntegration": _AI, **{f"agentIntegration.{k}": v for k, v in _AI.items()},
    **{f"agentIntegration.mcp.{k}": v for k, v in _AI["mcp"].items()},
}
