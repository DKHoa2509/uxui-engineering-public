"""Story 6.7 (FR-23; AD-1, AD-2, AD-9, AD-11): the static reader of Tailwind configs, on in-memory projects.

- AC 1: `tailwind.config.ts` with `presets: [sharedPreset]` from `../../packages/ui/tailwind.preset.js`; the preset's
  `hsl(var(--primary) / <alpha-value>)` and the app's `chart.1` give `var(--primary)` / `var(--chart-1)`; the app
  overrides the preset; `bg-primary/10` keeps `alpha` 0.1.
- AC 2: `@repo/ui/tailwind.preset` resolves through the workspaces of `pnpm-workspace.yaml` (Story 5.2), suffixes tried;
  a specifier no workspace matches is listed with its reason.
- AC 3: `colors: makeColors()`, a spread of an unknown value and `plugins` are listed by key path with a reason;
  their kinds: `theme.colors` -> color, `theme.spacing` -> length, `plugins` -> none.
- AC 6: v4 `@theme` (`--color-primary`), `prefix(tw)`, the `postcss.config.*` forms and `@config`.
"""
from __future__ import annotations

import json
from collections.abc import Mapping

from uxui_cli.config import list_workspaces, workspace_patterns
from uxui_cli.verify import ModuleReader, ScopeTailwind, resolve_class, scope_tailwind

PRESET = ("module.exports = {\n  theme: { extend: { colors: {\n"
          "    primary: 'hsl(var(--primary) / <alpha-value>)',\n    chart: { 1: 'hsl(var(--old) / <alpha-value>)' },\n"
          "  } } },\n};\n")
APP_TS = ("import type { Config } from 'tailwindcss';\nimport sharedPreset from '../../packages/ui/tailwind.preset.js';\n"
          "export default {\n  presets: [sharedPreset],\n  content: ['./src/**/*.tsx'],\n"
          "  theme: { extend: { colors: { chart: { 1: 'hsl(var(--chart-1) / <alpha-value>)' } } } },\n"
          "} satisfies Config;\n")
ROOTS = ("apps/web/src",)


def _scope(files: Mapping[str, str], roots: tuple[str, ...] = ROOTS, css: tuple[str, ...] = (),
           extra: tuple[str, ...] = ()) -> ScopeTailwind:
    manifests = {}
    for rel, text in files.items():
        if rel.endswith("package.json"):
            parent = rel.rpartition("/")[0] or "."
            manifests[parent] = json.loads(text)
    workspaces = list_workspaces(workspace_patterns(manifests.get("."), files.get("pnpm-workspace.yaml")), manifests)
    reader = ModuleReader(frozenset(files), files.get, workspaces)
    return scope_tailwind(roots, css, frozenset(files), reader, extra)


def _decl(scope: ScopeTailwind, raw: str) -> tuple[tuple[str, str], ...] | None:
    found = tuple(dict.fromkeys(d for t in scope.themes for d in (resolve_class(raw, t).declarations or ())))
    return found or None


# --- AC 1 -----------------------------------------------------------------------------------------------------

def test_story_6_7_preset_and_app_colors_resolve_to_var() -> None:
    scope = _scope({"apps/web/tailwind.config.ts": APP_TS, "packages/ui/tailwind.preset.js": PRESET})
    assert scope.config_paths == ("apps/web/tailwind.config.ts",)
    (theme,) = scope.themes
    assert theme.scales["colors"]["primary"] == "hsl(var(--primary) / <alpha-value>)"
    assert theme.scales["colors"]["chart-1"] == "hsl(var(--chart-1) / <alpha-value>)"  # the app overrides the preset
    assert _decl(scope, "bg-primary") == (("background-color", "var(--primary)"),)
    assert _decl(scope, "text-chart-1") == (("color", "var(--chart-1)"),)
    alpha = resolve_class("bg-primary/10", theme)
    assert alpha.declarations == (("background-color", "var(--primary)"),) and alpha.alpha == 0.1
    assert scope.unresolved == () and scope.kinds == frozenset()


def test_story_6_7_default_values_stay_raw() -> None:
    scope = _scope({"apps/web/tailwind.config.ts": APP_TS, "packages/ui/tailwind.preset.js": PRESET})
    assert _decl(scope, "bg-red-500") == (("background-color", "#ef4444"),)
    assert _decl(scope, "p-4") == (("padding", "1rem"),)
    assert _decl(scope, "text-sm") == (("font-size", "0.875rem"),)
    assert resolve_class("bg-brand-ink", scope.themes[0]).unresolved
    assert not resolve_class("animate-wiggle-x", scope.themes[0]).unresolved


def test_story_6_7_no_candidate_reads_the_v3_defaults() -> None:
    scope = _scope({"apps/web/src/a.tsx": ""})
    assert scope.config_paths == () and len(scope.themes) == 1
    assert _decl(scope, "p-4") == (("padding", "1rem"),)


# --- AC 2 -----------------------------------------------------------------------------------------------------

WORKSPACE = {"pnpm-workspace.yaml": "packages:\n  - 'packages/*'\n  - 'apps/*'\n", "package.json": "{}",
             "packages/ui/package.json": '{"name": "@repo/ui"}', "apps/web/package.json": '{"name": "web"}',
             "packages/ui/tailwind.preset.mjs": PRESET.replace("module.exports =", "export default")}


def test_story_6_7_workspace_preset_resolves_by_package_name() -> None:
    app = APP_TS.replace("'../../packages/ui/tailwind.preset.js'", "'@repo/ui/tailwind.preset'")
    scope = _scope({**WORKSPACE, "apps/web/tailwind.config.ts": app})
    assert _decl(scope, "bg-primary") == (("background-color", "var(--primary)"),)
    assert scope.unresolved == ()


def test_story_6_7_unknown_specifier_is_listed_not_guessed() -> None:
    app = APP_TS.replace("'../../packages/ui/tailwind.preset.js'", "'@acme/missing-preset'")
    scope = _scope({**WORKSPACE, "apps/web/tailwind.config.ts": app})
    (part,) = scope.unresolved
    assert (part.file, part.key_path) == ("apps/web/tailwind.config.ts", "presets")
    assert "'@acme/missing-preset' matches no workspace" in part.reason
    assert resolve_class("bg-primary", scope.themes[0]).unresolved  # nothing guessed


# --- AC 3 -----------------------------------------------------------------------------------------------------

UNREAD = ("const plugin = require('tailwindcss/plugin');\nconst animate = require('tailwindcss-animate');\n"
          "module.exports = {\n  theme: {\n    colors: makeColors(),\n    spacing: { ...scale, 13: '13px' },\n"
          "    extend: { colors: { brand: `#${hex}` } },\n  },\n"
          "  plugins: [animate, plugin(({ addVariant }) => addVariant('x', '&'))],\n};\n")


def test_story_6_7_parts_not_static_are_listed_by_key_path() -> None:
    scope = _scope({"apps/web/tailwind.config.js": UNREAD})
    got = [(p.key_path, p.reason, sorted(p.kinds)) for p in scope.unresolved]
    assert ("theme.colors", "call", ["color"]) in got
    assert ("theme.spacing", "identifier scale not bound to a static value", ["length"]) in got
    assert ("theme.extend.colors.brand", "template with substitution", ["color"]) in got
    assert [k for k in got if k[0] == "plugins"] == [("plugins", k[1], []) for k in got if k[0] == "plugins"]
    assert len([k for k in got if k[0] == "plugins"]) == 2
    assert scope.kinds == frozenset({"color", "length"})
    assert _decl(scope, "p-13") == (("padding", "13px"),)  # the static part of the spread object is still read


def test_story_6_7_a_config_that_is_not_an_object_hides_every_section() -> None:
    scope = _scope({"apps/web/tailwind.config.js": "module.exports = makeConfig();\n"})
    assert [(p.key_path, p.reason) for p in scope.unresolved] == [("", "call")]
    assert scope.kinds == frozenset({"color", "length"})


# --- AC 6 -----------------------------------------------------------------------------------------------------

V4_CSS = ('@import "tailwindcss" prefix(tw);\n@theme {\n  --color-primary: var(--ds-semantic-color-action-primary);\n'
          "  --color-brand: #ff0000;\n}\n")


def test_story_6_7_v4_theme_of_css() -> None:
    scope = _scope({"apps/web/src/app.css": V4_CSS}, css=("apps/web/src/app.css",))
    assert scope.config_paths == ("apps/web/src/app.css",)
    (theme,) = scope.themes
    assert theme.major == 4 and theme.prefix == "tw"
    assert resolve_class("tw:bg-primary", theme).declarations == (
        ("background-color", "var(--ds-semantic-color-action-primary)"),)
    assert resolve_class("tw:bg-brand", theme).declarations == (("background-color", "#ff0000"),)
    assert resolve_class("bg-primary", theme).declarations is None  # without the prefix: a class of the repo's own
    assert resolve_class("tw:p-4", theme).declarations == (("padding", "calc(0.25rem * 4)"),)


def test_story_6_7_postcss_and_css_config_paths_are_candidates() -> None:
    files = {"apps/web/postcss.config.js": "module.exports = { plugins: [require('tailwindcss')({ config: './tw/a.js' })] };\n",
             "apps/web/postcss.config.mjs": "import tailwindcss from 'tailwindcss';\nexport default { plugins: [tailwindcss('./tw/b.js')] };\n",
             "postcss.config.cjs": "module.exports = { plugins: { tailwindcss: { config: dynamicPath } } };\n",
             "apps/web/src/app.css": '@config "../tw/c.js";\n',
             **{f"apps/web/tw/{n}.js": "module.exports = {};\n" for n in "abc"}}
    scope = _scope(files, css=("apps/web/src/app.css",))
    assert scope.config_paths == ("apps/web/tw/a.js", "apps/web/tw/b.js", "apps/web/tw/c.js")
    assert [(p.file, p.key_path) for p in scope.unresolved] == [("postcss.config.cjs", "plugins.tailwindcss.config")]


def test_story_6_7_config_path_option_only_adds_a_candidate() -> None:
    files = {"apps/web/tailwind.config.js": "module.exports = {};\n", "config/tw.js": "module.exports = {};\n"}
    scope = _scope(files, extra=("config/tw.js",))
    assert scope.config_paths == ("apps/web/tailwind.config.js", "config/tw.js")
    missing = _scope(files, extra=("config/none.js",))
    assert [p.key_path for p in missing.unresolved] == ["adapterOptions.tailwind.configPath"]
