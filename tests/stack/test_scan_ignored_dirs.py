"""Stack detection leaves out what is no source of the project: virtual environments, package output, git-ignored
files. The same names as ordinary source directories, and tracked files, stay."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from uxui_cli.context import detect_stack

PAGE = "<!doctype html><title>t</title>\n"


def _write(root: Path, *rels: str) -> None:
    for rel in rels:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(PAGE, encoding="utf-8")


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.mark.parametrize("rel", ["venv/lib/a/index.html", "Pods/Lib/index.html", "py/site-packages/a/index.html",
                                 ".tox/py/a.html"])
def test_dependency_directories_are_not_ui(tmp_path: Path, rel: str) -> None:
    _write(tmp_path, rel)
    assert detect_stack(tmp_path)["hasUi"] is False


def test_virtual_environment_of_any_name_is_not_ui(tmp_path: Path) -> None:
    _write(tmp_path, "env/share/doc/index.html", "tools/py311/components/a.html")
    for env in ("env", "tools/py311"):
        (tmp_path / env / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
    stack = detect_stack(tmp_path)
    assert stack["hasUi"] is False and stack["componentDirs"] == []


@pytest.mark.parametrize("manifest", ["Cargo.toml", "pom.xml"])
def test_target_is_build_output_only_beside_its_manifest(tmp_path: Path, manifest: str) -> None:
    _write(tmp_path, "target/doc/index.html")
    assert detect_stack(tmp_path)["hasUi"] is True
    (tmp_path / manifest).write_text("", encoding="utf-8")
    assert detect_stack(tmp_path)["hasUi"] is False


def test_directory_named_env_without_an_environment_stays(tmp_path: Path) -> None:
    _write(tmp_path, "src/env/index.html")
    assert detect_stack(tmp_path)["uiExtensions"] == {".html": 1}


def test_git_ignored_files_are_left_out_and_tracked_ones_stay(tmp_path: Path) -> None:
    _write(tmp_path, "src/a.html", "report/components/b.html", "report/kept.html", "sub/c.html")
    (tmp_path / "report/package.json").write_text("{broken", encoding="utf-8")
    assert detect_stack(tmp_path)["uiExtensions"] == {".html": 4}  # control: outside git nothing is ignored
    _git(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_text("report/\n", encoding="utf-8")
    _git(tmp_path, "add", "-f", "report/kept.html")
    stack = detect_stack(tmp_path)
    assert stack["uiExtensions"] == {".html": 3}
    assert stack["componentDirs"] == [] and stack["manifestErrors"] == []


def test_nested_repo_does_not_stop_the_ignore_check(tmp_path: Path) -> None:
    _write(tmp_path, "src/a.html", "nested/b.html", "report/c.html")
    for repo in (tmp_path, tmp_path / "nested"):
        _git(repo, "init", "-q")
    (tmp_path / ".gitignore").write_text("report/\n", encoding="utf-8")
    assert detect_stack(tmp_path)["uiExtensions"] == {".html": 2}


def test_project_inside_an_ignored_directory_is_read_whole(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_text("work/\n", encoding="utf-8")
    _write(tmp_path, "work/app/src/a.html")
    assert detect_stack(tmp_path / "work/app")["uiExtensions"] == {".html": 1}
