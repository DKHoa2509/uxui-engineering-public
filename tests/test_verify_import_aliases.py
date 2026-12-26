"""FR-22; AD-9: a story/test file product code imports is File UI however the alias of the import is declared.

`extends` as a list, `references` and `package.json` `imports` are read; an alias nothing resolves that may name such
a file is a `SCOPE_EXCLUDED` gap (`unresolved-import`), never a silent `PASS`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, scope_excluded
from tests.submodule_repos import commit, git
from tests.sweep_repos import sweep_repo, verify, write
from uxui_cli.verify import build_import_graph, load_alias_config, resolve_specifier

STORY = "src/Page.stories.tsx"
RAW_PAGE = "export const Page = () => <div style={{ color: '#123456' }} />;\n"
PATHS = {"compilerOptions": {"paths": {"@/*": ["./src/*"]}}}


def _app(spec: str) -> str:
    return f"import {{ Page }} from '{spec}';\nexport const App = Page;\n"


def _doc(value: Any) -> str:
    return json.dumps(value)


DECLARED = {
    "extends-list": ("@/Page.stories", {"tsconfig.json": _doc({"extends": ["./a.json", "./b"]}),
                                        "a.json": _doc(PATHS), "b.json": _doc({"compilerOptions": {"strict": True}})}),
    "references": ("@/Page.stories", {"tsconfig.json": _doc({"files": [], "references": [{"path": "./tsconfig.app.json"}]}),
                                      "tsconfig.app.json": _doc(PATHS)}),
    "package-imports": ("#x/Page.stories", {"package.json": _doc({"imports": {"#x/*": "./src/*"}})}),
    "package-imports-conditions": ("#page", {"package.json": _doc({"imports": {
        "#page": {"node": ["./missing.js"], "default": "./src/Page.stories.tsx"}}})}),
}


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


@pytest.mark.parametrize("scope", ["full", "staged"])
@pytest.mark.parametrize("name", sorted(DECLARED))
def test_story_imported_through_a_declared_alias_is_checked(enterprise: Path, tmp_path: Path, name: str,
                                                            scope: str) -> None:
    spec, configs = DECLARED[name]
    repo = sweep_repo(enterprise, tmp_path / "repo", release=True)
    commit(repo, "base")
    write(repo, {STORY: RAW_PAGE, "src/App.tsx": _app(spec), **configs})
    if scope == "staged":
        git(repo, "add", "-A")
    env, code = verify(repo, scope=scope)
    assert (env["status"], code, {i["file"] for i in env["issues"]}) == ("FAIL", 1, {STORY}), env


@pytest.mark.parametrize("spec", ["@/Page.stories", "~ui/Page.stories", "@acme/ui/Page.stories.js", "#ui/Page.stories"])
def test_unresolved_alias_that_may_name_a_story_is_a_gap(enterprise: Path, tmp_path: Path, spec: str) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {STORY: RAW_PAGE, "src/App.tsx": _app(spec)})
    env, code = verify(repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert scope_excluded(env) == [{"code": "SCOPE_EXCLUDED", "count": 1, "detail": "unresolved-import"}]


def test_packages_and_test_code_give_no_gap(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {
        STORY: RAW_PAGE, "src/__tests__/react.tsx": RAW_PAGE, "src/__tests__/chart.tsx": RAW_PAGE,
        "src/__tests__/Page.test.tsx": "import '@/Page.stories';\n",  # a test may import a story
        "src/App.tsx": "import 'react';\nimport 'chart.js';\nimport '@acme/chart';\nexport const App = 1;\n"})
    env, code = verify(repo)
    assert (code, env["status"], env["conformanceGaps"]) == (0, "PASS", []), env


def test_extends_list_order_is_that_of_typescript() -> None:
    def paths(target: str, extends: object = None) -> str:
        return _doc({"extends": extends, "compilerOptions": {"paths": {"@/*": [target]}}})
    files = frozenset({"one/a.ts", "two/a.ts", "three/a.ts", "own/a.ts"})
    texts = {"tsconfig.json": _doc({"extends": ["./1.json", "./2.json"]}), "1.json": paths("one/*"),
             "2.json": _doc({"extends": "./3.json"}), "3.json": paths("three/*", "./2.json"),  # a loop ends
             "own.json": paths("own/*", ["./1.json"])}
    assert resolve_specifier("@/a", "x.ts", files, load_alias_config("tsconfig.json", texts.get)) == "three/a.ts"
    assert resolve_specifier("@/a", "x.ts", files, load_alias_config("own.json", texts.get)) == "own/a.ts"


def test_a_hostile_config_is_bounded() -> None:
    reads: list[str] = []

    def read(rel: str) -> str:
        reads.append(rel)
        n = int(rel.split(".")[0] or 0) if rel[0].isdigit() else 0
        return _doc({"extends": [f"./{n * 3 + i + 1}.json" for i in range(3)],
                     "references": [{"path": f"./{i}.json"} for i in range(10_000)]})  # only the first few are read
    load_alias_config("tsconfig.json", read)
    assert len(reads) < 1_000
    deep = "[" * 200_000
    assert build_import_graph(["tsconfig.json", "src/a.test.tsx"], {"tsconfig.json": deep}.get).complete
