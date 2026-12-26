"""Plan alpha.13, PR 6: every WCAG 2.2 A/AA criterion of the worksheet has a Rule, and the mandatory floor did not grow."""
from __future__ import annotations

import json
import re
from pathlib import Path

from uxui_cli.rules import mandatory_floor

ROOT = Path(__file__).resolve().parents[2]
CRITERIA = 55
# A Rule with a `wcag` entry belongs to the floor, so a criterion is mapped to an `A11Y-*` Rule: these are all the others.
FLOOR_OUTSIDE_A11Y_AND_SEC = {"AUT-001", "CMP-003", "CMP-004", "FND-003", "FRM-001", "MED-002", "RSP-001"}


def _index() -> dict:
    return json.loads((ROOT / "rule-index.json").read_text(encoding="utf-8"))


def test_every_criterion_of_the_worksheet_has_a_rule() -> None:
    sheet = (ROOT / "testing/accessibility-checklist.md").read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| (\d+\.\d+\.\d+) \|", sheet, flags=re.M))
    mapped = {c for rule in _index()["rules"] for c in rule.get("wcag") or ()}
    assert len(listed) == CRITERIA and mapped == listed


def test_the_mapping_did_not_widen_the_floor() -> None:
    floor = mandatory_floor(_index())
    assert {r for r in floor if not r.startswith(("A11Y-", "SEC-"))} == FLOOR_OUTSIDE_A11Y_AND_SEC
