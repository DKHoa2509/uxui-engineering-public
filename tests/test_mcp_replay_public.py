"""Story 4.1b AC 4 (FR-13, FR-14; AD-17, AD-23): a recorded MCP session replayed through this checkout's `uxui mcp serve`.

The session (`tests/story_parity/mcp_session.py`) is alpha.1 traffic: `initialize`, the lists, one valid call of every
tool, every resource and prompt, on a copy of each Reference consumer, as shipped and after `init --apply`. Checked: one
response per request and none is an error; the verify Envelope keys added by later stories come last in order, its exit
code and `isError` follow the Reason code (`_verify_view`); the checks of `stack_view`, `precedence_view` and
`doctor_view`; every tool is read-only annotated and carries the arguments later stories added; `runtimeTrust` per tool
and fixture state; `cliResolution` resolved from `UXUI_BIN`; no `duplicateSkillConflicts`; the Rules a Task hint selects
follow `rules.match_task_hint`.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.frameworkdata.trust import own_payload_trust
from tests.ledger.cli import run_cli
from tests.story_parity import doctor_view, precedence_view, stack_view
from tests.story_parity.mcp_session import CALLS, SESSION, TOOLS_LIST_ID, URIS, VERIFY_CALL_ID, replay
from tests.story_parity.task_hints import check_hint_report, check_task_selection
from tests.story_parity.verify_keys import (ADDED_VERIFY_KEYS, PROJECT_ROOT_KEY, STAGED_SCOPE, STORY_3_3_KEYS,
                                            STORY_3_5_BASE_ARG, STORY_3_6_KEYS, STORY_3_6_REDACT_ARG,
                                            STORY_5_4_APP_SCOPE_ARG, STORY_5_4_APP_SCOPE_TOOLS, STORY_5_4_KEYS,
                                            STORY_5_7_KEYS, STORY_6_2_KEYS, STORY_6_2_SVG_KEYS, STORY_6_3_KEYS,
                                            STORY_6_3_SUPPORT_KEY, STORY_6_4_KEYS, STORY_6_9_KEYS, STORY_6_9B_KEYS,
                                            STORY_6_10A_KEYS, STORY_7_1A_KEYS, STORY_7_3A_KEYS, STORY_7_3B_KEYS,
                                            STORY_7_6A_KEYS)
from uxui_cli.kernel import Status, exit_code

ROOT = Path(__file__).resolve().parents[1]
CONSUMERS_DIR = ROOT / "consumers"
REFERENCE_CONSUMERS = sorted(p.name for p in CONSUMERS_DIR.iterdir() if (p / "design.config.json").is_file())
# Story 2.12 (AD-9): `--agents` on a repo with a config is CONFIG_IS_SOURCE; the config's Hosts (defaults) are used.
INIT_APPLY = ("init", "--project", "{p}", "--apply", "--json")
TOOL_ANNOTATIONS_SINCE_4_3 = {"readOnlyHint": True}
RULES_CURSOR_SINCE_4_4 = {"type": "string"}
# Story 9.4 (FR-27): `uxui_context` takes `full` and its result adds these fields (Rule entries masked: task given).
CONTEXT_FULL_SINCE_9_4 = {"type": "boolean", "default": False}
CONTEXT_FIELDS_SINCE_9_4 = ("ruleDetail", "rulesCommon", "fullRuleLookup")
STORY_4_4_TRUST_TOOLS = ("uxui_context", "uxui_rules", "uxui_skills_list", "uxui_skill_read", "uxui_tokens")
FIRST_CALL_ID = 10  # `tools/call` message ids in `SESSION` start here, one per entry of `CALLS`


def _verify_view(msgs: dict[Any, Any]) -> None:
    """The verify response: added Envelope keys last and in order, verdict as the Reason code says, `staged` scope."""
    verify = msgs[VERIFY_CALL_ID]["result"]
    env = verify["content"][0]["text"]["parsedText"]
    added = (*ADDED_VERIFY_KEYS, *STORY_3_6_KEYS, *STORY_7_1A_KEYS, *STORY_7_3A_KEYS, *STORY_7_3B_KEYS, *STORY_3_3_KEYS,
             *STORY_5_4_KEYS, *STORY_6_3_KEYS, *STORY_6_2_KEYS, *STORY_6_4_KEYS, *STORY_6_9_KEYS, *STORY_6_9B_KEYS,
             *STORY_6_10A_KEYS, *STORY_6_2_SVG_KEYS, *STORY_7_6A_KEYS, *STORY_5_7_KEYS)
    assert list(env)[-len(added):] == list(added), list(env)
    assert env["exitCode"] == exit_code(Status(env["status"]), env["reasonCode"]), env
    assert verify["isError"] is (env["exitCode"] not in (exit_code(Status.PASS), exit_code(Status.FAIL))), verify
    assert env[PROJECT_ROOT_KEY] is None, env[PROJECT_ROOT_KEY]  # Story 3.5: the run directory is in no git repository
    if env["support"]:  # empty when the run stopped before the scan
        assert env["support"][STORY_6_3_SUPPORT_KEY] == "supported"
    tool = next(t for t in msgs[TOOLS_LIST_ID]["result"]["tools"] if t["name"] == "uxui_verify")
    properties = tool["inputSchema"]["properties"]
    assert STAGED_SCOPE in properties["scope"]["enum"]
    assert properties[STORY_3_5_BASE_ARG]["type"] == "string"
    assert properties[STORY_3_6_REDACT_ARG]["type"] == "boolean"


def _parsed(msgs: dict, name: str) -> dict:
    return msgs[FIRST_CALL_ID + [n for n, _ in CALLS].index(name)]["result"]["content"][0]["text"]["parsedText"]


def test_story_4_1b_session_covers_every_tool_and_resource() -> None:
    from uxui_cli.mcp import RESOURCES_SPEC, TOOLS_SPEC

    assert [n for n, _ in CALLS] == [t["name"] for t in TOOLS_SPEC]
    assert list(URIS) == [r["uri"] for r in RESOURCES_SPEC]
    assert REFERENCE_CONSUMERS == ["enterprise", "marketing"]


@pytest.mark.parametrize("initialized", [False, True], ids=["as-shipped", "after-init"])
@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
def test_story_4_1b_replayed_session_on_this_checkout(tmp_path: Path, consumer: str, initialized: bool) -> None:
    run_root = tmp_path / "run"
    project = Path(shutil.copytree(CONSUMERS_DIR / consumer, run_root / consumer))
    if initialized:
        proc = run_cli(*[a.replace("{p}", str(project)) for a in INIT_APPLY], cwd=run_root)
        assert proc.returncode == 0, proc.stdout + proc.stderr
    raw = replay(ROOT, run_root, project)
    for msg_id, msg in raw.items():
        assert "error" not in msg, (msg_id, msg)
    _verify_view(raw)
    after = doctor_view(precedence_view(stack_view(raw)))
    assert set(after) == {m["id"] for m in SESSION if "id" in m}
    for tool in after[TOOLS_LIST_ID]["result"]["tools"]:
        assert tool.pop("annotations") == TOOL_ANNOTATIONS_SINCE_4_3, tool["name"]
        if tool["name"] == "uxui_rules":
            assert tool["inputSchema"]["properties"].pop("cursor") == RULES_CURSOR_SINCE_4_4
        if tool["name"] in STORY_5_4_APP_SCOPE_TOOLS:
            assert tool["inputSchema"]["properties"].pop(STORY_5_4_APP_SCOPE_ARG)["type"] == "string"
        if tool["name"] == "uxui_context":
            full_arg = tool["inputSchema"]["properties"].pop("full")
            assert {k: v for k, v in full_arg.items() if k != "description"} == CONTEXT_FULL_SINCE_9_4
    for name in STORY_4_4_TRUST_TOOLS:
        text = _parsed(after, name)
        assert text.pop("runtimeTrust") == (own_payload_trust() if initialized else "cli-bundled"), name
        if name == "uxui_context":
            assert text.pop("ruleDetail") == "summary"
            assert all(text.pop(k) is not None for k in CONTEXT_FIELDS_SINCE_9_4[1:])
    doctor = _parsed(after, "uxui_doctor")
    assert doctor.pop("cliResolution")["resolved"]["step"] == "env", doctor  # Story 8.6
    assert "duplicateSkillConflicts" not in doctor, doctor  # Story 8.11
    for name, args in CALLS:
        if args.get("task"):
            check_hint_report(_parsed(after, name), args["task"])
            check_task_selection(_parsed(after, name), args["task"])  # Story 9.1 (FR-26)
