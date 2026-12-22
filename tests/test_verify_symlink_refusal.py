"""Audit 2026-12-22 item 13 (AD-5, AD-10): which symlinks under `sourceRoots` stop a verify run.

A run refuses a symlink it could read through: one git lists under the `sourceRoots` of a selected App scope (tracked,
or untracked and not ignored), one in the folders of a listed file, or a source root itself. What git ignores (pnpm
links every package of `node_modules`, npm and yarn fill `node_modules/.bin`) is never read, so it stops nothing.
Without git the directories of `config.NO_GIT_SKIPPED_DIRS` are left out instead.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import RAW_COLOR_CSS, enterprise_fixture, read_config, write_config
from tests.scope_git_repos import append, commit_all, git, verify_env

SYMLINK_FORBIDDEN = "SYMLINK_FORBIDDEN"
APP = "apps/web"  # a Next.js workspace: `init` suggests the folder itself, which also holds `node_modules`
CSS = f"{APP}/app/app.css"
SCOPES = ("full", "changed", "staged")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _workspace(enterprise: Path, dest: Path) -> Path:
    repo = Path(shutil.copytree(enterprise, dest))
    (repo / APP).mkdir(parents=True)
    (repo / "src").rename(repo / APP / "app")
    page = repo / APP / "app" / "index.html"  # two folders deeper than in the fixture
    page.write_text(page.read_text(encoding="utf-8").replace('"../', '"../../../'), encoding="utf-8")
    write_config(repo, {**read_config(repo), "sourceRoots": [APP]})
    return repo


def _in_git(repo: Path, ignore: str = "node_modules/\n") -> Path:
    (repo / ".gitignore").write_text(ignore, encoding="utf-8")
    git(repo, "init", "-q")
    commit_all(repo)
    return repo


def _install_packages(repo: Path, outside: Path) -> None:
    """The pnpm layout (package links into `.pnpm`), a `.bin` link, a dangling link and one out of the project."""
    modules = repo / APP / "node_modules"
    store = modules / ".pnpm" / "next@15.0.0" / "node_modules" / "next"
    store.mkdir(parents=True)
    (store / "raw.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    (modules / "next").symlink_to(Path(".pnpm/next@15.0.0/node_modules/next"), target_is_directory=True)
    (modules / ".bin").mkdir()
    (modules / ".bin" / "next").symlink_to(Path("../next/raw.css"))
    (modules / "gone").symlink_to(modules / "absent")
    outside.mkdir()
    (outside / "secret.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    (modules / "ui").symlink_to(outside, target_is_directory=True)


def _run(capsys: pytest.CaptureFixture[str], repo: Path, scope: str = "full") -> dict[str, Any]:
    return verify_env(capsys, repo, "--scope", scope)[1]


def _outcome(env: dict[str, Any]) -> tuple[Any, ...]:
    return env["exitCode"], env["status"], env["reasonCode"], [f["file"] if isinstance(f, dict) else f for f in env["checkedFiles"]]


@pytest.mark.parametrize("scope", SCOPES)
def test_item13_ignored_package_links_do_not_change_the_run(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], scope: str) -> None:
    repo = _in_git(_workspace(enterprise, tmp_path / "repo"))
    append(repo / CSS, "\n/* reviewed */\n")
    git(repo, "add", CSS)
    before = _outcome(_run(capsys, repo, scope))
    assert before[0] == 0 and before[3], before
    _install_packages(repo, tmp_path / "outside")
    assert _outcome(_run(capsys, repo, scope)) == before


def test_item13_without_git_package_and_build_folders_are_left_out(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _workspace(enterprise, tmp_path / "repo")
    before = _outcome(_run(capsys, repo))
    assert before[0] == 0 and before[3], before
    _install_packages(repo, tmp_path / "outside")
    (repo / APP / "dist").symlink_to(tmp_path / "outside", target_is_directory=True)
    assert _outcome(_run(capsys, repo)) == before


def _refused(env: dict[str, Any], rel: str) -> None:
    assert (env["exitCode"], env["status"], env["reasonCode"]) == (4, "BLOCKED", SYMLINK_FORBIDDEN), env
    assert env["error"].replace("\\", "/").endswith(rel), env["error"]  # the message has the disk path


@pytest.mark.parametrize("in_git", [True, False])
@pytest.mark.parametrize("folder", [True, False])
def test_item13_a_link_in_authored_source_is_still_refused(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], in_git: bool, folder: bool) -> None:
    repo = _workspace(enterprise, tmp_path / "repo")
    if in_git:
        _in_git(repo)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    link = repo / APP / ("linked" if folder else "linked.css")
    link.symlink_to(outside if folder else outside / "secret.css", target_is_directory=folder)
    _refused(_run(capsys, repo), link.name)  # untracked, not ignored
    if in_git:
        commit_all(repo, "link")
        for scope in SCOPES:
            _refused(_run(capsys, repo, scope), link.name)  # tracked


def test_item13_a_tracked_link_in_an_ignored_folder_is_refused(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _in_git(_workspace(enterprise, tmp_path / "repo"))
    _install_packages(repo, tmp_path / "outside")
    git(repo, "add", "-f", f"{APP}/node_modules/ui")
    _refused(_run(capsys, repo), "node_modules/ui")


@pytest.mark.parametrize("scope", SCOPES)
def test_item13_a_listed_file_behind_an_ignored_folder_link_is_refused(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], scope: str) -> None:
    """The index still lists `app/app.css`; on disk its folder is a link git ignores, so only the file shows it."""
    repo = _in_git(_workspace(enterprise, tmp_path / "repo"), ignore=f"/{APP}/app\n")
    git(repo, "add", "-f", f"{APP}/app")
    commit_all(repo, "force-added")
    (repo / APP / "app").rename(tmp_path / "moved")
    (repo / APP / "app").symlink_to(tmp_path / "moved", target_is_directory=True)
    _refused(_run(capsys, repo, scope), f"{APP}/app")


@pytest.mark.parametrize("in_git", [True, False])
def test_item13_a_source_root_that_is_a_link_is_refused(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], in_git: bool) -> None:
    repo = _workspace(enterprise, tmp_path / "repo")
    (repo / APP).rename(repo / "real")
    (repo / APP).symlink_to(repo / "real", target_is_directory=True)
    if in_git:
        _in_git(repo, ignore=f"/{APP}\n")
    _refused(_run(capsys, repo), APP)
