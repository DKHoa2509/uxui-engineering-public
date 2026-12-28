"""alpha.14: `uxui-build` and `uxui-design` tell the owner what they made up or chose on their own; no other Skill does."""
from __future__ import annotations

from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"
WITH_LIST = {"uxui-build", "uxui-design"}


def _texts() -> dict[str, str]:
    return {p.name: (p / "SKILL.md").read_text(encoding="utf-8") for p in SKILLS.iterdir() if p.is_dir()}


def test_only_the_skills_that_make_a_screen_have_the_list() -> None:
    assert {name for name, text in _texts().items() if "**Self-decided:**" in text} == WITH_LIST


def test_the_list_stands_in_the_ledger_and_an_empty_one_is_fine() -> None:
    for name in WITH_LIST:
        text = _texts()[name]
        ledger = text.split("## Required Output Ledger")[1].split("\n## ")[0]
        assert "**Invented data or behavior**, all of it" in ledger and "at most 5 visible choices" in ledger
        assert "`none` is expected on routine edits" in ledger and "CNT-001" in ledger
        assert "\n1. Ask the owner before you start" in text.split("## Workflow Steps")[1]
