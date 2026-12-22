"""Audit item 15 (FR-24, FR-53): JavaScript and TypeScript files alone do not make a repo a UI project.

UI evidence is a File UI (`config.UI_FILE_SUFFIXES`, what verify scans) or a UI framework. A backend, CLI or library
gets `platform: no-ui`, and `init` says why and how to choose otherwise when the repo holds script files.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.cli import main
from uxui_cli.context import detect_stack, seed_config

Tree = dict[str, Any]


def _pkg(name: str, *deps: str, **extra: Any) -> dict[str, Any]:
    return {"name": name, "dependencies": {d: "1.0.0" for d in deps}, **extra}


def _build(root: Path, tree: Tree) -> Path:
    for rel, content in tree.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
    return root


NO_UI: dict[str, Tree] = {
    "express": {"package.json": _pkg("api", "express"), "src/server.js": "x", "src/routes/users.mjs": "x"},
    "nestjs": {"package.json": _pkg("api", "@nestjs/core", "@nestjs/common"), "src/main.ts": "x",
               "src/app.module.ts": "x", "test/app.e2e-spec.ts": "x"},
    "go-with-script": {"go.mod": "module x\n", "main.go": "x", "scripts/release.js": "x"},
    "python-with-cjs": {"pyproject.toml": "", "app/main.py": "x", "commitlint.config.cjs": "x", "tasks.mjs": "x"},
    "ts-library-built-with-vite": {"package.json": _pkg("lib", "vite", "vitest"), "vite.config.ts": "x", "src/index.ts": "x"},
    "backend-monorepo": {"package.json": _pkg("root", workspaces=["services/*"]),
                         "services/a/package.json": _pkg("a", "fastify"), "services/a/src/index.ts": "x",
                         "services/b/package.json": _pkg("b", "express"), "services/b/src/index.js": "x"},
}
UI: dict[str, Tree] = {
    "plain-html-js": {"index.html": "x", "js/app.js": "x"},
    "plain-css-js": {"public/site.css": "x", "server.js": "x", "package.json": _pkg("api", "express")},
    "vite-vanilla": {"package.json": _pkg("app", "vite"), "index.html": "x", "src/main.js": "x"},
    "react-jsx": {"package.json": _pkg("app"), "src/App.jsx": "x"},
    "react-in-js-files": {"package.json": _pkg("app", "react", "react-dom"), "src/App.js": "x"},
    "react-native": {"package.json": _pkg("app", "react", "react-native"), "App.js": "x", "src/Home.js": "x"},
    "angular": {"package.json": _pkg("app", "@angular/core"), "src/app/app.component.ts": "x"},
    "lit-elements": {"package.json": _pkg("elements", "lit"), "src/my-button.ts": "x"},
    "next-config-only": {"next.config.mjs": "x", "pages/index.js": "x"},
    "docs-in-mdx": {"docs/intro.mdx": "x"},  # File UI: verify refuses `no-ui` for it
    "mixed-monorepo": {"package.json": _pkg("root", workspaces=["apps/*"]),
                       "apps/api/package.json": _pkg("api", "@nestjs/core"), "apps/api/src/main.ts": "x",
                       "apps/web/package.json": _pkg("web", "vue"), "apps/web/src/App.vue": "x"},
}


@pytest.mark.parametrize("name", NO_UI)
def test_script_files_without_ui_evidence_are_no_ui(tmp_path: Path, name: str) -> None:
    stack = detect_stack(_build(tmp_path, NO_UI[name]))
    assert (stack["hasUi"], stack["suggestedPlatform"], stack["suggestedProfile"]) == (False, "no-ui", ""), stack
    assert stack["appScopes"] == [] and stack["uiExtensions"], "script files are still counted"
    assert seed_config(stack)["config"]["platform"] == "no-ui"


@pytest.mark.parametrize("name", UI)
def test_ui_repos_are_still_detected(tmp_path: Path, name: str) -> None:
    stack = detect_stack(_build(tmp_path, UI[name]))
    assert stack["hasUi"] is True and stack["suggestedPlatform"] == "web" and stack["suggestedProfile"], stack
    assert seed_config(stack)["config"]["platform"] == "web"


def test_a_backend_beside_a_ui_workspace_is_no_app_scope(tmp_path: Path) -> None:
    stack = detect_stack(_build(tmp_path, UI["mixed-monorepo"]))
    assert [s["name"] for s in stack["appScopes"]] == ["web"]


def _init(capsys: pytest.CaptureFixture[str], repo: Path, *flags: str) -> dict[str, Any]:
    code = main(["init", "--project", str(repo), "--agents", "claude", "--json", *flags])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert code == 0, env
    return env


def test_init_says_why_a_script_repo_is_no_ui_and_how_to_choose_ui(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _build(tmp_path / "api", NO_UI["express"])
    env = _init(capsys, repo)
    (note,) = [n for n in env["migrationNotes"] if "no-ui" in n]
    assert "2 script file(s)" in note and "--profile" in note
    assert '"platform": "no-ui"' in env["configDiff"]

    chosen = _init(capsys, repo, "--profile", "saas-erp-crm")
    assert '"platform": "web"' in chosen["configDiff"]
    assert not [n for n in chosen["migrationNotes"] if "no-ui" in n]


def test_init_adds_no_note_without_script_files_or_with_ui(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for name, tree in (("go", {"go.mod": "module x\n", "main.go": "x"}), ("web", UI["vite-vanilla"])):
        env = _init(capsys, _build(tmp_path / name, tree))
        assert not [n for n in env["migrationNotes"] if "no-ui" in n], env["migrationNotes"]
