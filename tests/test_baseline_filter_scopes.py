"""Story 7.5a (FR-52; AD-5, AD-12, AD-13): Baseline entries by App scope, hand-edited Baselines, narrow Scopes and
the merge order with a part not checked. Fixture: `tests.app_scope_repos.app_scope_repo` (`web` = `src/`, `admin` =
`admin/`, both clean, git root, Lock)."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import ADMIN, WEB, add_issue, app_scope_repo, enterprise_fixture, git_commit_all
from tests.baseline_filter_fixtures import GAP, baseline, baseline_gap, entries, run, write_entries
from uxui_cli.verify import issue_fingerprint

SHARED_TS = "export const brand = '#123456'\n"
MANY = 500  # AC 5: entries of App scope `web`


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _repo(enterprise: Path, dest: Path) -> Path:
    return app_scope_repo(enterprise, dest, legacy=False)


def _only_web_issue(capsys: pytest.CaptureFixture[str], repo: Path) -> dict[str, Any]:
    add_issue(repo, "src")
    _, env = run(capsys, repo, "--app-scope", WEB)
    [issue] = env["issues"]
    return issue


def _entry_of(issue: dict[str, Any], **changes: Any) -> dict[str, Any]:
    entry = {"ruleId": issue["ruleId"], "checkId": issue["checkId"], "file": issue["file"],
             "snippet": issue["snippet"], "occurrence": 1, "formula": "uxuiFingerprint/v1"}
    entry["fingerprint"] = issue_fingerprint(entry["ruleId"], entry["checkId"], entry["file"], entry["snippet"], 1)
    assert entry["fingerprint"] == issue["fingerprint"]
    return {**entry, **changes}


@pytest.mark.parametrize("variant", ["E", "F"])
def test_story_7_5a_ac4_hand_edited_entry_is_baseline_invalid(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], variant: str) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    issue = _only_web_issue(capsys, repo)
    edited = (_entry_of(issue, file=f"{ADMIN}/bad.css") if variant == "E"
              else _entry_of(issue, fingerprint="0" * 64))
    write_entries(repo, [edited])
    code, env = run(capsys, repo, "--scope", "full", "--app-scope", WEB)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "BASELINE_INVALID"), env
    assert [e["pointer"] for e in env["baselineErrors"]] == ["/entries/0/fingerprint"]


def test_story_7_5a_ac4_valid_entry_filters_only_its_own_issue(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    issue = _only_web_issue(capsys, repo)
    write_entries(repo, [_entry_of(issue)])  # G: valid, every hash matches, one entry for web's only Issue
    code, env = run(capsys, repo, "--scope", "full", "--app-scope", WEB)
    assert (env["status"], code, env["reasonCode"]) == ("NO_NEW_ISSUES", 0, GAP), env
    assert env["baselinedIssueCount"] == 1 and baseline_gap(env) == {"code": GAP, "count": 1}
    add_issue(repo, ADMIN)  # same snippet and Rule in another file: the stored `file` must match too
    code, env = run(capsys, repo, "--scope", "full")
    assert [i["file"] for i in env["issues"]] == [f"{ADMIN}/bad.css"] and env["status"] == "FAIL"


def test_story_7_5a_ac4_shared_entry_counts_once_in_every_run(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    (repo / "lib").mkdir()
    (repo / "lib" / "colors.ts").write_text(SHARED_TS, encoding="utf-8")
    add_issue(repo, "src")
    assert baseline(capsys, repo, "--apply")[0] == 0
    recorded = entries(repo)
    assert sorted(e["file"] for e in recorded) == ["lib/colors.ts", "src/bad.css"]
    code, env = run(capsys, repo, "--app-scope", WEB)
    assert (env["status"], baseline_gap(env)) == ("NO_NEW_ISSUES", {"code": GAP, "count": 2}), env
    code, env = run(capsys, repo, "--app-scope", ADMIN)
    assert (env["status"], baseline_gap(env)) == ("NO_NEW_ISSUES", {"code": GAP, "count": 1}), env
    assert env["baselinedIssueCount"] == 1  # the shared Issue, filtered in the `admin` run too
    code, env = run(capsys, repo)
    assert baseline_gap(env) == {"code": GAP, "count": 2}


def test_story_7_5a_ac5_gap_counts_the_selected_app_scopes_not_the_scope_file(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    (repo / "src" / "many.css").write_text("".join(f".m{n} {{ color: #ff0000; }}\n" for n in range(MANY)),
                                           encoding="utf-8")
    assert baseline(capsys, repo, "--apply")[0] == 0
    recorded = entries(repo)
    assert len(recorded) == MANY and {e["file"] for e in recorded} == {"src/many.css"}
    git_commit_all(repo)
    clean = repo / "src" / "app.css"
    clean.write_text(clean.read_text(encoding="utf-8") + "\n/* no Issue */\n", encoding="utf-8")
    for scope in ("changed", "staged"):
        if scope == "staged":
            subprocess.run(["git", "add", "src/app.css"], cwd=repo, check=True, capture_output=True)
        code, env = run(capsys, repo, "--scope", scope)
        assert env["changedFiles"] == ["src/app.css"] and env["baselinedIssueCount"] == 0
        assert (env["status"], baseline_gap(env)) == ("NO_NEW_ISSUES", {"code": GAP, "count": MANY}), env
    code, env = run(capsys, repo, "--scope", "full", "--app-scope", ADMIN)
    assert (env["status"], code, env["conformanceGaps"]) == ("PASS", 0, []), env


def test_story_7_5a_ac6_partial_wins_over_no_new_issues(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    add_issue(repo, "src")
    assert baseline(capsys, repo, "--apply")[0] == 0
    (repo / "src" / "widget.vue").write_text("<template><p>x</p></template>\n", encoding="utf-8")
    code, env = run(capsys, repo, "--release")
    assert (env["status"], code, env["reasonCode"]) == ("PARTIAL", 3, "UNSUPPORTED_SOURCE_FILE"), env
    assert {"UNSUPPORTED_SOURCE_FILE", GAP} <= set(env["reasonCodes"]) and baseline_gap(env) is not None
