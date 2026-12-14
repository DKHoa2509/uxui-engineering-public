"""Story 6.2 (FR-22; AD-9): with a given import graph, a test/story file that product code imports is File UI.

Story 6.2 tests the selection on a known import graph only; Story 6.3's parser builds the graph and runs the barrel,
alias and `require` integration fixtures.
"""
from __future__ import annotations

from typing import Any

from tests.config.helpers import alpha1_config
from uxui_cli.config import SUBMODULE, check_config, imported_framework_files, select_ui_files

APP = "src/App.tsx"
BARREL = "src/__tests__/index.ts"
PAGE = "src/__tests__/Page.tsx"
STORY = "src/Page.stories.tsx"
LONELY = "src/Card.test.tsx"
PATHS = (APP, BARREL, PAGE, STORY, LONELY, "src/app.css")


def _cfg() -> dict[str, Any]:
    return check_config({**alpha1_config(), "sourceRoots": ["src"]})


def test_story_6_2_imported_test_story_files_direct_and_through_a_barrel() -> None:
    graph = {APP: [BARREL, STORY], BARREL: [PAGE], LONELY: [PAGE]}
    assert imported_framework_files(graph) == frozenset({BARREL, PAGE, STORY})
    assert imported_framework_files({LONELY: [PAGE]}) == frozenset()  # only test files import it: not File UI
    assert imported_framework_files({}) == frozenset()


def test_story_6_2_selection_takes_imported_test_story_files_as_file_ui() -> None:
    without = select_ui_files(PATHS, _cfg(), trusted_lock=True)
    assert set(without.framework_excluded) == {PAGE, STORY, LONELY}
    with_graph = select_ui_files(PATHS, _cfg(), trusted_lock=True, imports={APP: [BARREL, STORY], BARREL: [PAGE]})
    (scope,) = with_graph.scopes
    assert {PAGE, STORY} <= set(scope.files) and with_graph.framework_excluded == [LONELY]


def test_story_6_2_nested_repositories_are_one_submodule_entry_each() -> None:
    sel = select_ui_files(PATHS, _cfg(), trusted_lock=True, nested_repos=("libs/ui/", "src/vendored"))
    assert sel.uncovered[SUBMODULE] == ["libs/ui", "src/vendored"]
