"""Story 5.1 (FR-53; AD-9): the pure assignment of a file to an App scope (longest `sourceRoots` element)."""
from __future__ import annotations

from typing import Any

from tests.config.helpers import alpha1_config
from uxui_cli.config import app_scopes, assign_app_scope, check_config, glob_matches


def _three_scopes() -> dict[str, Any]:
    return {**alpha1_config(), "scopes": [{"name": "apps", "sourceRoots": ["apps"]},
                                          {"name": "app-01", "sourceRoots": ["apps/app-01"]},
                                          {"name": "app-01-src", "sourceRoots": ["apps/app-01/src"]}]}


def test_story_5_1_longest_source_root_wins() -> None:
    cfg = check_config(_three_scopes())
    scopes = app_scopes(cfg)
    got = [assign_app_scope(p, scopes) for p in ("apps/app-01/src/a.tsx", "apps/app-01/b.css", "docs/c.css")]
    assert [s.source_roots if s else None for s in got] == [
        ("apps/app-01/src",), ("apps/app-01",), None]


def test_story_5_1_assignment_is_pure_and_order_independent() -> None:
    cfg = check_config(_three_scopes())
    scopes = app_scopes(cfg)
    reversed_scopes = tuple(reversed(scopes))
    for path in ("apps/app-01/src/x/a.tsx", "apps/app-01x/b.css", "apps/a.css", "./apps/app-01/b.css"):
        assert assign_app_scope(path, scopes) == assign_app_scope(path, reversed_scopes)
    assert assign_app_scope("apps/app-01x/b.css", scopes).name == "apps"  # a prefix of a name is not a directory
    assert app_scopes(cfg) == scopes


def test_story_5_1_project_root_scope_holds_every_file() -> None:
    cfg = {**alpha1_config(), "scopes": [{"name": "all", "sourceRoots": ["."]},
                                         {"name": "web", "sourceRoots": ["web"]}]}
    scopes = app_scopes(check_config(cfg))
    assert assign_app_scope("docs/a.css", scopes).name == "all"
    assert assign_app_scope("web/a.css", scopes).name == "web"


def test_story_5_1_globs_span_directories_only_with_double_star() -> None:
    assert glob_matches("a.test.tsx", "**/*.test.*")
    assert glob_matches("src/x/a.spec.ts", "**/*.spec.*")
    assert glob_matches("src/__tests__/a.tsx", "**/__tests__/**")
    assert not glob_matches("src/a.tsx", "**/*.test.*")
    assert glob_matches("src/gen/a.tsx", "src/*/a.tsx")
    assert not glob_matches("src/gen/x/a.tsx", "src/*/a.tsx")
