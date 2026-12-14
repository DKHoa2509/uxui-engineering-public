"""Skill rows of the Managed block, read from the Workflow contract of the target Runtime tree (Story 8.7; FR-32;
AD-16, AD-22).

`skill_catalog` is pure and lenient: the Managed block is rendered for any Runtime a command installs or restores,
including a Runtime whose contract predates `schemaVersion` 2 (no `description`). Such a Skill gets a row without
a `Use when` sentence; a Runtime without a readable contract has no rows. The Skill check and the generators use the
strict reader (`workflow_contract.parse_workflow_contract`), never this one.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .activation import USE_WHEN_RE
from .workflow_contract import WORKFLOW_CONTRACT_REL

# The `Use when` sentence runs to the first `.`, `!` or `?` followed by whitespace or the end of the description.
_SENTENCE_END_RE = re.compile(r"[.!?](?=\s|$)")


@dataclass(frozen=True)
class SkillRow:
    name: str
    # The description's `Use when` sentence, without the words `Use when` (None: the contract has none).
    use_when: str | None


def use_when_sentence(description: str) -> str | None:
    """`the user asks ….` from `… Use when the user asks …. Do not use …` (None when there is no such sentence)."""
    m = USE_WHEN_RE.search(description)
    if m is None:
        return None
    start = description.index("Use when", m.start()) + len("Use when")
    end = _SENTENCE_END_RE.search(description, start)
    sentence = description[start:end.end() if end else len(description)].strip()
    return sentence or None


def skill_catalog(contract: Any) -> tuple[SkillRow, ...]:
    """One row per Skill entry of a parsed contract, in contract order; entries without a string `name` are skipped."""
    skills = contract.get("skills") if isinstance(contract, dict) else None
    rows: list[SkillRow] = []
    for entry in skills if isinstance(skills, list) else ():
        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
            desc = entry.get("description")
            rows.append(SkillRow(entry["name"], use_when_sentence(desc) if isinstance(desc, str) else None))
    return tuple(rows)


def read_runtime_skill_catalog(runtime_root: Path) -> tuple[SkillRow, ...]:
    """`skill_catalog` of the Workflow contract in the Runtime tree at `runtime_root`; () when it has no readable one."""
    path = runtime_root / WORKFLOW_CONTRACT_REL
    try:
        if path.is_symlink() or not path.is_file():
            return ()
        return skill_catalog(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError, ValueError):
        return ()
