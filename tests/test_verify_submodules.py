"""PRD §3 File UI; AD-13: files inside a checked-out git submodule are project files in every Scope.

`full` also reads the ones git does not track yet; `changed` compares each submodule with the commit the base
recorded for it. What changed but cannot be read is a `SCOPE_EXCLUDED` gap (detail `submodule`): never `N/A`, never
`PASS`, and never a blocked run (exit 0 without `--release`).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, scope_excluded
from tests.submodule_repos import add_submodule, commit, git, new_repo
from tests.sweep_repos import sweep_repo, verify, write

RAW = ".bad { color: #ff0000; }\n"
CLEAN = ".x { margin: 0; }\n"
LIB = "src/ui"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


@pytest.fixture
def repo(enterprise: Path, tmp_path: Path) -> Path:
    """A committed project with the submodule `src/ui` (`ui.css`, clean), which holds the submodule `icons`."""
    icons = new_repo(tmp_path / "icons", {"icons.css": CLEAN})
    ui = new_repo(tmp_path / "ui", {"ui.css": CLEAN})
    add_submodule(ui, icons, "icons")
    commit(ui, "icons")
    made = sweep_repo(enterprise, tmp_path / "repo", release=True)
    add_submodule(made, ui, LIB)
    git(made, "submodule", "update", "-q", "--init", "--recursive")
    commit(made, "base")
    return made


def _failing(env: dict[str, Any]) -> set[str]:
    return {i["file"] for i in env["issues"]}


def _gap(env: dict[str, Any], code: int) -> None:
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert "submodule" in scope_excluded(env)[0]["detail"].split(","), env


@pytest.mark.parametrize("rel", [f"{LIB}/new.css", f"{LIB}/icons/new.css"])
def test_full_checks_untracked_files_of_a_submodule(repo: Path, rel: str) -> None:
    assert verify(repo)[0]["status"] == "PASS"  # control: clean submodules are no gap
    write(repo, {rel: RAW, f"{LIB}/.gitignore": "ignored.css\n", f"{LIB}/ignored.css": RAW})
    env, code = verify(repo)
    assert (env["status"], code, _failing(env)) == ("FAIL", 1, {rel}), env


@pytest.mark.parametrize("edit", ["work-tree", "untracked", "commit-in-submodule", "commit-in-both", "nested"])
def test_changed_checks_what_changed_inside_a_submodule(repo: Path, edit: str) -> None:
    rel = f"{LIB}/icons/icons.css" if edit == "nested" else f"{LIB}/new.css" if edit == "untracked" else f"{LIB}/ui.css"
    base = git(repo, "rev-parse", "HEAD")
    write(repo, {rel: RAW})
    if edit.startswith("commit"):
        commit(repo / LIB)
    if edit == "commit-in-both":
        commit(repo)
    env, code = verify(repo, scope="changed", base=base)
    assert (env["status"], code, _failing(env)) == ("FAIL", 1, {rel}), env
    assert env["changedFiles"] == [rel]


def test_changed_reads_every_file_of_a_new_submodule(repo: Path) -> None:
    git(repo, "rm", "-q", "--cached", LIB)
    git(repo, "commit", "-qm", "without")
    git(repo, "add", LIB)
    write(repo, {f"{LIB}/ui.css": RAW})
    env, code = verify(repo, scope="changed")
    assert (code, _failing(env)) == (1, {f"{LIB}/ui.css"}), env
    assert set(env["changedFiles"]) == {f"{LIB}/ui.css", f"{LIB}/icons/icons.css"}


def test_changed_without_a_change_in_a_submodule_is_not_applicable(repo: Path) -> None:
    for scope in ("changed", "staged"):
        env, code = verify(repo, scope=scope)
        assert (env["status"], env["reasonCode"], code) == ("N/A", "NO_CHANGED_FILES", 0), env


def test_changed_submodule_not_checked_out_is_a_gap(repo: Path, tmp_path: Path) -> None:
    write(repo, {f"{LIB}/ui.css": RAW})
    new = commit(repo / LIB)
    git(repo / LIB, "push", "-q", "origin", "HEAD:refs/heads/next")
    git(repo, "submodule", "deinit", "-q", "-f", LIB)
    git(repo, "update-index", "--cacheinfo", f"160000,{new},{LIB}")
    env, code = verify(repo, scope="changed")
    _gap(env, code)
    assert env["changedFiles"] == [] and env["uncoveredUiFileCount"] >= 1


def test_staged_submodule_commit_is_a_gap_and_other_files_are_checked(repo: Path) -> None:
    write(repo, {f"{LIB}/ui.css": RAW})
    commit(repo / LIB)
    git(repo, "add", LIB)
    env, code = verify(repo, scope="staged")
    _gap(env, code)
    write(repo, {"src/app2.css": RAW})
    git(repo, "add", "src/app2.css")
    env, code = verify(repo, scope="staged")
    assert (code, _failing(env)) == (1, {"src/app2.css"}), env


def test_base_commit_missing_from_a_shallow_submodule_is_a_gap(repo: Path, tmp_path: Path) -> None:
    source = tmp_path / "ui"
    write(source, {"ui.css": CLEAN + "/* 2 */\n"})
    new = commit(source)
    (repo / LIB).rename(tmp_path / "old-work-tree")  # moved, not deleted: git objects are read-only on Windows
    (repo / ".git" / "modules").rename(tmp_path / "old-modules")
    git(repo, "clone", "-q", "--depth", "1", source.as_uri(), LIB)
    assert git(repo / LIB, "rev-parse", "HEAD") == new
    env, code = verify(repo, scope="changed")
    _gap(env, code)
    write(repo, {f"{LIB}/ui.css": RAW})
    env, code = verify(repo, scope="changed")
    assert (code, _failing(env)) == (1, {f"{LIB}/ui.css"}), env


@pytest.mark.skipif(os.name == "nt", reason="the monitor of this test is a POSIX shell script")
@pytest.mark.parametrize("where", [".", LIB])
def test_no_scope_starts_the_file_monitor_a_repository_names(repo: Path, tmp_path: Path, where: str) -> None:
    ran, monitor = tmp_path / "ran", tmp_path / "monitor.sh"
    monitor.write_text(f"#!/bin/sh\ntouch '{ran}'\n", encoding="utf-8")
    monitor.chmod(0o755)
    git(repo / where, "config", "core.fsmonitor", str(monitor))
    for scope in ("full", "changed", "staged"):
        verify(repo, scope=scope)
    assert not ran.exists()
