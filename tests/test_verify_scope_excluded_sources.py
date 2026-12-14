"""Story 6.2 (FR-22; AD-5, AD-9, AD-13): one fixture per `SCOPE_EXCLUDED` source; a gap is never `PASS`.

Each case runs a copy of the staged Reference consumer `enterprise` with App scopes `web` (`src`) and `admin`
(`admin`) in process. Every case also runs `--app-scope web` on the same tree: `uncoveredUiFileCount` and the
`SCOPE_EXCLUDED` gap equal the whole-repo run's. Git submodules: a checked-out one is listed with
`--recurse-submodules` and checked like project files; one not checked out, or an untracked nested repository, is one
`submodule` entry per directory.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import (RAW_COLOR_CSS, WEB, app_scope_repo, enterprise_fixture, git_commit_all, read_config,
                                   scope_excluded, verify, write_config)
from uxui_cli.frameworkdata import lock_file

GIT_TIMEOUT_SEC = 60
# `git submodule add` of a local path needs the file protocol (off by default since git 2.38.1).
GIT_FILE_PROTOCOL = ("-c", "protocol.file.allow=always")
GIT_USER = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
# Story 6.9b: an excluded File UI without a raw value (`raw-literal-sweep` reads excluded files too: a raw value there
# is an Issue, `tests/test_verify_raw_literal_sweep_scopes.py`); the gap alone is what these cases check.
CLEAN_CSS = ".x { margin: 0; }\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *GIT_USER, *GIT_FILE_PROTOCOL, *args], cwd=cwd, check=True, capture_output=True,
                   timeout=GIT_TIMEOUT_SEC)


def _write(repo: Path, rel: str, text: str) -> None:
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding="utf-8")


def _same_gap_with_app_scope(capsys: pytest.CaptureFixture[str], repo: Path, env: dict[str, Any], *argv: str) -> None:
    _code, scoped = verify(capsys, repo, "--app-scope", WEB, *argv)
    assert scoped["uncoveredUiFileCount"] == env["uncoveredUiFileCount"], scoped
    assert scope_excluded(scoped) == scope_excluded(env) and scoped["status"] != "PASS", scoped


def _gap_only(capsys: pytest.CaptureFixture[str], repo: Path, detail: str, count: int = 1) -> dict[str, Any]:
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert scope_excluded(env) == [{"code": "SCOPE_EXCLUDED", "count": count, "detail": detail}]
    assert env["uncoveredUiFileCount"] == count
    assert verify(capsys, repo, "--release")[0] == 1  # NO_NEW_ISSUES with a gap exits 1 under --release
    _same_gap_with_app_scope(capsys, repo, env)
    return env


def _repo(enterprise: Path, tmp_path: Path) -> Path:
    return app_scope_repo(enterprise, tmp_path / "r", legacy=False)


@pytest.mark.parametrize(("change", "detail"), [("exclude-glob", "exclude-glob"), ("generated-root", "generated-root"),
                                                ("outside-source-roots", "outside-source-roots")])
def test_story_6_2_each_declared_source_is_scope_excluded(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], change: str, detail: str) -> None:
    repo = _repo(enterprise, tmp_path)
    cfg = read_config(repo)
    if change == "exclude-glob":
        cfg["excludeGlobs"] = ["src/skip/**"]
        _write(repo, "src/skip/a.css", CLEAN_CSS)
    elif change == "generated-root":
        cfg["generatedRoots"] = [*cfg.get("generatedRoots", []), "build"]
        _write(repo, "build/a.css", CLEAN_CSS)
    else:
        _write(repo, "pages/a.css", CLEAN_CSS)
    write_config(repo, cfg)
    _gap_only(capsys, repo, detail)


def test_story_6_2_runtime_dir_without_lock_is_scope_excluded(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path)
    lock_file(repo).unlink()
    _write(repo, "vendor/rulebook/x.css", RAW_COLOR_CSS)
    code, env = verify(capsys, repo)
    assert env["status"] != "PASS" and [g["detail"] for g in scope_excluded(env)] == ["runtime-dir-without-lock"], env
    assert scope_excluded(env)[0]["count"] == env["uncoveredUiFileCount"] == len(list((repo / "vendor/rulebook").rglob("*.css")))


def test_story_6_2_narrowed_source_roots_leave_one_file_scope_excluded(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path)
    (repo / "src/clean").mkdir()
    (repo / "src/app.css").rename(repo / "src/clean/app.css")
    for name in ("app.js", "index.html"):  # `index.html` links the Runtime relative to `src/`
        (repo / "src" / name).unlink()
    _write(repo, "src/dirty/a.css", CLEAN_CSS)
    cfg = read_config(repo)
    next(s for s in cfg["scopes"] if s["name"] == WEB)["sourceRoots"] = ["src/clean"]
    write_config(repo, cfg)
    _gap_only(capsys, repo, "outside-source-roots")
    git_commit_all(repo)
    css = repo / "src/clean/app.css"
    css.write_text(css.read_text(encoding="utf-8") + "\n/* edit */\n", encoding="utf-8")
    code, env = verify(capsys, repo, "--scope", "changed")
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert scope_excluded(env)[0]["count"] >= 1 and "outside-source-roots" in scope_excluded(env)[0]["detail"]


def _sub_repo(path: Path) -> Path:
    _write(path, "x.css", RAW_COLOR_CSS)
    subprocess.run(["git", "init", "-q"], cwd=path, check=True, capture_output=True, timeout=GIT_TIMEOUT_SEC)
    _git(path, "add", "-A")
    _git(path, "commit", "-qm", "sub")
    return path


def test_story_6_2_checked_out_submodule_files_are_checked(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path)
    _git(repo, "submodule", "add", "-q", str(_sub_repo(tmp_path / "lib")), "src/lib")
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env
    assert [(i["ruleId"], i["file"]) for i in env["issues"]] == [("FND-001", "src/lib/x.css")]
    assert env["uncoveredUiFileCount"] == 0


@pytest.mark.parametrize("case", ["not-checked-out", "untracked-nested-repo"])
def test_story_6_2_submodule_not_checked_out_or_nested_repo_is_scope_excluded(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], case: str) -> None:
    repo = _repo(enterprise, tmp_path)
    if case == "not-checked-out":
        _git(repo, "submodule", "add", "-q", str(_sub_repo(tmp_path / "lib")), "src/lib")
        git_commit_all(repo)
        _git(repo, "submodule", "deinit", "-q", "-f", "src/lib")
    else:
        _sub_repo(repo / "src" / "nested")
    env = _gap_only(capsys, repo, "submodule")
    assert env["status"] != "PASS"
