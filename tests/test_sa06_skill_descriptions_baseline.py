"""SA-06 regression (Story 8.3, FR-30): every Skill `description` says when to use it and when not to.

A Host loads only `name` and `description` before it activates a Skill, so the «do not use» guidance must be in
the description, not the body. alpha.1 descriptions had no `Use when` sentence (0/18).

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`skills list --project --json`;
a project without a Runtime lists the Skills bundled with the CLI). No `uxui_cli` import.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker

MARKER = finding_marker("SA-06")
SKILL_COUNT = 18
# A sentence starts at the start of the text or after `.`, `!`, `?` plus whitespace.
USE_WHEN_RE = re.compile(r"(?:^|[.!?]\s+)Use when\b")
DO_NOT_USE_RE = re.compile(r"(?:^|[.!?]\s+)Do not use\b")


def test_sa06_all_18_skill_descriptions_hold_use_when_and_do_not_use(tmp_path: Path) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    proc = run_cli("skills", "list", "--project", project, "--json")
    assert proc.returncode == 0, proc.stdout[-500:] + proc.stderr[-500:]
    skills = json.loads(proc.stdout)["skills"]
    assert len(skills) == SKILL_COUNT, [s.get("name") for s in skills]
    lacking = sorted(s["name"] for s in skills
                     if not (USE_WHEN_RE.search(s["description"]) and DO_NOT_USE_RE.search(s["description"])))
    assert lacking == [], f"{MARKER} descriptions without a 'Use when' and a 'Do not use' sentence: {lacking}"
