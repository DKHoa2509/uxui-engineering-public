"""Story 9.4 (FR-27; AD-5, AD-23): `uxui context` returns a compact summary by default, full Rules by ID or flag.

- Every Skill default Task hint of the Workflow contract and every question of the Story 9.3 set, on a fixture with
  Profile `saas-erp-crm`: the `uxui context --task <hint> --json` Envelope is <= 8 KB of UTF-8 and still names every
  applicable MUST Rule.
- `uxui rules --id FND-001 --json` and MCP `uxui_rules {"ruleId": "FND-001"}` return the same full Rule.
- No free-text field of the default result's Rules has one value on every Rule; a shared value (`evidence`) is
  written once, in `rulesCommon`.
- alpha.1 Envelope fields stay where they were (only fields are added); `--full` / MCP `full` give alpha.1 entries.

The App scope ACs of the story (5th group): `tests/test_context_app_scope_compact.py`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import uxui_cli.main as cli_main
from tests.config.helpers import alpha1_config  # Story 5.1: a config that loads (valid on alpha.1 too)
from tests.rules import quality
from uxui_cli import mcp
from uxui_cli.context import query_rules
from uxui_cli.frameworkdata import RULE_INDEX_FILE, open_bundled_runtime
from uxui_cli.rules import floor_first

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_FILE = ROOT / "workflows/workflow-contracts.json"
PROFILE = "saas-erp-crm"
# AC 1 [ASSUMPTION: 8 KB]: most bytes (UTF-8) of one `uxui context --task <hint> --json` Envelope.
MAX_ENVELOPE_BYTES = 8 * 1024
RULE_ID = "FND-001"
# Free-text fields of a Rule entry (`rule-index.json`); the rest are IDs, enums and lists of codes.
TEXT_FIELDS = ("title", "requirement", "verify", "passWhen", "evidence")
# Envelope fields of alpha.1 `uxui context` (a1e18fb `uxui_cli/context.py:248-271`); `runtimeTrust` came in Story 4.4.
ALPHA1_FIELDS = ("projectRoot", "initialized", "pinStatus", "runtimeRoot", "runtimeApiVersion", "policyPrecedence",
                 "config", "lock", "detectedStack", "applicableRulesSummary", "rules", "gaps")
ALPHA1_SUMMARY_FIELDS = ("total", "matched", "mustIds", "shouldIds", "mayIds")
ADDED_FIELDS = ("runtimeTrust", "appScopeProfiles", "ruleDetail", "rulesCommon", "fullRuleLookup",  # 4.4, 5.2, 9.4
                "projectRules", "mandatoryFloorRuleCount",  # Story 5.5
                "matchedKeywords")  # with a Task hint: the keywords it matched


def _hints() -> list[str]:
    defaults = [d.task_hint for d in quality.skill_defaults(quality.load_json(CONTRACT_FILE))]
    questions = [q["task"] for q in quality.load_json(quality.QUESTION_SET_FILE)["questions"]]
    return sorted(set(defaults) | set(questions))


HINTS = _hints()


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("compact-context")
    (root / "design.config.json").write_text(json.dumps({**alpha1_config(), "profiles": [PROFILE]}) + "\n", encoding="utf-8")
    return root


def _cli(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    code = cli_main.main(list(argv))
    return code, capsys.readouterr().out


def _context(capsys: pytest.CaptureFixture[str], project: Path, task: str, *extra: str) -> tuple[bytes, dict[str, Any]]:
    code, out = _cli(capsys, "context", "--project", str(project), "--task", task, "--json", *extra)
    assert code == 0, out
    return out.encode("utf-8"), json.loads(out)


def _index_rule(rule_id: str) -> dict[str, Any]:
    rules: list[dict[str, Any]] = open_bundled_runtime().read_json(RULE_INDEX_FILE)["rules"]
    return next(r for r in rules if r["id"] == rule_id)


# AC 1: <= 8 KB per Envelope; every MUST Rule the Task hint selects is still named.
def test_story_9_4_context_envelope_fits_8_kb_and_names_every_must_rule(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    over, missing = [], []
    for task in HINTS:
        raw, env = _context(capsys, project, task)
        if len(raw) > MAX_ENVELOPE_BYTES:
            over.append(f"{task!r}: {len(raw)} bytes")
        # Story 5.5: the mandatory floor first, then the other Rules (each part in Rule index order).
        must = [r["id"] for r in floor_first(query_rules(profiles=[PROFILE], task=task)["rules"]) if r["level"] == "MUST"]
        returned = [r["id"] for r in env["rules"] if r["level"] == "MUST"]
        if env["applicableRulesSummary"]["mustIds"] != must or returned != must:
            missing.append(f"{task!r}: expected {must}, summary {env['applicableRulesSummary']['mustIds']}, rules {returned}")
    assert over == [], f"Envelopes over {MAX_ENVELOPE_BYTES} bytes: {over}"
    assert missing == [], missing


# AC 2: one Rule in full, CLI and MCP give the same result part from one `RulesRequest`.
def test_story_9_4_rule_by_id_is_full_text_and_equal_on_cli_and_mcp(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    code, out = _cli(capsys, "rules", "--project", str(project), "--id", RULE_ID, "--json")
    assert code == 0, out
    cli_result = json.loads(out)
    payload, is_error = mcp.UxuiMcpServer(project)._call_tool("uxui_rules", {"ruleId": RULE_ID})
    assert is_error is False
    assert json.loads(json.dumps(payload)) == cli_result
    assert cli_result["rules"] == [_index_rule(RULE_ID)]
    assert all(cli_result["rules"][0].get(f) for f in TEXT_FIELDS), "every free-text field of the Rule is returned"


# AC 3: no free-text field has one value on every Rule of a default result; a shared value is written once.
def test_story_9_4_shared_rule_text_is_written_once_at_the_top(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    checked = 0
    for task in HINTS:
        raw, env = _context(capsys, project, task)
        full_rules = query_rules(profiles=[PROFILE], task=task)["rules"]  # the entries `--full` returns (AC 4)
        rules = env["rules"]
        if len(rules) < 2:
            continue
        checked += 1
        for field in TEXT_FIELDS:
            values = [json.dumps(r.get(field), ensure_ascii=False) for r in rules if field in r]
            assert not (len(values) == len(rules) and len(set(values)) == 1), (task, field)
            full_values = {json.dumps(r[field], ensure_ascii=False) for r in full_rules}
            if len(full_values) == 1:
                value = full_rules[0][field]
                assert env["rulesCommon"][field] == value, (task, field)
                assert raw.decode("utf-8").count(json.dumps(value, ensure_ascii=False)) == 1, (task, field)
            else:
                assert field not in env["rulesCommon"], (task, field)
    assert checked, "no Task hint selected two Rules"
    _, sample = _context(capsys, project, "table")
    assert "evidence" in sample["rulesCommon"], "alpha.1 carried one evidence text on every Rule (E2E-06)"


# AC 4: alpha.1 fields stay, fields are only added; `--full` gives alpha.1 Rule entries.
def test_story_9_4_alpha1_fields_stay_and_full_flag_returns_alpha1_rule_entries(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _, summary = _context(capsys, project, "table")
    _, full = _context(capsys, project, "table", "--full")
    for env in (summary, full):
        assert set(ALPHA1_FIELDS) <= set(env), sorted(set(ALPHA1_FIELDS) - set(env))
        assert set(env) - set(ALPHA1_FIELDS) <= set(ADDED_FIELDS), sorted(set(env) - set(ALPHA1_FIELDS))
        assert set(env["applicableRulesSummary"]) == set(ALPHA1_SUMMARY_FIELDS)
    assert (summary["ruleDetail"], full["ruleDetail"]) == ("summary", "full")
    assert full["rules"] == [_index_rule(r["id"]) for r in full["rules"]]
    assert [r["id"] for r in summary["rules"]] == [r["id"] for r in full["rules"]]
    assert all(set(r) == {"id", "level", "title"} for r in summary["rules"])
    same = {k: v for k, v in summary.items() if k not in ("rules", "ruleDetail", "rulesCommon", "fullRuleLookup")}
    assert same == {k: v for k, v in full.items() if k not in ("rules", "ruleDetail")}


def test_story_9_4_mcp_full_argument_equals_cli_full_flag(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for extra, args in (((), {}), (("--full",), {"full": True})):
        _, cli_env = _context(capsys, project, "table", *extra)
        payload, is_error = mcp.UxuiMcpServer(project)._call_tool("uxui_context", {"task": "table", **args})
        assert is_error is False
        assert json.loads(json.dumps(payload)) == cli_env, extra
