"""Story 9.2 (FR-26; AD-5, AD-15, AD-23): a Task hint that matches no keyword is refused with suggestions.

The CLI proof of the audit IDs (`--task foo` exits 0 on alpha.1) is in `tests/test_task_hint_baseline.py`; these tests
cover the acceptance criteria on this code: the CLI error Envelope and its `suggestions`, the Reason code in the
`kernel` enum, the MCP `isError` result built from the same service call, and the blank / absent Task hint.
"""
from __future__ import annotations

import json
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import pytest

import uxui_cli.main as cli_main
from tests.config.helpers import alpha1_config  # Story 5.1: a config that loads (valid on alpha.1 too)
from tests.ledger.cli import run_cli
from uxui_cli import mcp, rules
from uxui_cli.cli import COMMAND_HANDLERS
from uxui_cli.frameworkdata import open_bundled_runtime
from uxui_cli.kernel import CONFORMANCE_GAP_CODES, Level, Status, exit_code, reason

PROFILE = "saas-erp-crm"
UNKNOWN_HINT = "foo"
CODE = "TASK_HINT_NO_MATCH"
EXIT_INPUT_ERROR = 2  # PRD §3: input errors exit 2
MAX_SUGGESTIONS = 10  # Story 9.2 AC: at most ten suggestions


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "consumer"
    root.mkdir()
    (root / "design.config.json").write_text(json.dumps({**alpha1_config(), "profiles": [PROFILE]}) + "\n", encoding="utf-8")
    return root.resolve()


def _table() -> rules.TaskHintTable:
    return rules.load_task_hints(open_bundled_runtime())


def _folded(text: str) -> str:
    return " ".join(w.folded for w in rules.normalize_task_hint(text))


def _cli_json(*argv: str | Path) -> tuple[int, dict[str, Any]]:
    proc = run_cli(*argv)
    return proc.returncode, json.loads(proc.stdout)


# AC 1: `uxui context --task foo --json` → exit 2, ERROR, TASK_HINT_NO_MATCH, suggestions from the table.
def test_story_9_2_context_unknown_task_hint_exits_2_with_suggestions(project: Path) -> None:
    code, env = _cli_json("context", "--project", project, "--task", UNKNOWN_HINT, "--json")
    assert code == EXIT_INPUT_ERROR
    assert env["status"] == Status.ERROR.value and env["reasonCode"] == CODE and env["exitCode"] == EXIT_INPUT_ERROR
    suggestions = env[rules.SUGGESTIONS_FIELD]
    keywords = {kw.text for kw in _table().keywords}
    assert 0 < len(suggestions) <= MAX_SUGGESTIONS and set(suggestions) <= keywords
    assert len(set(suggestions)) == len(suggestions)
    ratios = [SequenceMatcher(None, _folded(UNKNOWN_HINT), _folded(s)).ratio() for s in suggestions]
    assert ratios == sorted(ratios, reverse=True), "closest to the normalized hint first"
    best_left_out = max(SequenceMatcher(None, _folded(UNKNOWN_HINT), _folded(k)).ratio() for k in keywords - set(suggestions))
    assert best_left_out <= ratios[-1], "no keyword left out is closer than one listed"


def test_story_9_2_suggestions_rank_by_closeness_after_normalization() -> None:
    table = _table()
    assert rules.suggest_task_hints("tabel", table)[0] == "table"
    assert rules.suggest_task_hints("buton", table)[0] == "button"
    # Unaccented and accented spellings of the same hint get the same suggestions (folded comparison).
    assert rules.suggest_task_hints("bang du lieux", table) == rules.suggest_task_hints("bảng dữ liệux", table)
    assert rules.suggest_task_hints("bang du lieux", table)[0] == "bảng dữ liệu"
    assert len(rules.suggest_task_hints(UNKNOWN_HINT, table)) == rules.MAX_TASK_HINT_SUGGESTIONS == MAX_SUGGESTIONS


def test_story_9_2_matching_hint_is_not_refused() -> None:
    hit = rules.require_task_hint_match("bang du lieu", _table())
    assert hit.keywords == ("bảng dữ liệu",)


# AC 2: the code is in the `kernel` enum (run, ERROR, exit 2), outside the merge order, mapped only by `exit_code`.
def test_story_9_2_reason_code_in_kernel_enum_run_error_exit_2() -> None:
    member = reason(CODE)
    assert (member.level, member.status, member.exit_code) == (Level.RUN, Status.ERROR, EXIT_INPUT_ERROR)
    assert exit_code(Status.ERROR, CODE) == EXIT_INPUT_ERROR
    assert CODE not in CONFORMANCE_GAP_CODES
    assert rules.TASK_HINT_NO_MATCH == CODE


# AC 3: MCP `uxui_context` → isError with the CLI's code and suggestions; both call `run_context` with one request.
def _recording(ns: dict[str, Any], seen: list[Any], monkeypatch: pytest.MonkeyPatch) -> None:
    real = ns["run_context"]

    def record(req: Any, **wiring: Any) -> Any:
        seen.append(req)
        return real(req, **wiring)
    monkeypatch.setitem(ns, "run_context", record)


def test_story_9_2_mcp_context_unknown_task_hint_is_error_with_cli_payload(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    mcp_ns = mcp.TOOL_HANDLERS["uxui_context"].__globals__
    cli_ns = COMMAND_HANDLERS["context"].__globals__
    assert cli_ns["run_context"] is mcp_ns["run_context"], "cli and mcp must import one function"
    cli_seen: list[Any] = []
    mcp_seen: list[Any] = []
    _recording(cli_ns, cli_seen, monkeypatch)
    _recording(mcp_ns, mcp_seen, monkeypatch)

    assert cli_main.main(["context", "--project", str(project), "--task", UNKNOWN_HINT, "--json"]) == EXIT_INPUT_ERROR
    cli_env = json.loads(capsys.readouterr().out)
    result = mcp.UxuiMcpServer(project)._tools_call({"name": "uxui_context", "arguments": {"task": UNKNOWN_HINT}})

    assert result["isError"] is True
    payload = json.loads(result["content"][0]["text"])
    assert payload["reasonCode"] == CODE and payload[rules.SUGGESTIONS_FIELD] == cli_env[rules.SUGGESTIONS_FIELD]
    assert payload == cli_env
    assert len(cli_seen) == len(mcp_seen) == 1
    assert type(cli_seen[0]) is type(mcp_seen[0]) and cli_seen[0] == mcp_seen[0]


def test_story_9_2_rules_command_and_tool_refuse_the_same_hint(project: Path) -> None:
    code, env = _cli_json("rules", "--project", project, "--task", UNKNOWN_HINT, "--json")
    assert code == EXIT_INPUT_ERROR and env["reasonCode"] == CODE
    result = mcp.UxuiMcpServer(project)._tools_call({"name": "uxui_rules", "arguments": {"task": UNKNOWN_HINT}})
    assert result["isError"] is True and json.loads(result["content"][0]["text"]) == env


# AC 4: a blank Task hint or none → no Task hint filter, exit 0 (as before the story).
@pytest.mark.parametrize("task", [None, "  "], ids=["absent", "blank"])
def test_story_9_2_blank_or_absent_task_hint_keeps_behaviour(project: Path, task: str | None) -> None:
    _, plain = _cli_json("context", "--project", project, "--json")
    code, env = _cli_json("context", "--project", project, *(["--task", task] if task is not None else []), "--json")
    assert code == 0
    assert [r["id"] for r in env["rules"]] == [r["id"] for r in plain["rules"]] and env["rules"]
