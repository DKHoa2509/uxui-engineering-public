"""Story 7.5b AC 3 (FR-51, FR-53; AD-5, AD-9): no way of declaring scope leaves File UI of the project unchecked
without the gap. An App scope `inScope: false`, `sourceRoots` or `scopes[i].sourceRoots` narrowed so a File UI is under
none of them, an `excludeGlobs` glob matching a File UI, or a File UI under `generatedRoots`: every run (full,
`--app-scope web`, `--app-scope admin`, none with `--release`) carries `SCOPE_EXCLUDED` with `count` =
`uncoveredUiFileCount` of the full run, never `PASS`. Only the Framework's test/story globs leave a file out on purpose;
a declaration leaving out every File UI is `NOT_RUN` / `NO_SUPPORTED_FILES`. The Profile changes no result (AD-9).
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import (ADMIN, LEGACY, WEB, add_issue, app_scope_repo, enterprise_fixture, read_config,
                                   scope_excluded, verify, write_config)

WIDGET_DIR = "src/widgets"
GENERATED_DIR = "generated"  # never inside a source root (`CONFIG_INVALID`)
TOKEN_ONLY_CSS = ".w { color: var(--ds-semantic-color-text-primary); }\n"
VOLATILE = ("runId", "timestamp", "durationMs", "detectedProfiles", "profileDetection")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _write(repo: Path, rel: str, text: str = TOKEN_ONLY_CSS) -> None:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding="utf-8")


def _scopes(cfg: dict[str, Any], web_roots: list[str]) -> list[dict[str, Any]]:
    return [{**s, "sourceRoots": web_roots} if s["name"] == WEB else s for s in cfg["scopes"]]


def _in_scope_false(repo: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    _write(repo, f"{LEGACY}/old.css")
    return {**cfg, "scopes": [*cfg["scopes"], {"name": LEGACY, "sourceRoots": [LEGACY], "inScope": False}]}


def _root_source_roots(repo: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    _write(repo, f"{WIDGET_DIR}/w.css")
    return {**{k: v for k, v in cfg.items() if k != "scopes"}, "sourceRoots": [WIDGET_DIR]}


def _scope_source_roots(repo: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    _write(repo, f"{WIDGET_DIR}/w.css")
    return {**cfg, "scopes": _scopes(cfg, [WIDGET_DIR])}


def _exclude_glob(repo: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    return {**cfg, "excludeGlobs": ["src/index.html"]}


def _generated(repo: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    _write(repo, f"{GENERATED_DIR}/g.css")
    return {**cfg, "generatedRoots": [*cfg.get("generatedRoots", []), GENERATED_DIR]}


DECLARATIONS: dict[str, Callable[[Path, dict[str, Any]], dict[str, Any]]] = {
    "in-scope-false": _in_scope_false, "source-roots": _root_source_roots, "scope-source-roots": _scope_source_roots,
    "exclude-globs": _exclude_glob, "generated-roots": _generated}


@pytest.mark.parametrize("name", DECLARATIONS)
def test_story_7_5b_ac3_every_scope_declaration_is_scope_excluded_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    write_config(repo, DECLARATIONS[name](repo, read_config(repo)))
    code, full = verify(capsys, repo)
    uncovered = full["uncoveredUiFileCount"]
    assert (code, full["status"]) == (0, "NO_NEW_ISSUES") and uncovered >= 1, (full["reasonCode"], full.get("error"))
    assert [g["count"] for g in scope_excluded(full)] == [uncovered]
    scopes = [WEB, ADMIN] if name != "source-roots" else []  # no `scopes`: one implicit App scope
    for app_scope in scopes:
        code, env = verify(capsys, repo, "--app-scope", app_scope)
        assert (code, env["status"]) == (0, "NO_NEW_ISSUES"), (app_scope, env)
        assert [g["count"] for g in scope_excluded(env)] == [uncovered], (app_scope, env["conformanceGaps"])


@pytest.mark.parametrize("app_scope", [WEB, ADMIN])
def test_story_7_5b_ac3_narrowed_app_scope_roots_with_app_scope_flag_is_scope_excluded(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], app_scope: str) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    write_config(repo, _scope_source_roots(repo, read_config(repo)))
    code, env = verify(capsys, repo, "--app-scope", app_scope)
    assert (code, env["status"]) == (0, "NO_NEW_ISSUES") and scope_excluded(env), env


def test_story_7_5b_ac3_only_framework_test_and_story_globs_leave_a_file_out_without_gap(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    for rel in ("src/app.test.css", "src/card.stories.html", "admin/__tests__/t.css"):
        _write(repo, rel, ".x { color: #ff0000; }\n" if rel.endswith(".css") else "<p>x</p>\n")
    code, env = verify(capsys, repo, "--release")
    assert (code, env["status"], env["conformanceGaps"]) == (0, "PASS", []), env


def test_story_7_5b_ac3_declaration_leaving_out_every_file_ui_is_not_run(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    write_config(repo, {**read_config(repo), "excludeGlobs": ["**/*.css", "**/*.html", "**/*.js"]})
    code, env = verify(capsys, repo)
    assert (env["status"], env["reasonCode"]) == ("NOT_RUN", "NO_SUPPORTED_FILES"), env


@pytest.mark.parametrize("dirty", [False, True])
def test_story_7_5b_ac3_profiles_change_no_result(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], dirty: bool) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    if dirty:
        add_issue(repo, ADMIN)
    results = []
    for profiles in ([], ["landing-content"]):
        cfg = read_config(repo)
        write_config(repo, {**cfg, "profiles": profiles, "scopes": [{**s, "profiles": profiles} for s in cfg["scopes"]]})
        code, env = verify(capsys, repo)
        assert "saas-erp-crm" in env["detectedProfiles"][ADMIN], env["detectedProfiles"]  # an ERP signal
        results.append((code, {k: v for k, v in env.items() if k not in VOLATILE}))
    assert results[0] == results[1] and results[0][1]["status"] == ("FAIL" if dirty else "PASS")
