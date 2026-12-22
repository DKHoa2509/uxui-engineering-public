"""AD-2, AD-5: reading a project starts no program its git config names (clean filters, hooks), and the changed list
stays right without them: a changed file is never missed, at worst an unchanged filtered file is listed too.

The marker commands are `sh` text: git runs filters through its own shell on Windows as well.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.submodule_repos import add_submodule, commit, git, new_repo
from tests.sweep_repos import sweep_repo, verify, write
from uxui_cli.kernel import git_diff_names, git_status_porcelain, git_worktree_changes

TIMEOUT = 60
OLD = 1_500_000_000  # older than the index: git trusts size and time of the file, it does not read it
UPPER = "tr a-z A-Z"  # LFS-like: what git stores is not what is on disk
CHANGED = ".z { margin: 1px; }\n"


def _settle(repo: Path, *rels: str) -> None:
    for rel in rels:
        os.utime(repo / rel, (OLD, OLD))


def _filtered(path: Path, name: str = "big") -> Path:
    """`a.css` and `b.css`, committed through the filter `name` and clean for git."""
    repo = new_repo(path, {"plain.txt": "x\n"})
    git(repo, "config", "--add", f"filter.{name}.clean", UPPER)
    write(repo, {".gitattributes": f"*.css filter={name}\n", "a.css": ".a { margin: 0; }\n", "b.css": ".b { margin: 0; }\n"})
    _settle(repo, "a.css", "b.css")
    commit(repo)
    assert git(repo, "show", "HEAD:a.css") == ".A { MARGIN: 0; }"
    return repo


def _mark(ran: Path) -> str:
    return f"echo x >> '{ran.as_posix()}'; cat"


def _names(repo: Path, *, cached: bool = False) -> list[str] | None:
    return git_diff_names(repo, "HEAD", cached=cached, timeout=TIMEOUT)


@pytest.mark.parametrize("required", [False, True])
@pytest.mark.parametrize("name", ["big", "a=b", "x.y", "Tệp"])
@pytest.mark.parametrize("key", ["clean", "process"])
def test_no_filter_of_the_repository_starts(tmp_path: Path, key: str, name: str, required: bool) -> None:
    repo, ran = _filtered(tmp_path / "repo", name), tmp_path / "ran"
    git(repo, "config", f"filter.{name}.{key}", _mark(ran))
    git(repo, "config", f"filter.{name}.required", str(required).lower())
    write(repo, {"b.css": CHANGED})
    os.utime(repo / "a.css")  # same bytes, new time: git would ask the filter
    names = _names(repo)
    assert names is not None and "b.css" in names and set(names) <= {"a.css", "b.css"}
    assert _names(repo, cached=True) == []
    changes = git_worktree_changes(repo)
    assert changes is not None and " M b.css" in changes
    assert " M b.css" in (git_status_porcelain(repo) or "")
    assert not ran.exists()
    git(repo, "config", f"filter.{name}.required", "false")  # `cat` is no real `process` filter: do not fail on it
    git(repo, "status", "--porcelain")  # control: git itself starts it
    assert ran.exists()


def test_a_filter_of_the_user_does_not_start(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, ran, home = _filtered(tmp_path / "repo"), tmp_path / "ran", tmp_path / "home"
    git(repo, "config", "--unset", "filter.big.clean")
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home))
    git(repo, "config", "--file", str(home / ".gitconfig"), "filter.big.clean", _mark(ran))
    write(repo, {"b.css": CHANGED})
    os.utime(repo / "a.css")
    names = _names(repo)
    assert names is not None and "b.css" in names
    assert not ran.exists()


def test_changed_list_with_a_clean_filter(tmp_path: Path) -> None:
    repo = _filtered(tmp_path / "repo")
    git(repo, "config", "filter.big.required", "true")
    assert _names(repo) == []
    write(repo, {"b.css": ".c { margin: 0; }\n"})  # same size as before
    assert _names(repo) == ["b.css"]
    git(repo, "add", "b.css")
    assert _names(repo, cached=True) == ["b.css"]


@pytest.mark.parametrize("config_hook", [False, True])
def test_no_hook_starts_when_git_refreshes_the_index(tmp_path: Path, config_hook: bool) -> None:
    repo, ran = new_repo(tmp_path / "repo", {"a.css": CHANGED}), tmp_path / "ran"
    if config_hook:  # git 2.54; an older git ignores the keys
        git(repo, "config", "hook.x.command", _mark(ran))
        git(repo, "config", "hook.x.event", "post-index-change")
    else:
        hook = repo / ".git" / "hooks" / "post-index-change"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f"#!/bin/sh\n{_mark(ran)}\n", encoding="utf-8", newline="\n")
        hook.chmod(0o755)
    for read in (_names, git_worktree_changes, git_status_porcelain):
        _settle(repo, "a.css")
        assert not read(repo)
    assert not ran.exists()


def test_verify_starts_no_filter_in_a_repository_or_its_submodule(tmp_path_factory: pytest.TempPathFactory,
                                                                  tmp_path: Path) -> None:
    ui = new_repo(tmp_path / "ui", {"ui.css": ".x { margin: 0; }\n", ".gitattributes": "*.css filter=big\n"})
    repo = sweep_repo(enterprise_fixture(tmp_path_factory), tmp_path / "repo", release=True)
    write(repo, {".gitattributes": "*.css filter=big\n"})
    add_submodule(repo, ui, "src/ui")
    commit(repo)
    ran = tmp_path / "ran"
    for where in (repo, repo / "src/ui"):
        git(where, "config", "filter.big.clean", _mark(ran))
        git(where, "config", "filter.big.required", "true")
    write(repo, {"src/ui/ui.css": ".bad { color: #ff0000; }\n"})
    os.utime(repo / "src/app.css")
    for scope in ("full", "changed", "staged"):
        env, _code = verify(repo, scope=scope)
        assert ("src/ui/ui.css" in {i["file"] for i in env["issues"]}) == (scope != "staged"), env
    assert not ran.exists()


def test_a_filter_name_that_cannot_be_passed_on_stops_the_call(tmp_path: Path) -> None:
    repo = new_repo(tmp_path / "repo", {"a.css": CHANGED})
    with (repo / ".git" / "config").open("ab") as config:
        config.write(b'[user "\xff"]\n\tx = 1\n')
    assert _names(repo) == []  # only the name of a filter or hook matters
    with (repo / ".git" / "config").open("ab") as config:
        config.write(b'[filter "\xff"]\n\tclean = cat\n')
    assert _names(repo) is None
    assert git_worktree_changes(repo) is None
