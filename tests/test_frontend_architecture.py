"""Contracts for the opt-in frontend architecture rubric, not a dependency scanner."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.config.helpers import alpha1_config
from tests.ledger.cli import run_cli
from uxui_cli import rules
from uxui_cli.context import query_rules
from uxui_cli.frameworkdata import RULE_INDEX_FILE, open_bundled_runtime

ROOT = Path(__file__).resolve().parents[1]
PAGE = "core/frontend-architecture.md"
ARC = {f"ARC-{n:03d}" for n in range(1, 7)}


def test_arc_manual_advice_adds_no_floor_rule_or_release_gate() -> None:
    runtime = open_bundled_runtime()
    index = runtime.read_json(RULE_INDEX_FILE)
    arc = {rule["id"]: rule for rule in index["rules"] if rule["id"].startswith("ARC-")}
    assert arc.keys() == ARC
    assert ARC.isdisjoint(rules.mandatory_floor(index))
    assert ARC.isdisjoint(r["id"] for r in query_rules(level="MUST")["rules"])
    assert runtime.read_bytes(PAGE) == (ROOT / PAGE).read_bytes()
    assert len({r["evidence"] for r in arc.values()}) == len(ARC)
    assert len({r["passWhen"] for r in arc.values()}) == len(ARC)
    for rule in arc.values():
        assert (rule["level"], rule["method"], rule["file"]) == ("SHOULD", "manual", PAGE)
        assert (rule["profiles"], rule["platforms"], rule["wcag"]) == (["all"], ["web"], [])


@pytest.mark.parametrize("task", ["audit", "kiểm toán giao diện", "frontend architecture", "import direction", "chiều import",
                                  "cay thu muc", "kiến trúc giao diện", "module boundaries"])
def test_arc_discovery_from_consumer_cli(tmp_path: Path, task: str) -> None:
    config = tmp_path / "design.config.json"
    config.write_text(json.dumps({**alpha1_config(), "profiles": ["landing-content"]}), encoding="utf-8")
    before = config.read_bytes()
    result = run_cli("context", "--project", tmp_path, "--task", task, "--json")
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(result.stdout.encode("utf-8")) <= 8192
    ids = {r["id"] for r in json.loads(result.stdout)["rules"]}
    assert ARC <= ids
    if task == "audit":
        assert {"AGR-002", "A11Y-010", "GOV-004", "EXC-001"} <= ids
    else:
        assert not any(i.startswith("OPS-") for i in ids)
    assert config.read_bytes() == before


def test_arc_not_a_generic_import_or_verification_gate() -> None:
    for task in ("import", "review", "verify", "keyboard navigation"):
        assert ARC.isdisjoint(r["id"] for r in query_rules(task=task)["rules"])


def test_arc_skill_is_distributed_and_does_not_assume_an_older_pin_has_rules() -> None:
    skill = (ROOT / "skills/uxui-audit/SKILL.md").read_text(encoding="utf-8")
    for phrase in ('mode: "read-only"', "ARC-001", "ARC-005", "file:line", "NOT_RUN",
                   "manual", "import", "older pin", "project policy", "N/A"):
        assert phrase in skill
    for host in ("claude", "codex", "gemini"):
        path = ROOT / "adapters" / host / "skills/uxui-audit/SKILL.md"
        assert path.read_text(encoding="utf-8") == skill


def test_arc_pinned_guidance_includes_sources_boundaries_and_counterexamples() -> None:
    page = open_bundled_runtime().read_bytes(PAGE).decode("utf-8")
    for phrase in ("nextjs.org/", "nodejs.org/", "nx.dev/", "eslint.org/", "typescriptlang.org/",
                   "React/Vite", "import type", "NOT_RUN", "P0", "P1", "P2", "vendor", "barrel", "FND-001"):
        assert phrase in page
