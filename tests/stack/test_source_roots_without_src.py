"""A project without `src/`: the App scope proposes the first-level directories that hold its File UI, and `init` says
how many File UI its seeded `sourceRoots` leave out."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from uxui_cli.context import detect_stack, seed_config

TSX = "export default function P() { return <main>t</main>; }\n"


def _next(root: Path, *rels: str) -> Path:
    (root / "package.json").write_text(json.dumps({"name": "shop", "dependencies": {"next": "15", "react": "19"}}),
                                       encoding="utf-8")
    for rel in rels:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(TSX if rel.endswith(".tsx") else "a { color: red }\n", encoding="utf-8")
    return root


def _roots(root: Path) -> list[str]:
    roots: list[str] = detect_stack(root)["suggestedSourceRoots"]
    return roots


def test_next_app_without_src_gets_its_ui_directories(tmp_path: Path) -> None:
    repo = _next(tmp_path, "app/page.tsx", "app/globals.css", "components/card.tsx", "public/print.css", ".storybook/p.css")
    seed = seed_config(detect_stack(repo))
    assert seed["config"]["sourceRoots"] == ["app", "components"]
    assert seed["config"]["scopes"][0]["adapters"] == ["css-html", "jsx"]
    (warning,) = [w for w in seed["warnings"] if w["code"] == "SCOPE_EXCLUDED"]
    assert warning["count"] == 2 and warning["appScope"] == "default" and "public" not in warning["sourceRoots"]


def test_src_with_the_ui_is_the_only_source_root(tmp_path: Path) -> None:  # control
    repo = _next(tmp_path, "src/app/page.tsx")
    stack = detect_stack(repo)
    assert stack["suggestedSourceRoots"] == ["src"]
    assert seed_config(stack)["warnings"] == []


def test_src_without_ui_does_not_hide_app(tmp_path: Path) -> None:
    repo = _next(tmp_path, "app/page.tsx")
    (repo / "src").mkdir()
    (repo / "src/db.ts").write_text("export {}\n", encoding="utf-8")
    assert _roots(repo) == ["app"]


def test_assets_directory_is_the_source_root_when_nothing_else_has_ui(tmp_path: Path) -> None:
    (tmp_path / "public").mkdir()
    (tmp_path / "public/index.html").write_text("<p>t</p>", encoding="utf-8")
    assert _roots(tmp_path) == ["public"]


def test_ui_only_at_the_root_is_counted_in_a_warning(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<p>t</p>", encoding="utf-8")
    seed = seed_config(detect_stack(tmp_path))
    assert seed["config"]["sourceRoots"] == ["src"]
    assert [(w["code"], w["count"]) for w in seed["warnings"]] == [("SCOPE_EXCLUDED", 1)]


def test_init_then_verify_reads_the_files_without_src(tmp_path: Path) -> None:
    repo = _next(tmp_path, "app/page.tsx", "components/card.tsx")
    done = run_cli("init", "--project", str(repo), "--apply", "--json")
    assert done.returncode == 0, done.stdout
    env: dict[str, Any] = json.loads(run_cli("verify", "--project", str(repo), "--json").stdout)
    assert env["filesByAdapter"]["jsx"], env


@pytest.mark.parametrize("vendored", ["vendor/x/a.css"])
def test_generated_roots_are_never_proposed(tmp_path: Path, vendored: str) -> None:
    assert _roots(_next(tmp_path, "app/page.tsx", vendored)) == ["app"]


def test_file_ui_beside_src_is_proposed_too(tmp_path: Path) -> None:
    repo = _next(tmp_path, "src/lib/a.css", "app/page.tsx", "public/print.css", "cypress/page.test.tsx")
    stack = detect_stack(repo)
    assert stack["suggestedSourceRoots"] == ["src", "app"]  # not the served assets, not a directory of tests only
    (warning,) = [w for w in seed_config(stack)["warnings"] if w["code"] == "SCOPE_EXCLUDED"]
    assert warning["count"] == 2


def test_a_workspace_gets_the_directories_beside_its_src(tmp_path: Path) -> None:
    repo = _next(tmp_path, "apps/web/src/a.css", "apps/web/components/card.tsx")
    (repo / "package.json").write_text(json.dumps({"name": "m", "workspaces": ["apps/*"]}), encoding="utf-8")
    (repo / "apps/web/package.json").write_text(json.dumps({"name": "web", "dependencies": {"react": "19"}}), encoding="utf-8")
    assert _roots(repo) == ["apps/web/src", "apps/web/components"]


def test_templates_that_write_html_are_file_ui_of_a_project_with_a_ui(tmp_path: Path) -> None:
    repo = _next(tmp_path, "app/site.css")
    for rel, text in (("views/show.erb", "<p>x</p>"), ("lib/job.php", "<?php class Job {}\n")):
        (repo / rel).parent.mkdir()
        (repo / rel).write_text(text, encoding="utf-8")
    seed = seed_config(detect_stack(repo))
    assert seed["config"]["sourceRoots"] == ["app", "views"]
    assert [(w["code"], w["count"]) for w in seed["warnings"]] == [("SOURCE_ADAPTER_MISSING", 1)]


def test_styles_in_public_stay_a_source_root_when_the_rest_holds_only_templates(tmp_path: Path) -> None:
    (tmp_path / "views").mkdir()
    (tmp_path / "views/show.erb").write_text("<p>x</p>", encoding="utf-8")
    assert detect_stack(tmp_path)["hasUi"] is False  # templates alone prove no UI: a mail service has them
    (tmp_path / "public").mkdir()
    (tmp_path / "public/a.css").write_text("a { color: red }\n", encoding="utf-8")
    seed = seed_config(detect_stack(tmp_path))
    assert seed["config"]["sourceRoots"] == ["public", "views"] and seed["config"]["adapters"] == ["css-html"]
