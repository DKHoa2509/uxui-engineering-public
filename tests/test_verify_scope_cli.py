"""Story 3.5 (FR-11, AD-5, AD-13): `--scope changed` and `--scope staged` resolved through git.

- AC 1-2: `changed` holds untracked directories (`--untracked-files=all`) and tracked edits not yet committed.
- AC 3: `staged` checks the index content, not the disk; a clean index is `NO_NEW_ISSUES` / `SCOPE_EXCLUDED`
  `partial-scope`, never `PASS`; a CSS-only Scope runs (the CSS+HTML condition is `--scope full` only).
- AC 4: a project in a subdirectory of the git repo: NFC project-relative paths, `projectRoot`, files outside
  `sourceRoots` only counted, `--release` refused.
- AC 6 (part): CLI, MCP `uxui_verify` and `verify.resolve_scope` give the same Scope file.
The baseline-cli test of MV-02 / TP-02 is `tests/test_verify_changed_scope_baseline.py`; edge cases, base and
the config key are in `tests/test_verify_scope_edges.py`.
"""
from __future__ import annotations

import shutil
import unicodedata
from pathlib import Path

import pytest

from tests.regression import build_fixtures
from tests.scope_git_repos import CLEAN_EDIT, RAW_COLOR_CSS, append, commit_all, committed_copy, git, mcp_verify_env, verify_env
from uxui_cli.config import DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS
from uxui_cli.verify import resolve_scope

ROOT = Path(__file__).resolve().parents[1]
PARTIAL_SCOPE_GAP = {"code": "SCOPE_EXCLUDED", "detail": "partial-scope"}
NFC_NAME = "src/thành-phần.css"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s35"))
    return fixtures / "enterprise"


def _issues(env: dict) -> list[tuple[str, str]]:
    return [(i["ruleId"], i.get("file", "")) for i in env["issues"]]


def _partial_scope(env: dict) -> dict:
    gap = next(g for g in env["conformanceGaps"] if g["code"] == PARTIAL_SCOPE_GAP["code"])
    assert {k: gap[k] for k in PARTIAL_SCOPE_GAP} == PARTIAL_SCOPE_GAP and gap["count"] >= 1, env["conformanceGaps"]
    return gap


# --- AC 1-2: changed = work tree vs base, untracked directories included -------------------------------------

def test_story_3_5_changed_scope_lists_files_of_an_untracked_directory(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "untracked")
    (repo / "src" / "widgets").mkdir()
    (repo / "src" / "widgets" / "new.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    code, env = verify_env(capsys, repo, "--scope", "changed")
    assert (code, env["status"]) == (1, "FAIL")
    assert _issues(env) == [("FND-001", "src/widgets/new.css")]
    assert env["changedFiles"] == ["src/widgets/new.css"] and env["scopeFileCount"] == 1
    assert env["scope"] == "changed" and env["baseRef"] == "HEAD" and env["base"] == git(repo, "rev-parse", "HEAD")
    _partial_scope(env)


def test_story_3_5_changed_scope_holds_an_uncommitted_edit_of_a_tracked_file(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "tracked")
    append(repo / "src" / "app.css", RAW_COLOR_CSS)
    code, env = verify_env(capsys, repo, "--scope", "changed")
    assert "src/app.css" in env["changedFiles"]
    assert ("FND-001", "src/app.css") in _issues(env) and (code, env["status"]) == (1, "FAIL")


# --- AC 3: staged = index content -------------------------------------------------------------------------

def test_story_3_5_staged_scope_checks_the_index_not_the_disk(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "staged-bad")
    css = repo / "src" / "app.css"
    clean = css.read_text(encoding="utf-8")
    append(css, RAW_COLOR_CSS)
    git(repo, "add", "src/app.css")
    css.write_text(clean + CLEAN_EDIT, encoding="utf-8")  # the disk is clean again, not staged
    code, env = verify_env(capsys, repo, "--scope", "staged")
    assert (code, env["status"]) == (1, "FAIL") and env["changedFiles"] == ["src/app.css"]
    assert _issues(env) == [("FND-001", "src/app.css")]


def test_story_3_5_clean_index_with_dirty_disk_is_no_new_issues_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "staged-clean")
    css = repo / "src" / "app.css"
    append(css, CLEAN_EDIT)
    git(repo, "add", "src/app.css")
    append(css, RAW_COLOR_CSS)  # the violation is on disk only
    code, env = verify_env(capsys, repo, "--scope", "staged")
    # A CSS-only Scope runs: the CSS+HTML condition is for `--scope full` only (Story 3.4a).
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert env["issues"] == [] and env["changedFiles"] == ["src/app.css"]
    assert _partial_scope(env)["count"] == 1  # `src/index.html` is the File UI of the App scope left out


# --- AC 4: project in a subdirectory, NFC paths, projectRoot ---------------------------------------------------

def test_story_3_5_monorepo_subdirectory_paths_are_nfc_and_project_relative(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    top = tmp_path / "mono"
    nfd = unicodedata.normalize("NFD", NFC_NAME)
    web = top / "apps" / "web"
    shutil.copytree(enterprise, web)
    (web / nfd).write_text(".ok{margin:0}\n", encoding="utf-8")
    git(top, "init", "-q")
    commit_all(top)
    append(web / nfd, RAW_COLOR_CSS)
    (web / "docs").mkdir()
    (web / "docs" / "outside.css").write_text(RAW_COLOR_CSS, encoding="utf-8")  # outside `sourceRoots`
    (top / "other.css").write_text(RAW_COLOR_CSS, encoding="utf-8")  # outside the project
    code, env = verify_env(capsys, web, "--scope", "changed")
    # Story 6.9b (AD-13): the changed file outside `sourceRoots` is swept, so it is in the Scope file too
    assert env["changedFiles"] == ["docs/outside.css", NFC_NAME]
    assert _issues(env) == [("FND-001", NFC_NAME), ("FND-001", "docs/outside.css")]
    assert (code, env["status"]) == (1, "FAIL")
    assert env["changedFilesOutsideAppScope"] == 0 and env["issuesOutsideScope"] == 0
    assert env["projectRoot"] == "apps/web"
    code, env = verify_env(capsys, web)
    assert env["projectRoot"] == "apps/web" and env["status"] == "FAIL"  # FND-001 of the edited file, apps/web only
    assert all(not i.get("file", "").startswith("..") for i in env["issues"])
    code, env = verify_env(capsys, web, "--release")
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "INVALID_SCOPE")


def test_story_3_5_project_root_is_dot_at_the_git_root_and_null_without_git(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, at_root = committed_copy(enterprise, tmp_path / "at-root")
    no_git = Path(shutil.copytree(enterprise, tmp_path / "no-git"))
    assert verify_env(capsys, at_root)[1]["projectRoot"] == "."
    assert verify_env(capsys, at_root, "--scope", "changed")[1]["projectRoot"] == "."
    assert verify_env(capsys, no_git)[1]["projectRoot"] is None
    # An error Envelope has it too (`--base` needs a narrow Scope: INVALID_SCOPE).
    for repo, value in ((no_git, None), (at_root, ".")):
        env = verify_env(capsys, repo, "--base", "HEAD")[1]
        assert (env["reasonCode"], env["projectRoot"]) == ("INVALID_SCOPE", value)


# --- AC 6: one Scope file through CLI, MCP and the service -----------------------------------------------------

@pytest.mark.parametrize("scope", ["changed", "staged"])
def test_story_3_5_cli_mcp_and_service_resolve_the_same_scope_file(
        scope: str, enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / scope)
    append(repo / "src" / "app.css", CLEAN_EDIT)
    append(repo / "src" / "index.html", "\n")
    git(repo, "add", "src/app.css")
    (repo / "src" / "widgets").mkdir()
    (repo / "src" / "widgets" / "new.css").write_text(".n{margin:0}\n", encoding="utf-8")
    service = resolve_scope(repo, scope, timeout=DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS)
    cli = verify_env(capsys, repo, "--scope", scope)[1]
    tool = mcp_verify_env(repo, scope=scope)
    expected = ["src/app.css"] if scope == "staged" else ["src/app.css", "src/index.html", "src/widgets/new.css"]
    assert list(service.paths) == cli["changedFiles"] == tool["changedFiles"] == expected
    assert cli["base"] == tool["base"] == service.base
    assert cli["status"] == tool["status"] == "NO_NEW_ISSUES"
