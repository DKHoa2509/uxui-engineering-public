"""Plan alpha.13, PR 6 (73, 76, 80): one `context` command per Skill, a path that only looks, no needless `verify` run."""
from __future__ import annotations

from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
LOOK_ONLY = ("uxui-theme", "uxui-component", "uxui-responsive", "uxui-banner", "uxui-enterprise", "uxui-ai")
NO_VERIFY = ("uxui-help", "uxui-context", "uxui-design")
ASK_FIRST = ("uxui-ai", "uxui-banner", "uxui-enterprise")
PROBES = ("phone-probe.md", "density-probe.md", "focus-probe.md")


def _text(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def _steps(name: str) -> str:
    return _text(name).split("## Workflow Steps")[1].split("\n## ")[0]


@pytest.mark.parametrize("name", sorted(p.name for p in SKILLS.iterdir() if p.is_dir()))
def test_a_skill_names_one_context_command(name: str) -> None:
    assert _text(name).count("uxui context --") == 1


@pytest.mark.parametrize("name", LOOK_ONLY)
def test_a_skill_that_writes_has_a_path_that_only_looks(name: str) -> None:
    assert "**Look only (`REQUESTED -> CONTEXT_READY -> VERIFIED -> REPORTED`).**" in _steps(name)


@pytest.mark.parametrize("name", NO_VERIFY)
def test_a_skill_that_only_reads_does_not_ask_for_a_verify_run(name: str) -> None:
    assert "uxui verify --" not in _text(name) and "do not run `uxui verify`" in _text(name)


@pytest.mark.parametrize("name", ASK_FIRST)
def test_a_skill_for_one_kind_of_screen_asks_first(name: str) -> None:
    assert _steps(name).splitlines()[1].startswith("1. Ask first whether the product") and "record N/A" in _steps(name)


@pytest.mark.parametrize("name", ("uxui-accessibility", "uxui-responsive"))
def test_the_browser_probes_are_named(name: str) -> None:
    assert all(f"vendor/rulebook/testing/{probe}" in _steps(name) for probe in PROBES)


def test_a_full_run_is_read_as_a_summary_first() -> None:
    texts = [_text(p.name) for p in SKILLS.iterdir() if p.is_dir()]
    assert not any("--scope full --json" in t or "--release --json" in t for t in texts)
