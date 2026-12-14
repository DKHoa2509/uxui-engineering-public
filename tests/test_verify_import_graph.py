"""Stories 6.2/6.3 (FR-22; AD-9, AD-11): the engine wires the static import graph into the File UI selection.

A file matching the Framework test/story globs is File UI, and checked, when a file outside the globs imports it
statically (directly or through other files in the globs; `import`, `export … from`, `import()` / `require()` with a
static string, `tsconfig` `paths`/`baseUrl`). The 6.2/6.3 integration fixtures (a copy of the Reference consumer
`enterprise`, clean: `PASS`, with the JSX/TSX adapter enabled):
- `Page.tsx` with a raw color renamed `Page.stories.tsx` (or moved into `__tests__/`) and imported from `App.tsx`:
  `FAIL`, never `PASS`;
- barrel `__tests__/index.ts` re-exporting `__tests__/Page.tsx`, alias `@/__tests__/Page`, `require`: `FAIL`;
- a test/story file no product file imports is not File UI (counted in `excludedFileCount`, no gap);
- parser not loaded: the graph is unknown, test/story files stay unchecked (`NOT_RUN` /
  `ADAPTER_DEPENDENCY_MISSING`), the run is `PARTIAL`, never `PASS`.
"""
from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import clear_parser_cache

RAW_PAGE = "export const Page = () => <div style={{ color: '#123456' }} />;\n"
RAW_CSS = ".x { color: #123456; }\n"
ADAPTER_DEPENDENCY_MISSING = "ADAPTER_DEPENDENCY_MISSING"
TSCONFIG = json.dumps({"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]}}})


@pytest.fixture
def blocked_parser(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    clear_parser_cache()
    monkeypatch.setitem(sys.modules, "tree_sitter", None)
    monkeypatch.setitem(sys.modules, "tree_sitter_typescript", None)
    yield
    clear_parser_cache()


def _issue_files(env: dict) -> set[str]:
    return {i["file"] for i in env["issues"]}


FIXTURES = {
    # Both the importer and its target use decomposed spellings; the report uses NFC.
    "decomposed-import": ({"src/The\u0309.stories.tsx": RAW_PAGE,
                           "src/Ho\u0300.tsx": "import { Page } from './The\u0309.stories';\nexport const App = Page;\n"},
                          "src/Thẻ.stories.tsx"),
    "renamed-to-stories": ({"src/Page.stories.tsx": RAW_PAGE,
                            "src/App.tsx": "import { Page } from './Page.stories';\nexport const App = Page;\n"},
                           "src/Page.stories.tsx"),
    "moved-into-tests": ({"src/__tests__/Page.tsx": RAW_PAGE,
                          "src/App.tsx": "import { Page } from './__tests__/Page';\nexport const App = Page;\n"},
                         "src/__tests__/Page.tsx"),
    "barrel": ({"src/__tests__/Page.tsx": RAW_PAGE, "src/__tests__/index.ts": "export * from './Page';\n",
                "src/App.tsx": "import { Page } from './__tests__';\nexport const App = Page;\n"},
               "src/__tests__/Page.tsx"),
    "alias": ({"src/__tests__/Page.tsx": RAW_PAGE, "tsconfig.json": TSCONFIG,
               "src/App.tsx": "import { Page } from '@/__tests__/Page';\nexport const App = Page;\n"},
              "src/__tests__/Page.tsx"),
    "require": ({"src/__tests__/Page.tsx": RAW_PAGE,
                 "src/App.tsx": "const { Page } = require('./__tests__/Page');\nexport const App = Page;\n"},
                "src/__tests__/Page.tsx"),
    "dynamic-import-static-string": ({"src/__tests__/Page.tsx": RAW_PAGE,
                                      "src/App.tsx": "export const load = () => import('./__tests__/Page');\n"},
                                     "src/__tests__/Page.tsx"),
    "css-imported-by-product-code": ({"src/__tests__/look.css": RAW_CSS,
                                      "src/App.tsx": "import './__tests__/look.css';\nexport const App = 1;\n"},
                                     "src/__tests__/look.css"),
}


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_story_6_2_6_3_imported_test_story_file_is_file_ui_and_fails(
        enterprise: Path, tmp_path: Path, name: str) -> None:  # noqa: F811
    files, target = FIXTURES[name]
    repo = _project(enterprise, tmp_path, files)
    env, code = _verify(repo)
    assert (env["status"], code) == ("FAIL", 1)
    assert target in _issue_files(env) and target in env["checkedFiles"]


def test_story_6_2_test_story_file_imported_only_by_tests_is_not_file_ui(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {
        "src/Card.stories.tsx": RAW_PAGE, "src/__tests__/Card.test.tsx": "import './../Card.stories';\n"})
    env, code = _verify(repo)
    assert (env["status"], code, env["issues"]) == ("PASS", 0, [])
    assert env["excludedFileCount"] == 2 and env["conformanceGaps"] == []
    assert "src/Card.stories.tsx" not in env["checkedFiles"]


def test_story_6_3_parser_not_loaded_keeps_test_story_files_unchecked(
        enterprise: Path, tmp_path: Path, blocked_parser: None) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/__tests__/look.css": RAW_CSS})
    for release, exit_code in ((False, 0), (True, 3)):
        env, code = _verify(repo, release=release)
        assert (env["status"], code) == ("PARTIAL", exit_code)
        not_run = {n["file"]: n["reasonCode"] for n in env["notRunFiles"]}
        assert not_run["src/__tests__/look.css"] == ADAPTER_DEPENDENCY_MISSING
        assert "src/__tests__/look.css" not in env["checkedFiles"] and env["issues"] == []


def test_story_6_3_no_test_story_file_means_no_graph_is_needed(
        enterprise: Path, tmp_path: Path, blocked_parser: None) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/extra.css": ".y { display: block; }\n"})
    env, _ = _verify(repo)
    assert {n["file"] for n in env["notRunFiles"]} == {"src/app.js"}  # only the JS file the adapter cannot read
