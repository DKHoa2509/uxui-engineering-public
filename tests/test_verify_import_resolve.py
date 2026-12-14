"""Stories 6.2/6.3 (FR-22; AD-9): import specifiers resolve statically to project files (`verify.import_resolve`),
and the graph builder (`verify.import_graph`) reads `import`, `export … from`, `import()` and `require()`."""
from __future__ import annotations

from uxui_cli.verify import (alias_configs, build_import_graph, load_alias_config, nearest_alias_config,
                             resolve_specifier, strip_jsonc)

FILES = frozenset({"src/App.tsx", "src/__tests__/Page.tsx", "src/__tests__/index.ts", "src/util.ts",
                   "packages/ui/src/Button.tsx", "src/legacy.js", "tsconfig.json", "tsconfig.base.json"})


def test_relative_index_and_js_suffix_naming_a_ts_file() -> None:
    assert resolve_specifier("./__tests__/Page", "src/App.tsx", FILES, None) == "src/__tests__/Page.tsx"
    assert resolve_specifier("./__tests__", "src/App.tsx", FILES, None) == "src/__tests__/index.ts"
    assert resolve_specifier("./util.js", "src/App.tsx", FILES, None) == "src/util.ts"
    assert resolve_specifier("../../outside", "src/App.tsx", FILES, None) is None
    assert resolve_specifier("react", "src/App.tsx", FILES, None) is None


def test_tsconfig_jsonc_extends_paths_and_base_url() -> None:
    texts = {
        "tsconfig.json": '{\n  // app config\n  "extends": "./tsconfig.base",\n  "compilerOptions": {\n'
                         '    "paths": { "@/*": ["src/*"], "@ui": ["packages/ui/src/Button.tsx"], },\n  },\n}\n',
        "tsconfig.base.json": '{ /* shared */ "compilerOptions": { "baseUrl": "." } }',
    }
    alias = nearest_alias_config("src/App.tsx", alias_configs(FILES, texts.get))
    assert alias is not None and alias.base_url == "."
    assert resolve_specifier("@/__tests__/Page", "src/App.tsx", FILES, alias) == "src/__tests__/Page.tsx"
    assert resolve_specifier("@ui", "src/App.tsx", FILES, alias) == "packages/ui/src/Button.tsx"
    assert resolve_specifier("src/util", "src/App.tsx", FILES, alias) == "src/util.ts"  # baseUrl
    assert load_alias_config("missing.json", texts.get).paths == ()


def test_strip_jsonc_keeps_strings() -> None:
    assert strip_jsonc('{"a": "//x/*y*/", // c\n "b": [1,],}') == '{"a": "//x/*y*/", \n "b": [1]}'


def test_graph_reads_every_static_import_form() -> None:
    texts = {
        "src/App.tsx": "import { Page } from './__tests__';\nexport { x } from './util';\n"
                       "const l = () => import('./legacy');\n",
        "src/__tests__/index.ts": "export * from './Page';\n",
        "src/legacy.js": "const B = require('../packages/ui/src/Button');\n",
    }
    build = build_import_graph(FILES, texts.get)
    assert build.complete
    assert build.graph == {"src/App.tsx": ("src/__tests__/index.ts", "src/util.ts", "src/legacy.js"),
                           "src/__tests__/index.ts": ("src/__tests__/Page.tsx",),
                           "src/legacy.js": ("packages/ui/src/Button.tsx",)}
