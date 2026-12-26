"""Rules, metadata, Rulebook and Skill texts of public alpha.3, kept through every declared addition since.

Hashes below are from the public parent 39f90254783b71681509bc3da743abca681ae501; no git
history is read. A source-only installation can check the exact pre-ARC contents.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from tests.story_parity import code_version, mask_versions
from tests.story_parity.cli_run import run_normalized
from tests.story_parity.frontend_architecture import (
    ADDED_IDS, ARC_IDS, OLD_COUNT, WCAG_ADDED, check_levels, previous_context, previous_metadata, previous_rows, project_mcp_delta,
)
from tests.story_parity.mcp_session import replay

ROOT = Path(__file__).resolve().parents[1]
OLD_RULES = "e8bfaf264ce6a3b509f79d67e568546bed62e48813324119aa9dc78faf3523b7"
OLD_METADATA = "60af1adf616bebff5b8b5900de442a8814ed6c14f14bfda339c962ee25ee87f8"
OLD_BOOK = "07b5a6b82aa180b91a426ee2d5d81269c3b25c86c7566a7803438cb18c598155"
OLD_SKILL = "2bb318c875f9a9027d634106a0b4ace9fdb40f9e9ca85a4a5953be75c9f0267e"


def _digest(value: Any) -> str:
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _rows() -> list[dict[str, Any]]:
    return json.loads((ROOT / "rule-index.json").read_text(encoding="utf-8"))["rules"]


def test_unchanged_public_rule_bodies_and_metadata() -> None:
    rows = _rows()
    historical = previous_rows(rows)
    assert _digest(historical) == OLD_RULES
    check_levels({r["id"]: r["level"] for r in historical}, rows)
    metadata = json.loads((ROOT / "governance/rule-metadata.json").read_text(encoding="utf-8"))
    assert _digest(previous_metadata(metadata)) == OLD_METADATA


def test_projection_rejects_deleted_added_duplicated_or_strengthened_rules() -> None:
    rows = _rows()
    historical = {r["id"]: r["level"] for r in previous_rows(rows)}
    first = next(i for i, r in enumerate(rows) if r["id"] == ARC_IDS[0])
    for bad in (rows[1:], rows + [dict(rows[first], id="ARC-007")], rows + [rows[0]],
                [dict(rows[0], level="OTHER"), *rows[1:]]):
        with pytest.raises(AssertionError):
            check_levels(historical, bad)
    for new in ([], [rows[first]] * 2, [dict(rows[first], level="MUST")]):
        bad = rows[:first] + new + rows[first + 1:]
        with pytest.raises(AssertionError):
            check_levels(historical, bad)
        with pytest.raises(AssertionError):
            previous_rows(bad)


def test_cli_context_delta_preserves_existing_counts_and_order(tmp_path: Path) -> None:
    run = tmp_path / "run"
    project = Path(shutil.copytree(ROOT / "consumers/marketing", run / "marketing"))
    code, env = run_normalized(ROOT, run, project, ("context", "--project", "{p}", "--full", "--json"))
    assert code == 0, env
    old = previous_context(env)
    current_ids = [r["id"] for r in env["rules"]]
    assert old["applicableRulesSummary"]["total"] == OLD_COUNT
    assert old["applicableRulesSummary"]["matched"] == len([k for k in current_ids if k not in ADDED_IDS])
    old_ids = [r["id"] for r in old["rules"]]
    assert sorted(old_ids) == sorted(k for k in current_ids if k not in ADDED_IDS)
    moved = {*ADDED_IDS, *WCAG_ADDED}  # alpha.8: four Rules joined the floor, every other one keeps its place
    assert [k for k in old_ids if k not in moved] == [k for k in current_ids if k not in moved]
    for field in ("total", "matched", "shouldIds"):
        bad = deepcopy(env)
        bad["applicableRulesSummary"][field] = None
        with pytest.raises(AssertionError):
            previous_context(bad)


def test_mcp_replay_projects_only_declared_additions(tmp_path: Path) -> None:
    run = tmp_path / "run"
    project = Path(shutil.copytree(ROOT / "consumers/enterprise", run / "enterprise"))
    messages = mask_versions(replay(ROOT, run, project), (code_version(ROOT),))
    tampered = deepcopy(messages)
    tampered[40]["result"]["messages"][0]["content"]["text"] = "missing skill"
    with pytest.raises(AssertionError):
        project_mcp_delta(tampered)
    project_mcp_delta(messages)
    assert messages[13]["result"]["content"][0]["text"]["parsedText"]["totalRules"] == OLD_COUNT
    skill = messages[15]["result"]["content"][0]["text"]["parsedText"]["content"]
    assert _digest(skill) == OLD_SKILL
    assert messages[40]["result"]["messages"][0]["content"]["text"].endswith(skill)
    assert _digest(messages[30]["result"]["contents"][0]["text"]) == OLD_BOOK
    assert _digest(messages[31]["result"]["contents"][0]["text"]["parsedText"]["rules"]) == OLD_RULES
