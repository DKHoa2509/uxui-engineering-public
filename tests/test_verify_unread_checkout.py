"""AD-9, AD-13: a checkout that does not hold everything never gives a silent `PASS` or `N/A`.

- Sparse checkout: a File UI the index has and the work tree left out is a `SCOPE_EXCLUDED` gap (`sparse-checkout`);
  a file merely deleted from the work tree is not. The run is not blocked (exit 0 without `--release`).
- Shallow clone: `changed` with an upstream and no common ancestor is `BASE_NOT_FOUND`, never a silent `HEAD`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture, scope_excluded
from tests.submodule_repos import commit, git, new_repo
from tests.sweep_repos import sweep_repo, verify, write

RAW = ".bad { color: #ff0000; }\n"
HIDDEN = "src/extra/bad.css"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _repo(enterprise: Path, tmp_path: Path) -> Path:
    repo = sweep_repo(enterprise, tmp_path / "repo", {HIDDEN: RAW, "docs/a.md": "x\n"}, release=True)
    commit(repo, "base")
    return repo


def _hide(repo: Path, folder: str) -> None:
    git(repo, "sparse-checkout", "set", "--no-cone", "/*", f"!/{folder}/")


def test_full_counts_a_file_left_out_by_a_sparse_checkout(enterprise: Path, tmp_path: Path) -> None:
    repo = _repo(enterprise, tmp_path)
    _hide(repo, "src/extra")
    assert not (repo / HIDDEN).exists()
    env, code = verify(repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert scope_excluded(env) == [{"code": "SCOPE_EXCLUDED", "count": 1, "detail": "sparse-checkout"}]
    env, code = verify(repo, release=True)
    assert code == 1 and env["certifiesFullRepo"] is False, env


def test_sparse_checkout_without_file_ui_or_a_deleted_file_is_no_gap(enterprise: Path, tmp_path: Path) -> None:
    repo = _repo(enterprise, tmp_path)
    _hide(repo, "docs")
    (repo / HIDDEN).unlink()  # deleted from the work tree: not in the project any more
    env, code = verify(repo)
    assert (code, env["status"], env["conformanceGaps"]) == (0, "PASS", []), env


def test_changed_file_outside_the_sparse_checkout_is_not_no_change(enterprise: Path, tmp_path: Path) -> None:
    repo = _repo(enterprise, tmp_path)
    write(repo, {HIDDEN: RAW + RAW})
    base = git(repo, "rev-parse", "HEAD")
    commit(repo)
    _hide(repo, "src/extra")
    env, code = verify(repo, scope="changed", base=base)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert "sparse-checkout" in scope_excluded(env)[0]["detail"].split(",")


def test_staged_run_reads_the_index_whatever_is_checked_out(enterprise: Path, tmp_path: Path) -> None:
    repo = _repo(enterprise, tmp_path)
    write(repo, {HIDDEN: RAW + RAW})
    git(repo, "add", HIDDEN)
    git(repo, "update-index", "--skip-worktree", HIDDEN)
    (repo / HIDDEN).unlink()
    env, code = verify(repo, scope="staged")
    assert (code, {i["file"] for i in env["issues"]}) == (1, {HIDDEN}), env


def _tracking_clone(enterprise: Path, tmp_path: Path, *, shallow: bool) -> Path:
    """Branch `feat` (one commit with a raw color) tracking `origin/main`, which moved on two commits since."""
    origin = sweep_repo(enterprise, tmp_path / "origin")
    new_repo(origin, {})
    clone = tmp_path / "clone"
    depth = ("--depth", "1") if shallow else ()
    git(tmp_path, "clone", "-q", *depth, origin.as_uri(), str(clone))
    git(clone, "checkout", "-q", "-b", "feat", "--track", "origin/main")
    write(clone, {"src/feat.css": RAW})
    commit(clone)
    for n in range(2):
        write(origin, {"notes.txt": f"{n}\n"})
        commit(origin)
    git(clone, "fetch", "-q", *depth)
    return clone


def test_changed_in_a_shallow_clone_without_common_ancestor_is_an_error(enterprise: Path, tmp_path: Path) -> None:
    clone = _tracking_clone(enterprise, tmp_path, shallow=True)
    env, code = verify(clone, scope="changed")
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "BASE_NOT_FOUND"), env
    assert "--unshallow" in env["error"]
    env, code = verify(clone, scope="changed", base="HEAD~1")  # control: a base this clone has
    assert (code, env["changedFiles"]) == (1, ["src/feat.css"]), env


def test_changed_uses_the_fork_point_or_head_without_upstream(enterprise: Path, tmp_path: Path) -> None:
    clone = _tracking_clone(enterprise, tmp_path, shallow=False)
    env, code = verify(clone, scope="changed")
    assert (code, env["baseRef"], env["changedFiles"]) == (1, "origin/main", ["src/feat.css"]), env
    git(clone, "branch", "--unset-upstream")
    env, code = verify(clone, scope="changed")
    assert (code, env["status"], env["baseRef"]) == (0, "N/A", "HEAD"), env
