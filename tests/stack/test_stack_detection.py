"""Story 5.2 (FR-24; AD-1, AD-9; audit MV-11, TR-01, TR-02): stack detection from package manifests and workspaces."""
from __future__ import annotations

import builtins
import io
import os
import time
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.stack_monorepo import SKIPPED_DIRS, VENDOR_SAMPLE, WEB_TAILWIND, build_monorepo
from uxui_cli.config import STACK_DETECTION_BUDGET_SECONDS, STACK_SCAN_SKIPPED_DIRS, Workspace, list_workspaces
from uxui_cli.config import workspace_patterns
from uxui_cli.context import detect_stack

BIG_BUILD_DIR = "public/assets"  # a build output directory that is not on the skip list
BIG_BUILD_FILES = 5000


def _scope(stack: dict[str, Any], name: str) -> dict[str, Any]:
    return next(s for s in stack["appScopes"] if s["name"] == name)


@pytest.fixture
def monorepo(tmp_path: Path) -> Path:
    return build_monorepo(tmp_path / "mono")


def test_story_5_2_lists_each_ui_workspace_with_src_frameworks_tailwind_and_libraries(monorepo: Path) -> None:
    stack = detect_stack(monorepo)
    assert stack["workspaces"] == [{"name": "site", "path": "apps/site"}, {"name": "web", "path": "apps/web"},
                                   {"name": "@fixture/ui", "path": "packages/ui"},
                                   {"name": "@fixture/utils", "path": "packages/utils"}]
    assert sorted(s["name"] for s in stack["appScopes"]) == ["site", "ui", "web"]  # utils has no UI
    web, site, ui = _scope(stack, "web"), _scope(stack, "site"), _scope(stack, "ui")
    assert web["sourceRoots"] == ["apps/web/src"] and site["sourceRoots"] == ["apps/site/src"]
    assert ui["sourceRoots"] == ["packages/ui/src"]
    assert web["frameworks"] == ["react", "tailwindcss", "vite"]
    assert "next" in site["frameworks"] and "react" in site["frameworks"]
    assert web["tailwindVersion"] == WEB_TAILWIND and site["tailwindVersion"] is None
    assert web["componentLibraries"] == ["radix", "shadcn"]
    assert site["componentLibraries"] == ["mui"] and ui["componentLibraries"] == ["antd"]
    assert {"next", "react", "vite"} <= set(stack["frameworks"])
    assert stack["manifestErrors"] == []


def test_story_5_2_vendor_sample_is_never_proposed_as_source_root(monorepo: Path) -> None:
    stack = detect_stack(monorepo)
    assert not [r for r in stack["suggestedSourceRoots"] if r.startswith(VENDOR_SAMPLE)]
    assert VENDOR_SAMPLE not in [w["path"] for w in stack["workspaces"]]


def test_story_5_2_skipped_dirs_are_cut_while_walking_and_never_opened(monorepo: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    listed: list[str] = []
    opened: list[str] = []
    real_scandir, real_open, real_io_open = os.scandir, builtins.open, io.open

    def spy_scandir(path: Any = ".") -> Any:
        listed.append(os.fspath(path))
        return real_scandir(path)

    def spy(real: Any) -> Any:
        def spy_open(file: Any, *args: Any, **kwargs: Any) -> Any:
            if not isinstance(file, int):  # a pipe of the `git check-ignore` process, no file
                opened.append(os.fspath(file))
            return real(file, *args, **kwargs)
        return spy_open

    monkeypatch.setattr(os, "scandir", spy_scandir)
    monkeypatch.setattr(builtins, "open", spy(real_open))
    monkeypatch.setattr(io, "open", spy(real_io_open))
    stack = detect_stack(monorepo)
    assert set(SKIPPED_DIRS) <= STACK_SCAN_SKIPPED_DIRS
    assert listed, "the walk lists directories through os.scandir"
    for path in listed + opened:  # never entered: cut at walk time, not walked then filtered
        assert not set(Path(path).relative_to(monorepo.resolve()).parts) & set(SKIPPED_DIRS), path
    assert opened and all(Path(p).name in ("package.json", "pnpm-workspace.yaml") for p in opened), opened
    assert "vue" not in stack["frameworks"]


def test_story_5_2_npm_workspaces_field_lists_like_pnpm_workspace_yaml(tmp_path: Path) -> None:
    pnpm = detect_stack(build_monorepo(tmp_path / "pnpm"))
    npm = detect_stack(build_monorepo(tmp_path / "npm", npm=True))
    assert npm["workspaces"] == pnpm["workspaces"]
    assert npm["appScopes"] == pnpm["appScopes"]


def test_story_5_2_workspace_listing_is_a_pure_config_function() -> None:
    manifests = {".": {"workspaces": {"packages": ["apps/*", "!apps/legacy"]}}, "apps/a": {"name": "a"},
                 "apps/legacy": {"name": "legacy"}, "apps/b": {}, "apps/a/nested": {"name": "n"}, "docs/x": {}}
    patterns = workspace_patterns(manifests["."], None)
    assert list_workspaces(patterns, manifests) == (Workspace("a", "apps/a"), Workspace("apps/b", "apps/b"))
    assert workspace_patterns(manifests["."], "packages:\n  - 'pkgs/*'\n") == ("pkgs/*",)  # pnpm wins
    assert workspace_patterns({}, None) == ()


def test_story_5_2_broken_pnpm_workspace_yaml_is_reported_and_npm_field_read(tmp_path: Path) -> None:
    repo = build_monorepo(tmp_path / "mono", npm=True)
    (repo / "pnpm-workspace.yaml").write_text("packages: [\n", encoding="utf-8")
    stack = detect_stack(repo)
    assert [e for e in stack["manifestErrors"] if e.startswith("pnpm-workspace.yaml")]
    assert len(stack["workspaces"]) == 4


def test_story_5_2_single_package_repo_is_one_app_scope(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src/App.tsx").write_text("export const A = 1\n", encoding="utf-8")
    (tmp_path / "package.json").write_text('{"name": "one", "dependencies": {"react": "19.0.0"}}', encoding="utf-8")
    stack = detect_stack(tmp_path)
    assert [(s["name"], s["sourceRoots"]) for s in stack["appScopes"]] == [("default", ["src"])]
    assert stack["workspaces"] == []


def _without_counts(stack: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in stack.items() if k != "uiExtensions"}


def test_mv11_detection_does_not_depend_on_file_count(tmp_path: Path) -> None:
    small = build_monorepo(tmp_path / "small")
    big = build_monorepo(tmp_path / "big")
    for i in range(BIG_BUILD_FILES):
        out = big / BIG_BUILD_DIR / f"chunk{i:04d}.js"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("x\n", encoding="utf-8")
    a, b = detect_stack(small), detect_stack(big)
    assert "boundedScanCapped" not in b and "filesScanned" not in b
    assert _without_counts(a) == _without_counts(b)
    assert b["uiExtensions"][".js"] - a["uiExtensions"][".js"] == BIG_BUILD_FILES  # every file counted, no cap


def test_story_5_2_detection_runs_within_the_budget(tmp_path: Path) -> None:
    repo = build_monorepo(tmp_path / "mono")
    for i in range(BIG_BUILD_FILES):
        out = repo / "apps/web/src/generated" / f"Mod{i:04d}.tsx"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("x\n", encoding="utf-8")
    started = time.monotonic()
    detect_stack(repo)
    assert time.monotonic() - started < STACK_DETECTION_BUDGET_SECONDS
