# uxui_cli/tokens — token model, outputs, contrast

Story 1.2b (FR-19; AD-1, AD-2, AD-14, AD-15, AD-22, AD-25). Domain foundation package.

## Imports (AD-1)

- May import: `kernel` and `frameworkdata` (barrels only), `config` (barrel; spine edge `tokens → config`).
- Imported by: `cli`, `mcp`, `verify`, `context`, `release`, `tools/` — always through this barrel.
- Never imports `tools/`.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel. Import only from here: `from uxui_cli.tokens import ...`. |
| `model.py` | Pure DTCG subset model: `flatten`, `valid_value`, `resolve` (aliases), `check_layers`, `css_name`. |
| `sources.py` | Read a token directory: `get_base`, `catalog` (mode axes), `overlays`, `combinations`. |
| `presets.py` | Visual presets (`tokens/presets/<name>/`): `preset_catalog`, `preset_names`, `preset_base_and_overlays`, `build_preset_css` (scoped delta `preset.css`), `build_all_preset_outputs`, `verify_presets` (all 12 modes × WCAG contrast). |
| `css.py` | `css_val`, `block`, `build_outputs` (tokens.json, tokens.css, runtime.css, tokens.bundle.json, preset delta CSS); Story 8.5: `resolved_bundle(token_dir, version=)` (the bundle structure in memory), `BUNDLE_FILE`. |
| `wcag.py` | WCAG `lum`, `ratio`, and `contrast` (declared pair policy over every mode combination); per mode also the text role order, primary text on glass over black and white, a visible hover, a visible subtle ground (ADR 0004) and `check_control_box`. |
| `control_box.py` | ADR 0003: `check_control_box(mode, res)`, called by `contrast` per mode and preset: line of control text + padding + border <= size token, fine and coarse pointer. |
| `export_set.py` | Story 6.8: `TokenSet` (semantic paths, `$type`, CSS value per mode), `token_set_from_dir`, `token_set_from_runtime` (pinned Runtime bytes). |
| `tailwind.py`, `ts_module.py` | Story 6.8: Tailwind role table (`TAILWIND_ROLES`, `theme_entries`), `render_tailwind_v3` (preset, `var(--ds-…)`), `render_tailwind_v4` (`@theme inline`), `render_ts` (typed constants). |
| `export.py` | Story 6.8: `export_files(tokens, format, out_dir)` (pure file set of `uxui tokens export`; `lifecycle` writes it), `sample_exports` (AD-15 samples for `tools/build_tokens.py`), `is_framework_token_file(path, bytes, runtime)` (trusted Lock + in-memory rebuild only; never the manifest; Story 6.9b). 6.8 follow-up: `runtime_export_variants(runtime_dir)` (format → preset → text; rollback renders exports from the slot's Runtime in their own preset, A6-R1) and `runtime_export_hashes(runtime_dir)` (recovery's proof for an export file); `cli` passes them to `lifecycle`. |
| `bridge.py`, `token-bridge.schema.json` | Story 7.1a (FR-51; AD-14, AD-22): the Token bridge format (`schemaVersion` 1), `seed_token_bridge` (the file `init` seeds; `cli` passes it to `lifecycle`), `bridge_digest` (SHA-256 of the five parts), `approval_problems` (`APPROVAL_DETAILS` order), `framework_roles`, `token_bridge_errors`, `load_token_bridge` → `TokenBridge` (`TOKEN_BRIDGE_INVALID`, every entry in `tokenBridgeErrors`). 7.2 follow-up: `scopes[i].tokenSources` (`scope_sources`, `scope_reads`, `sources_of`) names token files an App scope reads from another App scope (a monorepo's shared package); explicit only, no workspace dependency graph. Pure: verify reads the file, never this package. |
| `color_functions.py`, `color_spaces.py`, `color_names.py`, `color_mix.py` | Audit 2026-12-22 item 27 (CSS Color 4 and 5): what `color_value.py` reads besides hex: the color functions, their space conversions, the named colors, `mix_weights` (also used by `verify/contrast_value.py`). `hwb()`, `lab()`, `lch()`, `oklab()`, `color(srgb/srgb-linear/display-p3)` and `color-mix(in srgb)`: outside the sRGB gamut, in another space or nested = no color, never a guess. |
| `color_value.py`, `consumer_values.py`, `cascade.py`, `bridge_types.py` | Story 7.2 (FR-51; AD-14): `parse_color` / `value_kind` (sRGB of hex, `rgb()`, `hsl()`, bare HSL channels, `oklch()`; numbers too large to compute with: no color; `color` / `dimension`); `resolve_scope_tokens(bridge, TokenSourceFacts..., app_scope)` → `ScopeTokens` (`value(name, theme, density)`: App scope layering, theme/density slots, `cascade.py`: selectors compared in one form (`canonical_selector`), the winner by `!important`, `@layer`, source order (layers whose order is not known: unresolved), `var()` chains, cycles and undefined tokens unresolved with a reason; memo of values and path-independent failures; chains past `MAX_VAR_DEPTH`, values past `MAX_RESOLVED_LENGTH` and lookups past `MAX_RESOLVE_STEPS` unresolved (follow-ups, DoS); `undeclared` selectors); `bridge_type_errors` (role `$type` vs resolved kind → `TOKEN_BRIDGE_INVALID` entries). Input is facts only, never a file; a `TokenSourceFacts.refused` file (`verify` could not read it) leaves every token of the App scopes reading it unresolved. |
| `pair_contrast.py` | Story 7.3a (FR-57; AD-14): `contrast_pairs` (Runtime `contrast-pairs.json` → `ContrastPair`), `required_roles`, `role_tokens`, `missing_roles`, `blend`, `contrast_ratio`, `evaluate_scope(ScopeTokens, mapping, pairs, minimum)` → `ScopeContrast` (Story 7.6a: `by_theme` counts; per theme, default density: every token combination of a pair whose roles are mapped and resolve to colors; translucent backgrounds composited on `semantic.color.bg.page`; threshold = max(pair minimum, config minimum)). `bridge.document_mapping` (effective mapping of an unvalidated document, for `doctor`). |
| `role_colors.py` | Story 7.3b (FR-57; AD-14): `framework_colors(token_dir, *, brands=None, preset=None)` — theme (or `brand/theme` when multi-brand) → `--ds-*` name → (semantic role, sRGB) of every `semantic.color.*` role and `component.*` color alias for per-use contrast Checks. |
| `summary.py` | Story 4.1b: `TokensRequest`, `run_tokens` (service of MCP `uxui_tokens`, no CLI command), `tokens_summary(runtime_root)` (modes, contrast pair count, bundle keys; alpha.1 `mcp_server._tokens_summary`). Story 8.5: `bundleKeys` come from `resolved_bundle` on the Runtime's token sources (`materialized("tokens/")`); no code opens `tokens.bundle.json`. |

## Rules

- Every function that reads files takes the token directory (`token_dir`) as a parameter. No
  function locates the Framework root (`FRAMEWORK_ROOT`, `find_repo_root`) or reads `tools/common.py`.
- `build_outputs(token_dir, version=...)`: the caller passes the version to stamp into the bundle.
- Errors are `UxuiError` subclasses (`InvalidError`, path errors from `kernel.source_inside`). Message
  text is the alpha.1 text verbatim; the negative regression suite (`tools/mutation_tests.py`) matches on it.
- JSON source files are read with `kernel.load_source_json` (alpha.1 error text), not `load_json`.
- `tokens` never reads files of a Consumer repo (AD-14); callers pass facts in. `run_tokens` reads only Framework
  token data of the project's Runtime (`frameworkdata.open_runtime`, Story 3.3; bundled copy per missing file);
  its `project` is the root as given (MCP passes the root it resolved), never located here.
- Story 8.5 (FR-31): `tokens.bundle.json` is a source-tree output only (`release.SOURCE_ONLY_FILES`); the Runtime never
  ships it. `tools/browser_smoke.py` and `tools/mutation_tests.py` resolve modes with `resolved_bundle`.
- `tools/build_tokens.py` is a thin shell over this barrel (arguments, call, write files).
- Files ≤ 300 lines; this file ≤ 150 lines.
