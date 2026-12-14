"""Story 5.4 (FR-53; AD-5, AD-9): verify per App scope, `--app-scope`, `SCOPE_EXCLUDED` counted project-wide.

Fixtures (`tests/app_scope_repos.py`): App scopes `web` (`src/`) and `admin` (`admin/`) in scope and `legacy`
(`inScope: false`) at an approved git root with a Lock. A test named `test_ac_*` covers the acceptance criterion
its name gives.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.app_scope_repos import (ADMIN, LEGACY, WEB, add_issue, app_scope_repo, enterprise_fixture, git_commit_all,
                                   scope_excluded, verify)


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def test_ac_each_in_scope_app_reports_its_issue_and_legacy_is_not_checked(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r")
    web_bad, admin_bad = add_issue(repo, "src"), add_issue(repo, ADMIN)
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env
    assert set(env["appScopes"]) == {WEB, ADMIN}
    assert [i["file"] for i in env["appScopes"][WEB]["issues"]] == [web_bad]
    assert [i["file"] for i in env["appScopes"][ADMIN]["issues"]] == [admin_bad]
    # Story 6.9b: only `raw-literal-sweep` reads `legacy` (one shared Issue, no App scope)
    legacy = [(i["checkId"], i["appScope"]) for i in env["issues"] if i["file"].startswith(LEGACY + "/")]
    assert legacy == [("raw-literal-sweep", None)]
    assert env["outOfScopeAppScopes"] == [LEGACY]
    [gap] = scope_excluded(env)
    assert gap["detail"] == "out-of-scope-app" and gap["count"] == 2 == env["uncoveredUiFileCount"]


def test_ac_clean_apps_with_legacy_are_no_new_issues_and_release_fails(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r")
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env  # Story 6.9b: the sweep reads the raw color of `legacy`
    (repo / LEGACY / "old.css").write_text(".old { margin: 0; }\n", encoding="utf-8")
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert {a["status"] for a in env["appScopes"].values()} == {"NO_NEW_ISSUES"}
    code, env = verify(capsys, repo, "--release")
    assert code == 1 and env["status"] == "NO_NEW_ISSUES" and env["certifiesFullRepo"] is False, env


def test_ac_legacy_without_files_is_still_no_new_issues(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = verify(capsys, app_scope_repo(enterprise, tmp_path / "r", legacy_files=False))
    assert (code, env["status"]) == (0, "NO_NEW_ISSUES"), env
    [gap] = scope_excluded(env)
    assert gap["detail"] == "out-of-scope-app" and gap["count"] == 1 == env["uncoveredUiFileCount"]


def test_ac_app_scope_admin_counts_legacy_and_is_not_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy_files=False)
    code, env = verify(capsys, repo, "--app-scope", ADMIN)
    assert (code, env["status"], env["appScope"]) == (0, "NO_NEW_ISSUES", ADMIN), env
    assert list(env["appScopes"]) == [ADMIN] and env["uncoveredUiFileCount"] == 1
    assert all(f.startswith(ADMIN + "/") for f in env["appScopes"][ADMIN]["checkedFiles"])


def test_ac_app_scope_admin_without_legacy_is_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    code, env = verify(capsys, repo, "--app-scope", ADMIN)
    assert (code, env["status"], env["uncoveredUiFileCount"]) == (0, "PASS", 0), env
    assert env["conformanceGaps"] == [] and env["appScopes"][ADMIN]["status"] == "PASS"
    code, env = verify(capsys, repo, "--release")
    assert (code, env["status"], env["certifiesFullRepo"]) == (0, "PASS", True), env


def test_ac_web_inherits_the_run_status_and_app_scope_web_passes(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    add_issue(repo, ADMIN)
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env
    assert env["appScopes"][ADMIN]["status"] == "FAIL" and env["appScopes"][ADMIN]["inheritedFromRun"] is False
    web = env["appScopes"][WEB]
    assert (web["status"], web["inheritedFromRun"], web["issues"]) == ("FAIL", True, [])
    code, env = verify(capsys, repo, "--app-scope", WEB)
    assert (code, env["status"]) == (0, "PASS"), env


def _no_project_file(*_args: object, **_kwargs: object) -> list[str]:
    raise AssertionError("the project files were listed or read before the refusal")


def test_ac_release_with_app_scope_is_invalid_scope_before_any_file(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    monkeypatch.setattr("uxui_cli.verify.consumer_scan.project_listing", _no_project_file)  # Story 6.2
    monkeypatch.setattr("uxui_cli.verify.run.load_json", _no_project_file)
    code, env = verify(capsys, repo, "--release", "--app-scope", ADMIN)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "INVALID_SCOPE"), env


@pytest.mark.parametrize(("name", "reason"), [(LEGACY, "APP_SCOPE_OUT_OF_SCOPE"), ("nope", "UNKNOWN_APP_SCOPE")])
def test_ac_out_of_scope_or_unknown_app_scope_is_refused_without_reading_its_files(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        name: str, reason: str) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r")
    monkeypatch.setattr("uxui_cli.verify.consumer_scan.project_listing", _no_project_file)  # Story 6.2
    code, env = verify(capsys, repo, "--app-scope", name)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", reason), env


def test_ac_gitignored_tracked_file_with_issue_is_checked(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    rel = add_issue(repo, ADMIN)
    subprocess.run(["git", "add", "-f", rel], cwd=repo, check=True, capture_output=True)
    (repo / ".gitignore").write_text("bad.css\n", encoding="utf-8")
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env
    assert rel in [i["file"] for i in env["issues"]] and scope_excluded(env) == []


def test_ac_new_fields_on_error_envelopes(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r")
    _code, env = verify(capsys, repo, "--app-scope", "nope")
    assert (env["appScope"], env["appScopes"], env["uncoveredUiFileCount"]) == ("nope", {}, None)


def test_ac_changed_scope_with_out_of_scope_app_is_one_scope_excluded_item(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r")
    git_commit_all(repo)
    with (repo / "src" / "app.css").open("a", encoding="utf-8") as f:
        f.write("/* edited */\n")
    code, env = verify(capsys, repo, "--scope", "changed")
    assert env["changedFiles"] == ["src/app.css"], env
    # legacy: old.css + old.html; web + admin File UI (app.css, index.html each) not in the Scope file: 3.
    [gap] = scope_excluded(env)
    assert (gap["detail"], gap["count"]) == ("out-of-scope-app,partial-scope", 2 + 3), env
    assert env["uncoveredUiFileCount"] == 5 and env["status"] == "NO_NEW_ISSUES" and code == 0
