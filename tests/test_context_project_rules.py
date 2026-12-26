"""Story 5.5 (FR-54; AD-9): mandatory floor -> Project rules -> other Framework Rules in `uxui context` and `EXC-001`.

A test named `test_ac_*` covers the acceptance criterion its name gives. The floor comes from the Rule index
(`rules.mandatory_floor`), never from a written list: the Rule IDs below are expectations of this rulebook only.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import uxui_cli.main as cli_main
from tests.config.helpers import alpha1_config
from uxui_cli.config import convert_config
from uxui_cli.rules import floor_first, in_mandatory_floor, mandatory_floor

ROOT = Path(__file__).resolve().parents[1]
INDEX = json.loads((ROOT / "rule-index.json").read_text(encoding="utf-8"))
MUST_CONFLICT = "Nếu MUST xung đột, dừng phần liên quan và yêu cầu owner quyết định; không tự chọn"
# One marker per tier: (in EXC-001's Vietnamese text, in the `policyPrecedence` item of `uxui context`).
TIER_MARKERS = (("sàn bắt buộc", "Mandatory floor"), ("Luật dự án", "Project rules"),
                ("các Rule còn lại của Framework", "Other Framework Rules"))
PROJECT_RULES = [{"path": "DESIGN-SYSTEM.md", "section": "Colors", "summary": "Only semantic color tokens"},
                 {"path": "docs/rules/ui-rules.md", "section": "Inline style", "summary": "No inline style"}]
SECRET_LINE = "PROJECT-FILE-CONTENT-MUST-NOT-BE-COPIED"


def _exc001() -> str:
    return next(str(r["requirement"]) for r in INDEX["rules"] if r["id"] == "EXC-001")


def _context(capsys: pytest.CaptureFixture[str], root: Path, *argv: str) -> dict[str, Any]:
    code = cli_main.main(["context", "--project", str(root), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert code == 0, env
    return env


@pytest.fixture
def project(tmp_path: Path) -> Path:
    cfg = {**convert_config(alpha1_config())[0], "projectRules": PROJECT_RULES}
    (tmp_path / "design.config.json").write_text(json.dumps(cfg) + "\n", encoding="utf-8")
    (tmp_path / "DESIGN-SYSTEM.md").write_text(f"## Colors\n{SECRET_LINE}\n", encoding="utf-8")
    return tmp_path


def test_ac_floor_is_computed_from_the_rule_index() -> None:
    floor = mandatory_floor(INDEX)
    sec = {r["id"] for r in INDEX["rules"] if r["id"].startswith("SEC-")}
    wcag = {r["id"] for r in INDEX["rules"] if r.get("wcag")}
    assert sec and sec <= floor and wcag <= floor
    assert {"A11Y-010", "AUT-001", "MED-002", "RSP-001"} <= floor and "FND-001" not in floor
    assert mandatory_floor({"rules": [{"id": "A11Y-010", "wcag": []}]}) == {"A11Y-010"}  # in the floor by its group
    # Pure: a Rule index edit moves the floor with it (no written Rule list).
    assert mandatory_floor({"rules": [{"id": "FND-001", "wcag": ["1.4.3"]}, {"id": "SEC-001"}]}) == {"FND-001",
                                                                                                    "SEC-001"}


def test_ac_floor_first_is_stable() -> None:
    rules = [{"id": "FND-001"}, {"id": "SEC-002"}, {"id": "CMP-001"}, {"id": "A11Y-001", "wcag": ["1.1.1"]}]
    assert [r["id"] for r in floor_first(rules)] == ["SEC-002", "A11Y-001", "FND-001", "CMP-001"]


def test_ac_tr09_exc001_ranks_project_rules_after_the_floor_and_matches_policy_precedence(
        project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = _exc001()
    assert MUST_CONFLICT in text
    positions = [text.index(vi) for vi, _en in TIER_MARKERS]
    assert positions == sorted(positions)
    precedence = _context(capsys, project)["policyPrecedence"]
    assert len(precedence) == len(TIER_MARKERS)
    assert [next(i for i, item in enumerate(precedence) if en in item) for _vi, en in TIER_MARKERS] == [0, 1, 2]


def test_ac_context_lists_floor_first_then_project_rules_by_reference_only(
        project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for argv in ((), ("--full",), ("--task", "form validation")):
        env = _context(capsys, project, *argv)
        assert env["projectRules"] == PROJECT_RULES
        assert SECRET_LINE not in json.dumps(env, ensure_ascii=False)
        rules, count = env["rules"], env["mandatoryFloorRuleCount"]
        full = {r["id"]: r for r in INDEX["rules"]}
        flags = [in_mandatory_floor(full[r["id"]]) for r in rules]
        assert count == sum(flags) and flags == [True] * count + [False] * (len(rules) - count), argv
        must = [r["id"] for r in rules if r["level"] == "MUST"]
        assert env["applicableRulesSummary"]["mustIds"] == must


def test_ac_context_without_project_rules_lists_none(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "design.config.json").write_text(json.dumps(alpha1_config()) + "\n", encoding="utf-8")
    env = _context(capsys, tmp_path)
    assert env["projectRules"] == [] and env["mandatoryFloorRuleCount"] > 0
