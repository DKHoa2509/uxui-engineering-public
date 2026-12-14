# uxui_cli/config — design.config.json schema, defaults, alpha.1 conversion

Story 2.1b (FR-8; AD-1, AD-9). Replaces the flat `uxui_cli/migration.py` (deleted).
Story 2.12 (FR-8, FR-9; AD-9, AD-25; LC-11, LC-14): the config is the one source of Hosts and Channel, read in memory only.
Story 5.1 (FR-53; AD-9, AD-22, AD-1, AD-10): App scopes, `paths`, `projectRules`, `adapterOptions`, `checks`,
`excludeGlobs`, `verify.workers`; key kinds in the schema; the pure App scope assignment and File UI selection.

## Imports (AD-1)

- Imports only `kernel` and `frameworkdata` (barrels); third-party: `jsonschema`, `yaml` (Story 5.2: `pnpm-workspace.yaml`).
- Imported by `lifecycle`, `context`, `verify` (Story 3.4a; later `tokens`) only through this barrel.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel. Import only from here: `from uxui_cli.config import ...`. |
| `schema.py` | `SCHEMA_FILES`, `load_schema(schema_version)` (Framework data via `frameworkdata.framework_file`), `load_schemas()` (all of them, Story 2.2), `validate_design_config(cfg, schemas=None)` → error strings. |
| `defaults.py` | The one defaults module: `DEFAULT_HOSTS`, `DEFAULT_CHANNEL`, `default_agent_integration`, `build_default_config(...)` (the config `init` writes when none exists; no `rulebookVersion`/Pin fields). Review H-3 (AD-9, PRD §3): `UI_FILE_SUFFIXES` (the Framework File UI suffix list; no config key shortens it; `.svg` is an asset, `SVG_ASSET_SUFFIX`, counted by `ui_selection.svg_asset_count` for the Envelope `svgAssetCount`), `SOURCE_ADAPTER_SUFFIXES` (Story 6.2: `css-html` `.css`/`.html`/`.htm`, `jsx` `.tsx`/`.jsx`/`.js`/`.mjs`/`.cjs`), `PROJECT_CONFIG_FILE`, `NO_GIT_SKIPPED_DIRS`. Story 5.2: `FRAMEWORK_PROFILES`, `PROFILE_SIGNALS` (signal → Profile table; a wrong detection is fixed here, never by repo config), `STACK_SCAN_SKIPPED_DIRS`, `STACK_DETECTION_BUDGET_SECONDS`. |
| `sweep_defaults.py` | Story 6.9b (AD-9, AD-11): the lists of `raw-literal-sweep`, read by `verify.sweep` only through this barrel and never shortened by a config key: `SWEEP_CODE_SUFFIXES` (`.js`/`.mjs`/`.cjs`/`.ts`/`.mts`/`.cts`), `SWEEP_SUFFIXES` (plus every File UI suffix; no `.svg`), `SWEEP_CONFIG_NAME_PREFIXES` (`tailwind.config.`, `postcss.config.`), CSS properties (`CSS_PROPERTY_NAMES`, colour and length ones), `CSS_NAMED_COLORS` (CSS Color 4) without `NOT_COLOR_KEYWORDS`, style prop names, theme/style factory functions, template tags, `NOT_COLOR_ATTRIBUTES`, `STYLE_SYSTEM_SPACING_KEYS` (style system → theme spacing keys). |
| `migrate.py` | Story 2.12: `ensure_config_object` (not a JSON object → `CONFIG_INVALID`, exit 2), `convert_config(cfg)` → (schema 2 form, notes): in memory only, input never changed; drops `LEGACY_PIN_FIELDS` (`rulebookVersion`, `packageManifestSha256`, `packagePath`), fills a missing or partial `agentIntegration` from the defaults. |
| `agent_integration.py` | Story 2.12: `config_hosts`, `config_channel` (of a converted config), `refuse_source_flags` (`--agents`/`--channel` on a repo with a config → `CONFIG_IS_SOURCE`, exit 2, Envelope field `configKeys`: `HOSTS_CONFIG_KEY` / `CHANNEL_CONFIG_KEY`). |
| `lifecycle_settings.py` | Story 2.9 (FR-6): `backup_retention(cfg)` reads `lifecycle.backupRetention` (v2 schema, integer ≥ 1, default `DEFAULT_BACKUP_RETENTION` = 2, D-09); a bad value raises `CONFIG_INVALID`. `lifecycle`'s `update` planner reads it only through this barrel. |
| `check_settings.py` | Story 5.5 (FR-54): `disabled_checks(cfg)` — per App scope, the `DisabledCheck`s (`check_id`, `reason`, `replaced_by`) of `checks.<checkId>.enabled: false`; root `checks` merged with `scopes[i].checks` per Check ID (the App scope entry wins). Story 6.9: `structural_values(cfg)` — per App scope, `checks.raw-length-value.structuralValues` (default `DEFAULT_STRUCTURAL_VALUES`; schema direction `subset`, so a value outside the default is `CONFIG_INVALID` naming it). Story 7.3a: `check_minimum.py` — `check_minimums(cfg, check_id)` → App scope → `checks.<id>.minimum` (scope wins; None unset); floor `defaults.CONTRAST_MINIMUM_FLOOR` (4.5, the highest pair minimum; lower is `CONFIG_INVALID` by `x-uxui-direction` `min`). |
| `param_direction.py` | Story 5.5 (AD-9): `looser_parameter_errors` — a parameter value looser than its `CONFIG_KEY_DEFAULTS` default (`x-uxui-direction` `min`/`max`/`subset`; `superset` never) is a load error naming the JSON Pointer and the default; `scopes[i]` keys fall back to the root default. |
| `load.py` | Story 5.1: `check_config` / `config_load_errors` — the load checks of every command: schema errors, then `scope_errors` (two App scopes with one name or one `sourceRoots` element) and `paths_settings.path_conflicts`; `config_invalid` builds `CONFIG_INVALID` (exit 2) with the Envelope field `configPaths` (JSON Pointers, `schema.json_pointer`; a missing or unknown key points at that key). `convert_config` runs it, so `init`/`update`/`rollback`, `verify` (`run.py`) and `uxui context` stop on it. |
| `scopes.py` | Story 5.1: `AppScope`, `app_scopes(cfg)` (`scopes`, else one implicit scope `IMPLICIT_APP_SCOPE_NAME` from `sourceRoots`/`profiles`/`adapters`; a `scopes[i]` key wins, else root key, else `CONFIG_KEY_DEFAULTS`), pure `assign_app_scope(path, scopes)` (longest `sourceRoots` element), `normalize_root`. |
| `paths_settings.py` | Story 5.1: `config_path(cfg, key)` / `config_paths` — `paths.<key>`, else its alpha.1 `*Ref` name (`LEGACY_PATH_KEYS`), else `<paths.root>/<DEFAULT_SEEDED_NAMES[key]>`; `path_conflicts`. |
| `ui_selection.py` | Story 5.1: pure `select_ui_files(project_paths, cfg, trusted_lock=)` → `UiSelection` (per App scope: File UI, by enabled Source adapter, `UNSUPPORTED`, `excluded_count`; `uncovered` by `SCOPE_EXCLUDED` detail code: `runtime-dir-without-lock`, `generated-root`, `outside-source-roots`, `out-of-scope-app` (`OUT_OF_SCOPE_APP`, the spine AD-5 name), `exclude-glob`, Story 6.2 `submodule` (`nested_repos=`: one entry per directory); `framework_excluded`: Framework test/story globs, not a gap). Story 5.4: `placement(rel, scopes, generated, trusted_lock=)` → `Placement` (App scope holding a path and its detail code, or a runtime-dir skip), the one placement rule `select_ui_files` and the verify engine share; `generated_roots(cfg)`. The `verify` engine applies it (Story 5.4), `context` counts with it; neither imports the other. perf: `Placer` — `placement` remembered per path for one run (`select_ui_files(placer=, reached=)` take the caller's own). |
| `globs.py` | Story 5.1: `glob_matches` — whole-path match of project-relative POSIX paths, `**` spans directories. Story 5.2: `compile_glob` / `path_matches`, the same semantics as one regex. perf: `glob_matches` answers literal patterns by parts and bracket-free ones through `compile_glob` (same results as `_match`; split paths memoized). |
| `workspaces.py` | Story 5.2 (FR-24; AD-9): pure `workspace_patterns(root_manifest, pnpm_workspace_text)` (`pnpm-workspace.yaml` first, then `package.json#workspaces`; bad YAML → `InvalidError`) and `list_workspaces(patterns, manifests)` → `Workspace(name, path)`. `context` stack detection and `verify` (Story 6.7) call it. |
| `profile_detection.py` | Story 5.2 (AD-9): pure `detect_profiles(source_roots, scope_paths, workspaces=, manifests=)` → `ProfileDetection` (`detectedProfiles`, `profileDetection` `signals`/`none`, `profileSignals`) from `defaults.PROFILE_SIGNALS`; dependency of the App scope's workspace or nearest `package.json`, root dependency, route glob relative to the `sourceRoots` element, directory on project paths. `context`, `doctor`, verify Envelope (5.4) call it; never changes Checks or status. Story 5.4: `profiles_by_app_scope(cfg, project_paths, workspaces=, manifests=)` — one report item per App scope (`name`, `sourceRoots`, detection fields), shared by `context` and the verify Envelope. |
| `import_reach.py` | Story 6.2 (FR-22; AD-9): pure `imported_framework_files(imports)` — Framework test/story glob files a file outside the globs imports, directly or through other glob files (`ImportGraph`: resolved project paths); `select_ui_files(imports=)` takes them as File UI. The verify engine builds the graph (`verify.import_graph`, wired); `unknown_imports=True` (graph not known) takes every glob file as File UI. |
| `adapter_fit.py` | Story 5.3 (FR-24; E2E-03): pure `usable_adapters(suffixes)` (installed Source adapters reading at least one suffix, `SOURCE_ADAPTER_SUFFIXES` order), `unsupported_suffixes(suffixes)`. `context` seeds `init` App scopes with them. `build_default_config` takes `adapters=` / `scopes=` (Story 5.3); schema key `scopes[].outOfScopeReason` (operational). |
| `adapter_options.py` | Story 6.4 (FR-22): `class_merge_functions(cfg)` — `DEFAULT_CLASS_MERGE_FUNCTIONS` plus `adapterOptions.jsx.classMergeFunctions` (union, schema direction `superset`: a default is never removed); a bad value raises `CONFIG_INVALID`. |
| `verify_settings.py` | Story 3.4a: `verify_timeout_seconds(cfg)` reads `verify.timeoutSeconds` (v2 schema, integer ≥ 1, default `DEFAULT_VERIFY_TIMEOUT_SECONDS` = 90); a bad value raises `CONFIG_INVALID`. Story 3.5: `verify_git_timeout_seconds(cfg)` reads `verify.gitTimeoutSeconds` the same way (default `DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS` = 15). Story 5.1: `verify_workers(cfg)` (`verify.workers`, default the CPU cores, AD-24). `verify` reads them only through this barrel. |

## Rules

- Story 2.1b moved alpha.1 code unchanged. Story 2.12 (AD-9): the config is `seeded`: no write command writes it
  after `init` creates it; conversion is in memory only; the three alpha.1 Pin fields are read by nothing (the Lock
  holds version and Pin). Channel in the config is the one the Channel check applies; it never enters the Lock.
- Pure functions: no file writes. Schemas are read only through `frameworkdata`. `validate_design_config`,
  `convert_config` and `build_default_config` take `schemas=` (from `load_schemas`) so the `lifecycle`
  planner runs them without IO (Story 2.2, AD-6); without it they read the schema.
- Adding a config key means editing the schema with a test (AD-9). Story 5.1: every key of
  `schemas/design.config.v2.schema.json` declares `x-uxui-kind` (`scope`, `gap`, `parameter`, `operational`) and
  `x-uxui-why` (why it never loses an Issue); a Check/adapter parameter also `x-uxui-direction` (`min`, `max`,
  `subset`, `superset`); every key has a default in `defaults.CONFIG_KEY_DEFAULTS` (one defaults module, also the
  verify/lifecycle defaults); `profiles` items are the Framework Profile names; root `tokenBridge`, `baseline`, `mcp`
  are refused. Scope-defining keys only narrow what is checked and every File UI they leave out is `SCOPE_EXCLUDED`;
  no key sets a threshold of unchecked files. The alpha.1 `*Ref` keys left `required`.
- Story 5.5 (FR-54): `checks.<checkId>` (root and `scopes[i]`, same schema) with `enabled: false` needs `reason` and
  `replacedBy` (schema `if`/`then`, else `CONFIG_INVALID`); `verify` turns it into `CHECKS_DISABLED`, never a Profile.
  `config_load_errors` adds `looser_parameter_errors`: only stricter parameter values load (root, `scopes[i]`,
  `--config`). R2 Checks have no parameter yet (TR-14 closed only for «thresholds read from config»).
- Files ≤ 300 lines; this file ≤ 150 lines.

Tests: `tests/stack/` (Story 5.2: workspaces, golden Profile detection), `tests/config/` (Story 5.1: schema keys and kinds, load, App scope assignment, File UI selection, CLI `CONFIG_INVALID`), `tests/test_config_is_source.py`, `tests/test_config_is_source_baseline.py` (Story 2.12; LC-11, LC-14), `tests/test_verify_timeout.py` (Story 3.4a), `tests/test_lifecycle_backup_slots.py` (Story 2.9), `tests/test_hosts_config_move.py`, `tests/test_v4_lifecycle.py`, `tests/test_v4_recovery.py`.
