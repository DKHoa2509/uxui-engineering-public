"""Story 5.2 (FR-24; AD-9; audit TR-03): golden tests of `config.detect_profiles` and its signal table.

The table is read from `config` (`PROFILE_SIGNALS`, the defaults module), never copied here. Each Profile of
`profiles/*.md` must have a positive and a negative fixture in `tests/fixtures/profile_detection/`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.config import (DETECTION_NONE, DETECTION_SIGNALS, FRAMEWORK_PROFILES, PROFILE_SIGNALS, SIGNAL_DEPENDENCY,
                             SIGNAL_DIRECTORY, SIGNAL_ROOT_DEPENDENCY, SIGNAL_ROUTE, detect_profiles, list_workspaces,
                             load_schema)

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures/profile_detection"
PROFILES_DIR = ROOT / "profiles"
GOLDEN = sorted(FIXTURES.glob("*.json"))
SIGNAL_KINDS = {SIGNAL_DEPENDENCY, SIGNAL_ROOT_DEPENDENCY, SIGNAL_ROUTE, SIGNAL_DIRECTORY}


def _detect(case: dict[str, Any]) -> dict[str, Any]:
    workspaces = list_workspaces(case["workspacePatterns"], case["manifests"])
    return detect_profiles(case["sourceRoots"], case["paths"], workspaces=workspaces,
                           manifests=case["manifests"]).as_json()


def test_story_5_2_every_profile_has_positive_and_negative_fixture_and_signals() -> None:
    names = sorted(p.stem for p in PROFILES_DIR.glob("*.md"))
    assert sorted(FRAMEWORK_PROFILES) == names
    schema_enum = load_schema(2)["properties"]["profiles"]["items"]["enum"]
    assert sorted(schema_enum) == names
    for name in names:
        for kind in ("positive", "negative"):
            assert (FIXTURES / f"{name}.{kind}.json").is_file(), f"Profile {name} has no {kind} golden fixture"
        assert [s for s in PROFILE_SIGNALS if s.profile == name], f"Profile {name} has no signal"


def test_story_5_2_signal_table_rows_are_well_formed() -> None:
    assert len(set(PROFILE_SIGNALS)) == len(PROFILE_SIGNALS)
    for s in PROFILE_SIGNALS:
        assert s.kind in SIGNAL_KINDS and s.profile in FRAMEWORK_PROFILES and s.value, s


@pytest.mark.parametrize("path", GOLDEN, ids=[p.stem for p in GOLDEN])
def test_story_5_2_golden_profile_detection(path: Path) -> None:
    case = json.loads(path.read_text(encoding="utf-8"))
    got = _detect(case)
    if path.stem.endswith(".negative"):
        assert not set(case["absentProfiles"]) & set(got["detectedProfiles"]), (case["note"], got)
    else:
        assert got["detectedProfiles"] == case["expectedProfiles"], (case["note"], got)
    assert got["profileDetection"] == (DETECTION_SIGNALS if got["profileSignals"] else DETECTION_NONE)
    rows = {(s.kind, s.value, s.profile) for s in PROFILE_SIGNALS}
    for m in got["profileSignals"]:
        assert (m["kind"], m["value"], m["profile"]) in rows, m  # every match is a row of the table
    assert {m["profile"] for m in got["profileSignals"]} == set(got["detectedProfiles"])


def test_story_5_2_no_signal_gives_none() -> None:
    got = _detect(json.loads((FIXTURES / "no-signal.json").read_text(encoding="utf-8")))
    assert got == {"detectedProfiles": [], "profileDetection": DETECTION_NONE, "profileSignals": []}


def test_story_5_2_profile_detection_never_reads_repo_config_keys() -> None:
    """AD-9: a repo cannot correct detection with its config; the function takes no config at all."""
    import inspect
    params = set(inspect.signature(detect_profiles).parameters)
    assert params == {"source_roots", "scope_paths", "workspaces", "manifests", "signals"}
