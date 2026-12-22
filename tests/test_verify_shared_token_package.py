"""Story 7.2 follow-up (FR-51, FR-57; AD-5, AD-14): a two-scope monorepo whose app reads a shared package's tokens.

App scope `web` (`apps/web/src`) uses the CSS custom properties of App scope `pkg-ui` (`packages/pkg-ui/src`),
as a pnpm monorepo does at runtime. With only root `tokenSources`, Story 7.2 leaves the shared file out of `web`: none
of `web`'s 206 contrast pairs (103 per theme) is evaluated and the run is `PARTIAL`. Naming the file in
`scopes[web].tokenSources` evaluates them all; the run is still `NO_NEW_ISSUES` with `TOKEN_BRIDGE_ACTIVE`, never
`PASS`. This module's name starts with `test_verify`, so `exec_guard` blocks every process but `git`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.contrast_fixtures import THEMES, token_css
from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import FULL_ROLE_TOKENS, TAILWIND_CONFIG, bridge_doc, tsx_each, write_bridge

SHARED_CSS = "packages/pkg-ui/src/styles/index.css"
PAIRS_PER_SCOPE = 103 * len(THEMES)
APP_SCOPES = [{"name": "web", "sourceRoots": ["apps/web/src"]},
              {"name": "pkg-ui", "sourceRoots": ["packages/pkg-ui/src"]}]


def _monorepo(enterprise: Path, tmp_path: Path, web_scope: dict[str, Any] | None) -> Path:  # noqa: F811
    files = {"tailwind.config.js": TAILWIND_CONFIG, SHARED_CSS: token_css(FULL_ROLE_TOKENS, THEMES),
             "apps/web/src/a.tsx": tsx_each("bg-primary", "text-chart-1")}
    repo = _project(enterprise, tmp_path, files)
    path = repo / "design.config.json"
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "scopes": APP_SCOPES}, indent=2),
                    encoding="utf-8")
    scopes = [web_scope] if web_scope is not None else []
    write_bridge(repo, bridge_doc(FULL_ROLE_TOKENS, tokenSources=[SHARED_CSS], themes=dict(THEMES), scopes=scopes))
    return repo


def test_root_token_source_of_another_scope_leaves_the_app_unresolved(enterprise: Path,  # noqa: F811
                                                                      tmp_path: Path) -> None:
    env, code = _verify(_monorepo(enterprise, tmp_path, None))
    assert (env["contrastPairsEvaluated"], env["contrastPairsNotEvaluated"]) == (PAIRS_PER_SCOPE, PAIRS_PER_SCOPE)
    assert env["status"] == "PARTIAL" and code == 0 and "TOKEN_UNRESOLVED" in env["reasonCodes"]


def test_scope_token_sources_evaluate_the_app_pairs(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    web = {"name": "web", "mappings": {}, "tokenSources": [SHARED_CSS]}
    env, code = _verify(_monorepo(enterprise, tmp_path, web))
    assert (env["contrastPairsEvaluated"], env["contrastPairsNotEvaluated"]) == (2 * PAIRS_PER_SCOPE, 0)
    assert "TOKEN_UNRESOLVED" not in env["reasonCodes"] and env["contrastIssueCount"] == 0
    # A Token bridge never yields PASS (AD-14): best NO_NEW_ISSUES with TOKEN_BRIDGE_ACTIVE.
    assert (env["status"], code) == ("NO_NEW_ISSUES", 0)
    assert "TOKEN_BRIDGE_ACTIVE" in {g["code"] for g in env["conformanceGaps"]}
    assert sorted(env["tokenBridgeInUse"]) == ["pkg-ui", "web"]
    # The shared file's custom properties are token definitions: no raw-value Issue for them.
    assert [i for i in env["issues"] if i["file"] == SHARED_CSS] == []


def test_shared_package_read_only_by_the_app_is_a_definition_file(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _monorepo(enterprise, tmp_path, None)
    web = {"name": "web", "mappings": FULL_ROLE_TOKENS, "tokenSources": [SHARED_CSS]}
    write_bridge(repo, bridge_doc({}, themes=dict(THEMES), scopes=[web]))  # `pkg-ui` does not use the bridge
    env, code = _verify(repo)
    assert env["tokenBridgeInUse"] == ["web"]
    assert (env["contrastPairsEvaluated"], env["contrastPairsNotEvaluated"]) == (PAIRS_PER_SCOPE, 0)
    assert [i for i in env["issues"] if i["file"] == SHARED_CSS] == [] and (env["status"], code) == ("NO_NEW_ISSUES", 0)
