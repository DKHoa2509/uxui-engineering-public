"""Feedback on alpha.11, points 33 to 52: the four Rules on visible density are advice, the hints reach them, the Skills
name them, and the guide, its checker and CI agree on what `testing/density-probe.md` measures."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

import uxui_cli.main as cli_main
from tests.config.helpers import alpha1_config
from uxui_cli.rules import mandatory_floor

ROOT = Path(__file__).resolve().parents[1]
NEW_RULES = {"CMP-009": ["all"], "INT-006": ["all"], "RSP-012": ["all"], "ENT-005": ["saas-erp-crm"]}
PROBE = "testing/density-probe.md"
PROBE_RULES = ("CMP-007", "CMP-009", "FND-005", "NAV-003", "A11Y-006", "RSP-012", "ENT-005")
RESULTS = ("unevenRows", "cutContent", "sameLook", "pushedOut", "strayTooltips",
           "rowsWhole", "rowHighest", "firstRowAt", "mainShare")
NEW_NOTES = ("repeatedComponentBuilds", "dividerButtonBorders", "dangerTextOffStatus", "largeControlSizes")


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _index() -> dict[str, Any]:
    index: dict[str, Any] = json.loads(_read("rule-index.json"))
    return index


def test_the_new_rules_are_advice_outside_the_mandatory_floor() -> None:
    index = _index()
    rules = {r["id"]: r for r in index["rules"] if r["id"] in NEW_RULES}
    assert {i: r["profiles"] for i, r in rules.items()} == NEW_RULES
    assert all(r["level"] == "SHOULD" and r["wcag"] == [] for r in rules.values())
    assert mandatory_floor(index).isdisjoint(NEW_RULES)


@pytest.mark.parametrize(("hint", "expected"), [
    ("component", {"CMP-009"}), ("build", {"CMP-009", "INT-006"}), ("responsive", {"RSP-012"}), ("table", {"ENT-005"}),
    ("enterprise", {"ENT-005"}), ("làm màn hình chat với khách", {"INT-006", "RSP-012"}),
])
def test_context_reaches_the_new_rules(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], hint: str, expected: set[str],
) -> None:
    config = {**alpha1_config(), "profiles": ["saas-erp-crm"]}
    (tmp_path / "design.config.json").write_text(json.dumps(config), encoding="utf-8")
    cli_main.main(["context", "--project", str(tmp_path), "--task", hint, "--json"])
    assert expected <= set(json.loads(capsys.readouterr().out)["applicableRulesSummary"]["shouldIds"])


def test_rules_that_name_a_result_of_the_probe_name_a_real_one() -> None:
    guide = _read(PROBE)
    [code] = re.findall(r"```js\n(.*?)```", guide, re.S)
    assert [r for r in RESULTS if r not in code or f"`{r}" not in guide] == []
    assert [r for r in PROBE_RULES if r not in guide] == []
    texts = {r["id"]: r["verify"] for r in _index()["rules"]}
    assert [r for r in PROBE_RULES if PROBE not in texts[r]] == []


def test_ci_runs_the_probe_on_the_reference_consumers() -> None:
    assert 'python tools/density_probe_check.py --fixtures "$RUNNER_TEMP/consumers"' in _read(".github/workflows/verify.yml")
    assert f'PROBE = "{PROBE}"' in _read("tools/density_probe_check.py")


@pytest.mark.parametrize("skill", ["uxui-build", "uxui-component"])
def test_a_skill_that_writes_a_part_looks_for_its_owner_first(skill: str) -> None:
    text = _read(f"skills/{skill}/SKILL.md")
    assert "`--ds-component-*` tokens" in text and "owner file" in text and "import it" in text and "`CMP-002`" in text


@pytest.mark.parametrize("skill", ["uxui-build", "uxui-verify", "uxui-review"])
def test_the_skills_report_every_signal_as_a_note(skill: str) -> None:
    text = _read(f"skills/{skill}/SKILL.md")
    assert "every non-empty `consistencySignals` entry with its count and files, as notes and not Issues" in text
    assert [n for n in NEW_NOTES if f"`{n}`" not in text] == []
