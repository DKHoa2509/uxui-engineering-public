"""Feedback on alpha.10, point 1: the hints a screen is built or reviewed under always carry the phone Rules."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import uxui_cli.main as cli_main
from tests.config.helpers import alpha1_config

PHONE_RULES = {"A11Y-003", "A11Y-004", "RSP-001", "RSP-003"}  # MUST; RSP-004 is a SHOULD


@pytest.mark.parametrize("hint", ["build", "component", "design", "review", "verify", "enterprise", "responsive",
                                  "fix mobile header", "sửa đầu trang trên điện thoại"])
def test_context_names_the_phone_rules(tmp_path: Path, capsys: pytest.CaptureFixture[str], hint: str) -> None:
    (tmp_path / "design.config.json").write_text(json.dumps(alpha1_config()), encoding="utf-8")
    cli_main.main(["context", "--project", str(tmp_path), "--task", hint, "--json"])
    summary = json.loads(capsys.readouterr().out)["applicableRulesSummary"]
    assert PHONE_RULES <= set(summary["mustIds"]) and "RSP-004" in summary["shouldIds"]


@pytest.mark.parametrize("hint", ["component", "close button", "nút đóng", "dialog", "drawer", "fix mobile header"])
def test_context_names_the_rule_on_button_labels(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], hint: str,
) -> None:
    """CNT-002: common icons may drop their visible text, and no close button of a touch screen reads "Esc"."""
    (tmp_path / "design.config.json").write_text(json.dumps(alpha1_config()), encoding="utf-8")
    cli_main.main(["context", "--project", str(tmp_path), "--task", hint, "--json"])
    assert "CNT-002" in json.loads(capsys.readouterr().out)["applicableRulesSummary"]["shouldIds"]
