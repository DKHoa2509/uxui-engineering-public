"""`uxui context --task` / `uxui rules --task` say which keywords matched, and name the Rules a hint selects that the
declared Profiles leave out."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import alpha1_config
from tests.ledger.cli import run_cli

HINT = "AI chatbot answers"
MAX_CONTEXT_BYTES = 8 * 1024


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    cfg = {**alpha1_config(), "profiles": ["saas-erp-crm"]}
    (tmp_path / "design.config.json").write_text(json.dumps(cfg), encoding="utf-8")
    return tmp_path


def _run(repo: Path, *args: str) -> dict[str, Any]:
    done = run_cli(*args, "--project", str(repo), "--json")
    assert done.returncode == 0, done.stdout
    assert len(done.stdout.encode("utf-8")) <= MAX_CONTEXT_BYTES or args[:2] != ("context", "--task")
    out: dict[str, Any] = json.loads(done.stdout)
    return out


def _profile_gaps(env: dict[str, Any]) -> list[str]:
    return [g for g in env["gaps"] if "other Profiles" in g]


def test_context_names_the_rules_of_an_undeclared_profile(repo: Path) -> None:
    env = _run(repo, "context", "--task", HINT)
    (gap,) = _profile_gaps(env)
    assert "ai-native: AI" in gap and "--profile" in gap and "design.config.json" in gap
    assert "ai" in env["matchedKeywords"]


def test_rules_names_them_too(repo: Path) -> None:
    env = _run(repo, "rules", "--task", HINT, "--profile", "saas-erp-crm")
    assert env["matchedKeywords"] and env["taskRulesInOtherProfiles"]["ai-native"]


def test_no_gap_when_the_profile_is_declared_or_nothing_is_left_out(repo: Path) -> None:
    assert _profile_gaps(_run(repo, "context", "--task", "data table with bulk selection")) == []
    assert _profile_gaps(_run(repo, "context")) == []
    cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    cfg["profiles"] = ["saas-erp-crm", "ai-native"]
    (repo / "design.config.json").write_text(json.dumps(cfg), encoding="utf-8")
    assert _profile_gaps(_run(repo, "context", "--task", HINT)) == []
