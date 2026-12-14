"""Helpers of the Story 7.5a tests (`tests/test_baseline_filter*.py`): `uxui baseline` and `uxui verify` through the
CLI entry point, and the invariant every verify Envelope of these tests must hold (AD-5): a run the Baseline filtered
an Issue in carries `BASELINE_NOT_EMPTY` with `count` >= 1 and is never `PASS`."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.main import main

BASELINE_REL = "governance/uxui-baseline.json"
GAP = "BASELINE_NOT_EMPTY"


def baseline(capsys: pytest.CaptureFixture[str], repo: Path, *args: str) -> tuple[int, dict[str, Any]]:
    code = main(["baseline", "--project", str(repo), *args, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, env


def checked(env: dict[str, Any]) -> dict[str, Any]:
    assert verify_envelope_errors(env) == [], env
    if env.get("baselinedIssueCount", 0) > 0:
        gap = baseline_gap(env)
        assert gap is not None and gap["count"] >= 1 and env["status"] != "PASS", env
    return env


def run(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return code, checked(env)


def baseline_gap(env: dict[str, Any]) -> dict[str, Any] | None:
    found = [g for g in env["conformanceGaps"] if g["code"] == GAP]
    assert len(found) <= 1
    return found[0] if found else None


def entries(repo: Path) -> list[dict[str, Any]]:
    doc: dict[str, Any] = json.loads((repo / BASELINE_REL).read_text(encoding="utf-8"))
    return list(doc["entries"])


def write_entries(repo: Path, items: list[dict[str, Any]]) -> None:
    """A Baseline written by hand (not through `uxui baseline`: no manifest entry)."""
    path = repo / BASELINE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schemaVersion": 1, "entries": items}, indent=2) + "\n", encoding="utf-8")
