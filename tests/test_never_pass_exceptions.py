"""Story 7.5b AC 5, AC 6 (FR-25, FR-51, FR-52; AD-5, AD-10; Rules EXC-002, EXC-003): a live exception is a
conformance gap at every `tier`, never `PASS`; `--release` exits 0 only while it is the sole gap; `tier: strict`
refuses it (`FAIL`), also after a Baseline is recorded; no exception can cover a `SEC-*`, `A11Y-*` or WCAG Rule.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, git_commit_all
from tests.baseline_filter_fixtures import baseline, entries
from tests.never_pass_repos import Case, dirty_case, exception_entry, read_doc, run_case

EX_ID = "EX-01"
TWO_COLORS = ".hero { color: #ff0000; }\n.hero-title { color: #ff0000; }\n"
OTHER_ISSUE = ".other { color: #00ff00; }\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _entry(**changes: Any) -> dict[str, Any]:
    return {**exception_entry(EX_ID, "src/hero.css"), "value": "#ff0000", **changes}


def _case(enterprise: Path, dest: Path, tier: str, register: list[dict[str, Any]]) -> Case:
    case = dirty_case(enterprise, dest, {"src/hero.css": TWO_COLORS}, tier=tier)
    cfg = read_doc(case.config)
    (case.repo / cfg["exceptionRegisterRef"]).write_text(json.dumps(register, indent=2) + "\n", encoding="utf-8")
    git_commit_all(case.repo)
    return case


@pytest.mark.parametrize("tier", ["standard", "lite"])
def test_story_7_5b_ac5_live_exception_is_no_new_issues_and_release_exit_0(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], tier: str) -> None:
    case = _case(enterprise, tmp_path / "r", tier, [_entry()])
    for argv in (("--scope", "full"), ("--release",)):
        code, env = run_case(capsys, case, argv)
        assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE"), env
        assert env["conformanceGaps"] == [{"code": "EXCEPTIONS_ACTIVE", "count": 2, "detail": EX_ID}]
        assert [r["exceptionId"] for r in env["acceptedRisks"]] == [EX_ID, EX_ID]
        assert env["exceptionsApplied"] == [{"id": EX_ID, "count": 2}]


def test_story_7_5b_ac5_exception_and_baseline_release_exits_1(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    case = _case(enterprise, tmp_path / "r", "standard", [_entry()])
    (case.repo / "src" / "other.css").write_text(OTHER_ISSUE, encoding="utf-8")
    assert baseline(capsys, case.repo, "--apply")[0] == 0 and len(entries(case.repo)) == 1
    git_commit_all(case.repo)
    code, env = run_case(capsys, case, ("--release",))
    assert (code, env["status"]) == (1, "NO_NEW_ISSUES"), env
    assert {g["code"] for g in env["conformanceGaps"]} == {"EXCEPTIONS_ACTIVE", "BASELINE_NOT_EMPTY"}


@pytest.mark.parametrize("rule", ["SEC-001", "A11Y-010", "A11Y-001"])
def test_story_7_5b_ac5_no_exception_for_security_accessibility_or_wcag_rules(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], rule: str) -> None:
    case = _case(enterprise, tmp_path / "r", "standard", [_entry(ruleId=rule)])
    code, env = run_case(capsys, case)
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "EXCEPTION_INVALID"), env


def test_story_7_5b_ac6_strict_tier_refuses_the_exception_also_after_a_baseline(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    case = _case(enterprise, tmp_path / "r", "strict", [_entry()])
    code, env = run_case(capsys, case)
    assert (code, env["status"]) == (1, "FAIL") and any(i["message"].startswith("Strict tier") for i in env["issues"])
    baseline(capsys, case.repo, "--apply")
    code, env = run_case(capsys, case)
    assert (code, env["status"]) == (1, "FAIL"), env
    assert any(i["message"].startswith("Strict tier") for i in env["issues"])
