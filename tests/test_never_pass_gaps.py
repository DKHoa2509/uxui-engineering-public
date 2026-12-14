"""Story 7.5b AC 3 (FR-51; AD-5, AD-9): with a conformance gap in EVERY App scope, no flag of `uxui verify`, no
non-default value of any config key, no `--config` elsewhere and no value of any Token bridge key gives `PASS`.

The flag list is read from the argument parser and the key lists from the two JSON Schemas (`tests/never_pass_tables.py`
fails naming a flag or key without an entry). One repo per gap code (`tests/never_pass_repos.py`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.never_pass_matrix import flag_problems, gap_codes, key_problems
from tests.never_pass_repos import GAP_CODES, gapped_case, run_case
from tests.never_pass_tables import (BRIDGE_SCHEMA, BRIDGE_VALUES, CONFIG_SCHEMA, CONFIG_VALUES, FLAG_ARGS, missing,
                                     verify_flags)
from uxui_cli.kernel import CONFORMANCE_GAP_CODES


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def test_story_7_5b_every_config_and_bridge_key_has_a_non_default_value() -> None:
    assert missing(CONFIG_VALUES, CONFIG_SCHEMA) == [], "config keys without an entry in CONFIG_VALUES"
    assert missing(BRIDGE_VALUES, BRIDGE_SCHEMA) == [], "Token bridge keys without an entry in BRIDGE_VALUES"


def test_story_7_5b_every_verify_flag_has_values() -> None:
    assert [f for f in verify_flags() if f not in FLAG_ARGS] == [], "uxui verify flags without an entry in FLAG_ARGS"


def test_story_7_5b_the_seven_gap_codes_are_the_registered_ones() -> None:
    assert set(GAP_CODES) == set(CONFORMANCE_GAP_CODES)


@pytest.mark.parametrize("gap", GAP_CODES)
def test_story_7_5b_ac3_no_flag_or_key_turns_a_gap_into_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], gap: str) -> None:
    case = gapped_case(enterprise, tmp_path / "r", gap, capsys)
    code, env = run_case(capsys, case)
    assert (code, env["status"]) == (0, "NO_NEW_ISSUES") and gap in gap_codes(env), (env.get("reasonCode"), env.get("error"), [(i["file"], i.get("checkId"), i.get("snippet")) for i in env.get("issues", [])])

    def kept(argv: tuple[str, ...], run: dict[str, Any]) -> str | None:
        return None if argv or gap in gap_codes(run) or run["status"] != "NO_NEW_ISSUES" else f"{gap} gap lost"

    problems = flag_problems(capsys, case, lambda argv, run: None if gap in gap_codes(run) else f"{gap} gap lost")
    problems += key_problems(capsys, case, kept)
    assert problems == []


def test_story_7_1a_bridge_active_count_equals_bridged_token_usage_count_across_app_scopes(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # AD-14 / Story 7.1a: `count` = the run's `bridgedTokenUsageCount`, at least 1 once; an App scope using the bridge
    # with no checked use adds nothing to the run's count yet still carries the gap in its own result (never PASS).
    case = gapped_case(enterprise, tmp_path / "r", "TOKEN_BRIDGE_ACTIVE", capsys)
    _code, env = run_case(capsys, case)
    assert len(env["tokenBridgeInUse"]) == 2 and env["bridgedTokenUsageCount"] == 0, env["tokenBridgeInUse"]
    assert {g["code"]: g["count"] for g in env["conformanceGaps"]}["TOKEN_BRIDGE_ACTIVE"] == 1
    (case.repo / "src" / "use.css").write_text(".u { color: hsl(var(--primary)); }\n", encoding="utf-8")
    _code, env = run_case(capsys, case)
    assert env["bridgedTokenUsageCount"] > 0 and env["status"] != "PASS", env
    assert {g["code"]: g["count"] for g in env["conformanceGaps"]}["TOKEN_BRIDGE_ACTIVE"] == env["bridgedTokenUsageCount"]
    assert all("TOKEN_BRIDGE_ACTIVE" in a["reasonCodes"] and a["status"] != "PASS" for a in env["appScopes"].values())
