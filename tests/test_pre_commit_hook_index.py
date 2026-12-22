"""Audit 2026-12-22 item 12 (FR-11, AD-13): the README hook checks what every kind of `git commit` will commit.

`git commit -a` and `git commit <file>` build a temporary index in the git directory and name it to the hook in
`GIT_INDEX_FILE`; `--scope staged` reads that index, never the `.git/index` it replaces. Real `git commit` runs with
the README snippet (the `consumer` fixture of `test_pre_commit_hook_snippet`). Only an index directly in the git
directory of the checked work tree counts: any other one, and every other `GIT_*` variable, is still ignored. Not a
`test_verify*` module: `git commit` starts the hook, which starts the CLI (exec guard scope).
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.test_pre_commit_hook_snippet import CLEAN_CSS, RAW_COLOR_CSS, _executable, _git, consumer  # noqa: F401
from uxui_cli.main import main

Consumer = tuple[Path, dict[str, str]]
APP_CSS = "src/app.css"


def _append(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + "\n" + text, encoding="utf-8")


def _head(repo: Path, env: dict[str, str]) -> str:
    return _git(repo, env, "rev-parse", "HEAD", check=True).stdout.strip()


def _commit(repo: Path, env: dict[str, str], *args: str) -> tuple[bool, str]:
    """(whether a commit was made, everything git and the hook printed)."""
    before = _head(repo, env)
    r = _git(repo, env, "commit", "-m", "change", *args)
    made = _head(repo, env) != before
    assert made == (r.returncode == 0), r.stdout + r.stderr
    return made, r.stdout + r.stderr


@pytest.mark.parametrize("args", [("-a",), (APP_CSS,), ("--include", APP_CSS)])
def test_item12_commit_that_builds_its_own_index_is_checked(consumer: Consumer, args: tuple[str, ...]) -> None:  # noqa: F811
    repo, env = consumer
    _append(repo / APP_CSS, RAW_COLOR_CSS)
    made, out = _commit(repo, env, *args)
    assert not made and "FND-001" in out, out
    _git(repo, env, "checkout", "--", APP_CSS, check=True)
    _append(repo / APP_CSS, CLEAN_CSS)
    made, out = _commit(repo, env, *args)
    assert made, out
    assert CLEAN_CSS in _git(repo, env, "show", f"HEAD:{APP_CSS}", check=True).stdout


def test_item12_added_file_is_checked_and_an_unstaged_edit_is_not(consumer: Consumer) -> None:  # noqa: F811
    repo, env = consumer
    _append(repo / APP_CSS, CLEAN_CSS)
    _git(repo, env, "add", APP_CSS, check=True)
    _append(repo / APP_CSS, RAW_COLOR_CSS)  # on disk only: not part of this commit
    made, out = _commit(repo, env)
    assert made, out
    _git(repo, env, "add", APP_CSS, check=True)
    made, out = _commit(repo, env)
    assert not made and "FND-001" in out, out


def test_item12_commit_of_one_file_does_not_check_another_staged_file(consumer: Consumer) -> None:  # noqa: F811
    repo, env = consumer
    (repo / "src" / "raw.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    _git(repo, env, "add", "src/raw.css", check=True)  # staged, but `git commit <file>` leaves it out
    _append(repo / APP_CSS, CLEAN_CSS)
    made, out = _commit(repo, env, APP_CSS)
    assert made, out
    made, out = _commit(repo, env)
    assert not made and "FND-001" in out, out


def test_item12_config_is_read_from_the_index_of_the_commit(consumer: Consumer) -> None:  # noqa: F811
    repo, env = consumer
    cfg = repo / "design.config.json"
    cfg.write_text(json.dumps({**json.loads(cfg.read_text(encoding="utf-8")), "tier": "bogus"}), encoding="utf-8")
    made, out = _commit(repo, env, "-a")
    assert not made and "CONFIG_INVALID" in out, out


def test_item12_linked_worktree_commit_is_checked(consumer: Consumer) -> None:  # noqa: F811
    repo, env = consumer
    linked = repo.parent / "linked"
    _git(repo, env, "worktree", "add", "-q", str(linked), check=True)
    for args in (("-a",), (APP_CSS,)):
        _append(linked / APP_CSS, RAW_COLOR_CSS)
        made, out = _commit(linked, env, *args)
        assert not made and "FND-001" in out, out
        _git(linked, env, "checkout", "--", APP_CSS, check=True)


@pytest.mark.parametrize("command", ["uxui verify --scope staged --project apps/web",
                                     "cd apps/web && uxui verify --scope staged"])
def test_item12_project_in_a_subdirectory_is_checked(consumer: Consumer, command: str) -> None:  # noqa: F811
    repo, env = consumer
    top = repo.parent / "mono"
    shutil.copytree(repo, top / "apps" / "web", ignore=shutil.ignore_patterns(".git"))
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        _git(top, env, *args, check=True)
    _executable(top / ".git" / "hooks" / "pre-commit", f"#!/bin/sh\n{command}\n")
    _append(top / "apps" / "web" / APP_CSS, RAW_COLOR_CSS)
    for args in (("-a",), (f"apps/web/{APP_CSS}",)):
        made, out = _commit(top, env, *args)
        assert not made and "FND-001" in out, out


def _verify(capsys: pytest.CaptureFixture[str], repo: Path, scope: str) -> dict[str, Any]:
    capsys.readouterr()
    main(["verify", "--project", str(repo), "--scope", scope, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return env


def _raw_index(repo: Path, env: dict[str, str], index: Path) -> Path:
    """`index`: a copy of the repo's index with a raw colour staged in `src/app.css`; the work tree is clean again."""
    shutil.copyfile(repo / ".git" / "index", index)
    _append(repo / APP_CSS, RAW_COLOR_CSS)
    _git(repo, {**env, "GIT_INDEX_FILE": str(index)}, "add", APP_CSS, check=True)
    _git(repo, env, "checkout", "--", APP_CSS, check=True)
    return index


def test_item12_only_an_index_of_the_checked_git_directory_counts(
        consumer: Consumer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo, env = consumer
    linked = tmp_path / "linked"
    _git(repo, env, "worktree", "add", "-q", str(linked), check=True)
    own = _raw_index(repo, env, repo / ".git" / "next-index-1.lock")
    monkeypatch.setenv("GIT_INDEX_FILE", str(own))
    assert _verify(capsys, repo, "staged")["status"] == "FAIL"
    assert _verify(capsys, repo, "changed")["reasonCode"] == "NO_CHANGED_FILES"  # the work tree, not that index
    assert _verify(capsys, linked, "staged")["reasonCode"] == "NO_CHANGED_FILES"  # another work tree's index
    monkeypatch.chdir(repo)
    monkeypatch.setenv("GIT_INDEX_FILE", os.path.join(".git", own.name))  # as git names it to a hook
    assert _verify(capsys, repo, "staged")["status"] == "FAIL"
    foreign = [_raw_index(repo, env, tmp_path / "outside-index"),
               _raw_index(repo, env, repo / ".git" / "worktrees" / "linked" / "next-index-2.lock"),
               repo / ".git" / "absent-index"]
    for index in foreign:
        monkeypatch.setenv("GIT_INDEX_FILE", str(index))
        assert _verify(capsys, repo, "staged")["reasonCode"] == "NO_CHANGED_FILES", index


def test_item12_other_git_variables_are_still_removed(
        consumer: Consumer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:  # noqa: F811
    repo, env = consumer
    monkeypatch.setenv("GIT_INDEX_FILE", str(_raw_index(repo, env, repo / ".git" / "next-index-1.lock")))
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR"):
        monkeypatch.setenv(name, str(tmp_path / "nowhere"))
    assert _verify(capsys, repo, "staged")["status"] == "FAIL"
