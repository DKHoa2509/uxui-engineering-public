"""Story 4.1b AC 4, public part: the recorded MCP session replayed through this checkout's `uxui mcp serve` alone.

`tests/test_mcp_replay_parity.py` compares the replay with the pre-story server (history gate only). Every assertion
it makes on this checkout's side runs here, on the same Reference consumer copies, as shipped and after
`init --apply`: the session gets one response per request and none is an error; the verify Envelope keys added by
later stories come last in order, its exit code and `isError` follow the Reason code (`_story_3_4a_view`); the post
side checks of `stack_view`, `precedence_view` and `doctor_view`; every tool is read-only annotated and carries the
arguments later stories added; `runtimeTrust` per tool and fixture state; `cliResolution` resolved from `UXUI_BIN`;
no `duplicateSkillConflicts`; the Rules a Task hint selects follow `rules.match_task_hint`. Only the equality with the
pre-story responses stays in the history gate.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tests.frameworkdata.trust import own_payload_trust
from tests.ledger.cli import run_cli
from tests.story_parity import doctor_view, precedence_view, stack_view
from tests.story_parity.consumer_css import before_story_6_9_css
from tests.story_parity.mcp_session import CALLS, SESSION, TOOLS_LIST_ID, replay
from tests.story_parity.task_hints import check_task_selection
from tests.story_parity.verify_keys import STORY_5_4_APP_SCOPE_ARG, STORY_5_4_APP_SCOPE_TOOLS
from tests.test_mcp_replay_parity import (CONSUMERS_DIR, CONTEXT_FIELDS_SINCE_9_4, CONTEXT_FULL_SINCE_9_4, INIT_APPLY,
                                          REFERENCE_CONSUMERS, ROOT, RULES_CURSOR_SINCE_4_4, STORY_4_4_TRUST_TOOLS,
                                          TOOL_ANNOTATIONS_SINCE_4_3, _story_3_4a_view)

FIRST_CALL_ID = 10  # `tools/call` message ids in `SESSION` start here, one per entry of `CALLS`


def _parsed(msgs: dict, name: str) -> dict:
    return msgs[FIRST_CALL_ID + [n for n, _ in CALLS].index(name)]["result"]["content"][0]["text"]["parsedText"]


@pytest.mark.parametrize("initialized", [False, True], ids=["as-shipped", "after-init"])
@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
def test_story_4_1b_replayed_session_on_this_checkout(tmp_path: Path, consumer: str, initialized: bool) -> None:
    run_root = tmp_path / "run"
    project = Path(shutil.copytree(CONSUMERS_DIR / consumer, run_root / consumer))
    before_story_6_9_css(project)  # the same project state as the history test's replay
    if initialized:
        proc = run_cli(*[a.replace("{p}", str(project)) for a in INIT_APPLY], cwd=run_root)
        assert proc.returncode == 0, proc.stdout + proc.stderr
    raw = replay(ROOT, run_root, project)
    for msg_id, msg in raw.items():
        assert "error" not in msg, (msg_id, msg)
    after = stack_view(_story_3_4a_view(raw, after=True), after=True)
    after = precedence_view(after, after=True)
    after = doctor_view(after)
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
            check_task_selection(_parsed(after, name), args["task"])  # Story 9.1 (FR-26)
