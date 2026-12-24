"""Story 5.5 (FR-54; AD-5, AD-9, AD-10): Checks disabled by config with a reason, Project rules never change verify.

Fixtures (`tests/app_scope_repos.py`): the staged Reference consumer `enterprise` at an approved git root with a Lock
(`release_repo`, clean: `PASS`), and App scopes `web` (`src/`) and `admin` (`admin/`). A test named `test_ac_*`
covers the acceptance criterion its name gives.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from uxui_cli.config import convert_config
from uxui_cli.verify import CheckOutcome, FileOutcome, GapInput, aggregate_run
from tests.app_scope_repos import (ADMIN, WEB, add_issue, app_scope_repo, enterprise_fixture, git_commit_all,
                                   read_config, release_repo, verify, write_config)

CSS_CHECK, HTML_CHECK = "css-design-values", "html-document"
A11Y_CHECKS = ["img-alt", "click-non-interactive"]  # Story 6.5: run on HTML (and JSX) files too, registry order
# Story 6.9b: `raw-literal-sweep` reads the same raw values; a raw value no Check reports needs both disabled.
SWEEP_CHECK = "raw-literal-sweep"
RAW_CHECKS = f"{CSS_CHECK},{SWEEP_CHECK}"
CONTRAST_CHECKS = ["class-contrast", "declaration-contrast",  # Story 7.3b, registered after the sweep
                   "viewport-height", "select-appearance", "control-name", "hover-action",  # alpha.11
                                "hidden-text-room"]
GATE = "pnpm ui:governance"
REASON = "The repo's ESLint rule no-hardcoded-hex-colors reports raw colors"
VOLATILE = ("runId", "timestamp")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _v2_repo(enterprise: Path, dest: Path) -> Path:
    """`release_repo` with its alpha.1 config converted to schema v2 (`checks`, `projectRules` are v2 keys)."""
    repo = release_repo(enterprise, dest)
    write_config(repo, convert_config(read_config(repo))[0])
    return repo


def _off(reason: str = REASON, gate: str = GATE) -> dict[str, Any]:
    return {"enabled": False, "reason": reason, "replacedBy": gate}


def _disable(repo: Path, checks: dict[str, Any]) -> None:
    write_config(repo, {**read_config(repo), "checks": checks})


def _gaps(env: dict[str, Any], code: str = "CHECKS_DISABLED") -> list[dict[str, Any]]:
    return [g for g in env["conformanceGaps"] if g["code"] == code]


def test_ac_tr12_disabled_check_does_not_run_and_is_listed_with_reason_and_gate(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _v2_repo(enterprise, tmp_path / "r")
    add_issue(repo, "src")  # a raw color only the CSS Check and the sweep report
    _disable(repo, {CSS_CHECK: _off(), SWEEP_CHECK: _off()})
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "CHECKS_DISABLED"), env
    assert env["issues"] == [] and env["checksRun"] == [HTML_CHECK, *A11Y_CHECKS, *CONTRAST_CHECKS]
    assert env["checksDisabled"] == [{"checkId": c, "reason": "config-disabled", "detail": REASON,
                                      "replacedBy": GATE} for c in (CSS_CHECK, SWEEP_CHECK)]
    assert env["conformanceGaps"] == [{"code": "CHECKS_DISABLED", "count": 2, "detail": RAW_CHECKS}]
    assert "src/bad.css" in env["checkedFiles"]  # the file stays in the run; only the Check is off
    code, env = verify(capsys, repo, "--release")
    assert (code, env["status"], env["certifiesFullRepo"]) == (1, "NO_NEW_ISSUES", False), env


def test_ac_two_disabled_checks_count_and_sorted_detail_without_spaces(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _v2_repo(enterprise, tmp_path / "r")
    _disable(repo, {HTML_CHECK: _off("dup", "pnpm lint"), CSS_CHECK: _off()})
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (0, "NO_NEW_ISSUES"), env
    assert _gaps(env) == [{"code": "CHECKS_DISABLED", "count": 2, "detail": f"{CSS_CHECK},{HTML_CHECK}"}]
    assert [d["checkId"] for d in env["checksDisabled"]] == [CSS_CHECK, HTML_CHECK]
    assert env["checksRun"] == [*A11Y_CHECKS, SWEEP_CHECK, *CONTRAST_CHECKS]


def test_ac_enabled_true_and_profiles_disable_nothing(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _v2_repo(enterprise, tmp_path / "r")
    write_config(repo, {**read_config(repo), "profiles": ["landing-content"], "checks": {CSS_CHECK: {"enabled": True}}})
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["conformanceGaps"]) == (0, "PASS", []), env
    assert env["checksDisabled"] == [] and env["checksRun"] == [CSS_CHECK, HTML_CHECK, *A11Y_CHECKS, SWEEP_CHECK,
                                                                  *CONTRAST_CHECKS]
    # Story 7.3a: no Token bridge in use
    assert env["checksNotApplicable"] == [{"checkId": "token-contrast", "reason": "token-bridge-not-in-use"}]


def test_ac_gap_counts_by_selected_app_scope_not_by_scope_file(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    cfg = read_config(repo)
    cfg["scopes"][1]["checks"] = {CSS_CHECK: _off()}
    write_config(repo, cfg)
    code, env = verify(capsys, repo, "--app-scope", WEB)
    assert (code, env["status"], env["conformanceGaps"], env["checksDisabled"]) == (0, "PASS", [], []), env
    code, env = verify(capsys, repo, "--app-scope", ADMIN)
    assert (code, env["status"]) == (0, "NO_NEW_ISSUES"), env
    assert _gaps(env) == [{"code": "CHECKS_DISABLED", "count": 1, "detail": CSS_CHECK}]
    git_commit_all(repo)
    with (repo / ADMIN / "app.css").open("a", encoding="utf-8") as f:
        f.write("/* edited, still clean */\n")
    code, env = verify(capsys, repo, "--scope", "changed")
    assert env["changedFiles"] == [f"{ADMIN}/app.css"] and (code, env["status"]) == (0, "NO_NEW_ISSUES"), env
    assert _gaps(env) == [{"code": "CHECKS_DISABLED", "count": 1, "detail": CSS_CHECK}]
    assert env["appScopes"][ADMIN]["status"] == "NO_NEW_ISSUES" and "CHECKS_DISABLED" in env["reasonCodes"]


def test_ac_admin_issue_skipped_web_issue_reported(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    cfg = read_config(repo)
    cfg["scopes"][1]["checks"] = {CSS_CHECK: _off(), SWEEP_CHECK: _off()}
    write_config(repo, cfg)
    web_bad, _admin_bad = add_issue(repo, "src"), add_issue(repo, ADMIN)
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env
    assert {i["file"] for i in env["issues"]} == {web_bad}  # the Check still runs in web
    assert env["checksRun"] == [CSS_CHECK, HTML_CHECK, *A11Y_CHECKS, SWEEP_CHECK, *CONTRAST_CHECKS]
    assert _gaps(env)[0]["count"] == 2


def test_ac_same_check_disabled_in_two_app_scopes_counts_once(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    cfg = read_config(repo)
    cfg["checks"] = {CSS_CHECK: _off()}  # root: both App scopes
    cfg["scopes"][1]["checks"] = {HTML_CHECK: _off("dup", "pnpm lint")}  # admin adds one; root still applies
    write_config(repo, cfg)
    _code, env = verify(capsys, repo)
    assert _gaps(env) == [{"code": "CHECKS_DISABLED", "count": 2, "detail": f"{CSS_CHECK},{HTML_CHECK}"}], env
    _code, env = verify(capsys, repo, "--app-scope", WEB)
    assert _gaps(env) == [{"code": "CHECKS_DISABLED", "count": 1, "detail": CSS_CHECK}], env


@pytest.mark.parametrize("missing", ["reason", "replacedBy"])
@pytest.mark.parametrize("where", ["root", "scope"])
def test_ac_disabled_without_reason_or_gate_is_config_invalid(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], missing: str, where: str) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    decl = {k: v for k, v in _off().items() if k != missing}
    cfg = read_config(repo)
    if where == "root":
        cfg["checks"], pointer = {CSS_CHECK: decl}, f"/checks/{CSS_CHECK}/{missing}"
    else:
        cfg["scopes"][1]["checks"], pointer = {CSS_CHECK: decl}, f"/scopes/1/checks/{CSS_CHECK}/{missing}"
    write_config(repo, cfg)
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "CONFIG_INVALID"), env
    assert env["configPaths"] == [pointer]


def _comparable(env: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in env.items() if k not in VOLATILE}


def test_ac_project_rules_never_change_the_verify_envelope(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _v2_repo(enterprise, tmp_path / "r")
    add_issue(repo, "src")
    _code, without = verify(capsys, repo)
    write_config(repo, {**read_config(repo), "projectRules": [
        {"path": "DESIGN-SYSTEM.md", "section": "Colors", "summary": "Only semantic color tokens"},
        {"path": "docs/rules/ui-rules.md", "section": "Inline style", "summary": "No inline style"}]})
    _code, with_rules = verify(capsys, repo)
    assert without["status"] == "FAIL" and _comparable(with_rules) == _comparable(without)


def test_ac_engine_unchecked_part_plus_disabled_check_is_partial_exit_3_with_release() -> None:
    files = [FileOutcome("admin/a.css", checked=True), FileOutcome("admin/App.vue", checked=False,
                                                                    reason_code="UNSUPPORTED_SOURCE_FILE")]
    gap = GapInput("CHECKS_DISABLED", 1, CSS_CHECK, app_scope=ADMIN)
    out = aggregate_run(files=files, checks=(CheckOutcome(HTML_CHECK, ran=True),), issue_count=0, gaps=(gap,),
                        selected_app_scopes=[ADMIN], run_codes=[])
    assert (out.status.value, out.reason_code, out.exit_code(False), out.exit_code(True)) == (
        "PARTIAL", "UNSUPPORTED_SOURCE_FILE", 0, 3)
    assert "CHECKS_DISABLED" in out.reason_codes
    assert out.conformance_gaps == [{"code": "CHECKS_DISABLED", "count": 1, "detail": CSS_CHECK}]


def test_ac_engine_same_check_in_two_selected_app_scopes_counts_one() -> None:
    gaps = (GapInput("CHECKS_DISABLED", 1, CSS_CHECK, app_scope=WEB),
            GapInput("CHECKS_DISABLED", 2, f"{CSS_CHECK},{HTML_CHECK}", app_scope=ADMIN))
    out = aggregate_run(files=[FileOutcome("a.css", checked=True)], checks=(), issue_count=0, gaps=gaps,
                        selected_app_scopes=[WEB, ADMIN], run_codes=[])
    assert out.conformance_gaps == [{"code": "CHECKS_DISABLED", "count": 2, "detail": f"{CSS_CHECK},{HTML_CHECK}"}]
