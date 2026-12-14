"""NFC is a report identity, not a way to guess which disk entry or index blob to read."""
from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.scope_git_repos import commit_all, git
from tests.sweep_repos import sweep_issues, sweep_repo, verify, write
from uxui_cli.kernel import InvalidError
from uxui_cli.verify import staged_index_view

NFC = "lib/Màu/Thẻ.ts"
# Mixed spelling makes normalizing the complete path to NFC *or* NFD incorrect on a byte-preserving filesystem.
DISK = "lib/Màu/" + unicodedata.normalize("NFD", "Thẻ.ts")
RAW = "export const RED = '#ff0000';\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def test_mixed_spelling_swept_outside_source_roots_on_disk_and_in_index(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {DISK: RAW})
    env, code = verify(repo)
    assert (code, [i["file"] for i in sweep_issues(env)]) == (1, [NFC]), (env["reasonCode"], env)
    git(repo, "init", "-q")
    commit_all(repo)
    write(repo, {DISK: RAW + "// staged\n"})
    git(repo, "add", "--all")
    for scope in ("full", "changed", "staged"):
        env, code = verify(repo, scope=scope)
        assert (code, [i["file"] for i in sweep_issues(env)]) == (1, [NFC]), (env["reasonCode"], env)
    write(repo, {DISK: "export const RED = 'clean';\n"})
    staged, _ = verify(repo, scope="staged")
    changed, _ = verify(repo, scope="changed")
    assert [i["file"] for i in sweep_issues(staged)] == [NFC] and not sweep_issues(changed)


@pytest.mark.parametrize(("old", "new"), [(NFC, DISK), (DISK, NFC)])
def test_unstaged_unicode_rename_reads_the_only_live_spelling(
        enterprise: Path, tmp_path: Path, old: str, new: str) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {old: "export const RED = 'clean';\n"})
    git(repo, "init", "-q")
    commit_all(repo)
    (repo / old).unlink()
    write(repo, {new: RAW})
    # An unstaged rename can enumerate both the deleted index name and the live untracked name.
    for scope in ("full", "changed"):
        env, code = verify(repo, scope=scope)
        assert (code, [i["file"] for i in sweep_issues(env)]) == (1, [NFC]), env


def test_repeated_name_is_safe_but_distinct_nfc_aliases_block_verification(
        enterprise: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Simulate enumeration even on filesystems that cannot create two canonically equivalent names.
    repo = sweep_repo(enterprise, tmp_path / "repo", {DISK: RAW})
    names = ["src/app.css", "src/index.html", DISK, DISK]
    monkeypatch.setattr("uxui_cli.verify.project_files.git_marker_root", lambda root: None)
    monkeypatch.setattr("uxui_cli.verify.project_files._walk", lambda root: names)
    env, code = verify(repo)
    assert (code, [i["file"] for i in sweep_issues(env)]) == (1, [NFC]), env
    write(repo, {NFC: RAW})
    names.append(NFC)
    env, code = verify(repo)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "INVALID_INPUT"), env
    monkeypatch.setattr("uxui_cli.verify.project_files.git_marker_root", lambda root: repo)
    monkeypatch.setattr("uxui_cli.verify.project_files.git_project_files", lambda *args, **kwargs: names)
    env, code = verify(repo)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "INVALID_INPUT"), env


def test_index_cannot_overwrite_a_distinct_spelling_even_for_identical_blobs(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    index = {rel: ("100644", "a" * 40) for rel in (DISK, NFC)}
    monkeypatch.setattr("uxui_cli.verify.index_view.git_work_tree_root", lambda *args: tmp_path)
    monkeypatch.setattr("uxui_cli.verify.index_view.git_index", lambda *args: index)
    with pytest.raises(InvalidError, match="NFC"):
        staged_index_view(tmp_path, 5)
