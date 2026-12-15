"""Story 4.1b AC 4: a recorded MCP session gets the same responses before and after the move into `mcp`.

The session (`SESSION`) is alpha.1 traffic: `initialize`, `tools/list`, `resources/list`, one valid call of
every tool, every resource and prompt. It is replayed through `uxui mcp serve` of the pre-story commit
(`PRE_STORY_COMMIT`, last commit with the flat `uxui_cli/mcp_server.py`, its own `_data` payload) and of this
checkout, on one copy of each Reference consumer, as shipped and after `init --apply`. Tool texts and JSON
resource texts are parsed, then only `runId`, `timestamp` and the absolute paths of the code roots and the
run directory are normalized; every other field must be equal.

Why the pre-story commit and not alpha.1 itself (`a1e18fb`): replaying this session there differs in fields
earlier stories changed on purpose (`runtimeRoot` = the `_data` payload since Story 1.6b, Rulebook and Skill
texts regenerated since), so only the parent of this story isolates its own change (as in
`tests/story_parity/CLAUDE.md`). The MCP code of the parent is the alpha.1 module, moved by no earlier story.

A later story that changes an MCP response on purpose moves `PRE_STORY_COMMIT` forward or retires this test
in its own change (same rule as `tests/test_context_parity.py`). Story 3.4a cannot move it to its own commit, so
it names its changes instead (`_story_3_4a_view`): the `uxui_verify` scope enum gains `staged`, and the verify
verdict (`status`, `exitCode`, `isError`) now follows the Reason code, which two new fields carry. Every other
field must still be equal; the verdict of this checkout is checked against `kernel.exit_code`. Story 3.4b adds
`reasonCodes` and `conformanceGaps` the same way. Story 3.5 adds the `base` argument of `uxui_verify` and makes
`projectRoot` relative to the git root (null here: the run directory is in no git repository). Story 3.6 adds
the `redactPaths` argument and the seven fields that describe the run (`STORY_3_6_KEYS`), after all others.
Story 4.3 added `annotations: {"readOnlyHint": true}` to every tool (AD-17; `TOOL_ANNOTATIONS_SINCE_4_3`), Story 4.4
the `uxui_rules` `cursor` argument (MV-08; `RULES_CURSOR_SINCE_4_4`) and `runtimeTrust` in the results of the tools
reading Runtime data (`STORY_4_4_TRUST_TOOLS`: `cli-bundled` without a Lock, `local-dev` after `init`, `catalog` on a
release commit): each is asserted, then taken off before comparing.
R1 release prep (`4.0.0-alpha.2`): each side prints its own VERSION (`serverInfo`, `cliVersion`, the Runtime texts
it bundles), so both compare every Framework version they may print as one token (`tests.story_parity.mask_versions`).
Story 5.1 (AD-9, AD-25): `uxui_context` reads the config as converted in memory, so the pre side's gap on the ignored
alpha.1 `rulebookVersion` of the schema 1 Reference consumer configs (`ALPHA1_PIN_GAP`) is gone on purpose.
Story 5.2 (FR-24, MV-11): `uxui_context` and `uxui_doctor` results change their stack fields on purpose
(`tests.story_parity.stack_view`).
Story 9.1 (FR-26) changed the Rules a Task hint selects on purpose: the `uxui_context` / `uxui_rules` results of the
calls with a `task` are checked on the post side against `rules.match_task_hint`, then their selection fields are
masked on both sides (`tests.story_parity.mask_context_env`). Story 9.4 (FR-27) added the `full` argument of
`uxui_context` and the result fields `ruleDetail`, `rulesCommon`, `fullRuleLookup`; they are checked, then dropped.
Story 5.5 (FR-54): 3-tier `policyPrecedence`, floor-first Rules, added `projectRules` / `mandatoryFloorRuleCount`
(`tests.story_parity.precedence_view`). Story 2.12: `installedVersion` without a Lock (`_without_config_version`).
Story 8.6 added `cliResolution` to `uxui_doctor` (FR-28): both sides run with `UXUI_BIN` naming a CLI outside the
project (no `CLI_NOT_RESOLVABLE` finding); the check asserts this checkout resolved it and takes the field off.
Story 8.11 removed `duplicateSkillConflicts` (asserted empty on the pre side). Stories 8.2/8.3/8.10: `skill_text_view`.
Story 7.1b (FR-51): `FND-001`, Skill, Workflow contract and `initialize` texts (`story_parity.story_7_1b_view`).

Covers FR-13, FR-14; AD-17, AD-23.
"""
from __future__ import annotations

import copy
import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.generated.workspace import is_git_checkout
from tests.frameworkdata.trust import own_payload_trust
from tests.ledger.cli import run_cli
from tests.story_parity import (code_root_at, code_version, doctor_view, mask_session_tasks, mask_versions,
                                precedence_view, skill_text_view, stack_view)
from tests.story_parity.consumer_css import before_story_6_9_css
from tests.story_parity.frontend_architecture import project_mcp_delta
from tests.story_parity.story_7_1b_view import story_7_1b_view
from tests.story_parity.verify_keys import (VERDICT_KEYS, ADDED_VERIFY_KEYS, STAGED_SCOPE, STORY_3_5_BASE_ARG,
                                            PROJECT_ROOT_KEY, STORY_3_6_REDACT_ARG, STORY_3_6_KEYS, STORY_3_3_KEYS,
                                            STORY_7_1A_KEYS, STORY_7_3A_KEYS, STORY_7_3B_KEYS,
                                            STORY_5_4_APP_SCOPE_ARG, STORY_5_4_APP_SCOPE_TOOLS, STORY_5_4_KEYS,
                                            STORY_5_7_KEYS, STORY_6_3_KEYS, STORY_6_2_KEYS, STORY_6_4_KEYS, STORY_6_9_KEYS,
                                             STORY_6_9B_KEYS, STORY_6_10A_KEYS, STORY_6_2_SVG_KEYS, STORY_7_6A_KEYS,
                                            JS_SYNTAX_NOT_CHECKED, STORY_6_3_SUPPORT_KEY, JSX_SUPPORT_KEY)
from tests.story_parity.mcp_session import (CALLS as _CALLS, RUN_TOKEN, SESSION, TOOLS_LIST_ID, URIS as _URIS,
                                            VERIFY_CALL_ID, replay)
from uxui_cli.kernel import VERSION

ROOT = Path(__file__).resolve().parents[1]
# Last commit with the flat alpha.1 `uxui_cli/mcp_server.py` on `feat/r1`: the merge of Epic 3 (first parent of
# the Epic 4 merge). Story 4.1b was written on `d63c854`; Stories 2.6c-3.2 later changed MCP responses on purpose
# (`environment.os`, `uxui_verify` in process), so the pre side moved forward to the commit holding all of them.
PRE_STORY_COMMIT = "773800e7a7af466addb39f5cc2faa281128ffeb0"
CONSUMERS_DIR = ROOT / "consumers"
REFERENCE_CONSUMERS = sorted(p.name for p in CONSUMERS_DIR.iterdir() if (p / "design.config.json").is_file())
# Story 2.12 (AD-9): `--agents` on a repo with a config is CONFIG_IS_SOURCE; the config's Hosts (defaults) are used.
INIT_APPLY = ("init", "--project", "{p}", "--apply", "--json")
# Story 2.12 (AD-9): without a Lock, `installedVersion` no longer falls back to the config's alpha.1
# `rulebookVersion`; the pre side's value is checked, then compared as null.
INSTALLED_VERSION_KEY = "installedVersion"
TOOL_ANNOTATIONS_SINCE_4_3 = {"readOnlyHint": True}
RULES_CURSOR_SINCE_4_4 = {"type": "string"}
# Story 9.4 (FR-27): `uxui_context` takes `full` and its result adds these fields (Rule entries masked: task given).
CONTEXT_FULL_SINCE_9_4 = {"type": "boolean", "default": False}
CONTEXT_FIELDS_SINCE_9_4 = ("ruleDetail", "rulesCommon", "fullRuleLookup")
STORY_4_4_TRUST_TOOLS = ("uxui_context", "uxui_rules", "uxui_skills_list", "uxui_skill_read", "uxui_tokens")

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")


@pytest.fixture(scope="module")
def pre_code(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return code_root_at(PRE_STORY_COMMIT, tmp_path_factory.mktemp("code-pre-4-1b"), payload=True)


def _story_3_4a_view(msgs: dict[Any, Any], *, after: bool) -> dict[Any, Any]:
    """`msgs` without the fields Story 3.4a changed on purpose; on the pre side, its scope enum plus `staged`."""
    out = copy.deepcopy(msgs)
    verify = out[VERIFY_CALL_ID]["result"]
    env = verify["content"][0]["text"]["parsedText"]
    if after:
        from uxui_cli.kernel import Status, exit_code

        added = (*ADDED_VERIFY_KEYS, *STORY_3_6_KEYS, *STORY_7_1A_KEYS, *STORY_7_3A_KEYS, *STORY_7_3B_KEYS, *STORY_3_3_KEYS,
                 *STORY_5_4_KEYS, *STORY_6_3_KEYS, *STORY_6_2_KEYS, *STORY_6_4_KEYS, *STORY_6_9_KEYS, *STORY_6_9B_KEYS,
                 *STORY_6_10A_KEYS, *STORY_6_2_SVG_KEYS, *STORY_7_6A_KEYS, *STORY_5_7_KEYS)
        assert list(env)[-len(added):] == list(added), list(env)
        assert env["exitCode"] == exit_code(Status(env["status"]), env["reasonCode"]), env
        assert verify["isError"] is (env["exitCode"] not in (exit_code(Status.PASS), exit_code(Status.FAIL))), verify
    for key in (*VERDICT_KEYS, *ADDED_VERIFY_KEYS, *STORY_3_6_KEYS, *STORY_7_1A_KEYS, *STORY_7_3A_KEYS, *STORY_7_3B_KEYS,
                *STORY_3_3_KEYS, *STORY_5_4_KEYS, *STORY_6_3_KEYS, *STORY_6_2_KEYS, *STORY_6_4_KEYS, *STORY_6_9_KEYS,
                *STORY_6_9B_KEYS, *STORY_6_10A_KEYS, *STORY_6_2_SVG_KEYS, *STORY_7_6A_KEYS, *STORY_5_7_KEYS):
        env.pop(key, None)
    verify.pop("isError")
    project_root = env.pop(PROJECT_ROOT_KEY)
    # The pre-story `projectRoot` is an absolute path in the OS spelling (backslashes on Windows).
    assert project_root is None if after else project_root.replace(os.sep, "/").startswith(RUN_TOKEN + "/"), project_root
    tool = next(t for t in out[TOOLS_LIST_ID]["result"]["tools"] if t["name"] == "uxui_verify")
    if not after:
        tool["inputSchema"]["properties"]["scope"]["enum"].append(STAGED_SCOPE)
    else:
        assert tool["inputSchema"]["properties"].pop(STORY_3_5_BASE_ARG)["type"] == "string"
        assert tool["inputSchema"]["properties"].pop(STORY_3_6_REDACT_ARG)["type"] == "boolean"
    return out


# Story 5.1: the pre side's `context` gap for the alpha.1 Pin field the schema 1 file still pins to `3.0.0-rc.1`.
ALPHA1_PIN_GAP = "config schema error: rulebookVersion: '3.0.0-rc.1' was expected"


def _without_pin_gap(value: Any) -> Any:
    if isinstance(value, dict):
        out = {k: _without_pin_gap(v) for k, v in value.items()}
        if isinstance(out.get("gaps"), list):
            out["gaps"] = [g for g in out["gaps"] if g != ALPHA1_PIN_GAP]
        return out
    if isinstance(value, list):
        return [_without_pin_gap(v) for v in value]
    return value


def _without_config_version(value: Any, config_version: str) -> Any:
    if isinstance(value, dict):
        out = {k: _without_config_version(v, config_version) for k, v in value.items()}
        if out.get(INSTALLED_VERSION_KEY) is not None:
            assert out[INSTALLED_VERSION_KEY] == config_version, out[INSTALLED_VERSION_KEY]
            out[INSTALLED_VERSION_KEY] = None
        return out
    if isinstance(value, list):
        return [_without_config_version(v, config_version) for v in value]
    return value


def test_story_4_1b_session_covers_every_tool_and_resource() -> None:
    from uxui_cli.mcp import RESOURCES_SPEC, TOOLS_SPEC

    assert [n for n, _ in _CALLS] == [t["name"] for t in TOOLS_SPEC]
    assert list(_URIS) == [r["uri"] for r in RESOURCES_SPEC]
    assert REFERENCE_CONSUMERS == ["enterprise", "marketing"]


@needs_git
@pytest.mark.parametrize("initialized", [False, True], ids=["as-shipped", "after-init"])
@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
@pytest.mark.history_parity
def test_story_4_1b_replayed_session_matches_pre_story_server(
    pre_code: Path, tmp_path: Path, consumer: str, initialized: bool,
) -> None:
    run_root = tmp_path / "run"
    project = Path(shutil.copytree(CONSUMERS_DIR / consumer, run_root / consumer))
    before_story_6_9_css(project)  # Story 6.9 (CT-20)
    if initialized:
        proc = run_cli(*[a.replace("{p}", str(project)) for a in INIT_APPLY], cwd=run_root)
        assert proc.returncode == 0, proc.stdout + proc.stderr
    before = _story_3_4a_view(replay(pre_code, run_root, project), after=False)
    if not initialized:
        config_version = json.loads((project / "design.config.json").read_text(encoding="utf-8"))["rulebookVersion"]
        before = _without_config_version(before, config_version)
    before = precedence_view(stack_view(_without_pin_gap(before), after=False), after=False)  # Story 5.5
    after = stack_view(_story_3_4a_view(replay(ROOT, run_root, project), after=True), after=True)  # Story 5.2
    after = precedence_view(after, after=True)  # Story 5.5: 3 tiers, floor first, `projectRules` added
    after = doctor_view(after)  # Story 5.8: `uxui_doctor` config findings set aside (Host CLIs depend on the machine)
    expected_ids = {m["id"] for m in SESSION if "id" in m}
    assert set(before) == set(after) == expected_ids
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
        text = after[10 + [n for n, _ in _CALLS].index(name)]["result"]["content"][0]["text"]["parsedText"]
        assert text.pop("runtimeTrust") == (own_payload_trust() if initialized else "cli-bundled"), name
        if name == "uxui_context":
            assert text.pop("ruleDetail") == "summary"
            assert all(text.pop(k) is not None for k in CONTEXT_FIELDS_SINCE_9_4[1:])
    doctor_id = 10 + [n for n, _ in _CALLS].index("uxui_doctor")
    pre_doctor, doctor = (v[doctor_id]["result"]["content"][0]["text"]["parsedText"] for v in (before, after))
    assert doctor.pop("cliResolution")["resolved"]["step"] == "env", doctor  # Story 8.6
    assert pre_doctor.pop("duplicateSkillConflicts") == [] and "duplicateSkillConflicts" not in doctor, pre_doctor
    # Story 9.1 (FR-26): the Rules a Task hint selects changed on purpose; checked on the post side, masked on both.
    mask_session_tasks(before, after, _CALLS, 10)
    # Story 3.6 AC 5: `runtimeVersion` is null when the run read no trusted Runtime (alpha.1: always the CLI version).
    pre_env, post_env = (v[VERIFY_CALL_ID]["result"]["content"][0]["text"]["parsedText"] for v in (before, after))
    if post_env["runtimeVersion"] is None:
        pre_env["runtimeVersion"] = None
    # Story 6.3: JS files are parsed (no `JS_SYNTAX_NOT_CHECKED` warning) and `support` says JSX/TSX is supported.
    pre_env["warnings"] = [w for w in pre_env["warnings"] if w["code"] != JS_SYNTAX_NOT_CHECKED]
    if post_env["support"]:  # empty when the run stopped before the scan
        assert post_env["support"].pop(STORY_6_3_SUPPORT_KEY) == "supported"
        pre_env["support"][JSX_SUPPORT_KEY] = post_env["support"][JSX_SUPPORT_KEY]
    # The pre side's own VERSION; after `init` it also reads the Runtime this checkout installed.
    before, after = mask_versions(before, (code_version(pre_code), VERSION)), mask_versions(after, (VERSION,))
    if not initialized:  # each side reads its own bundled Rules and Skills; keep after-init byte comparisons
        project_mcp_delta(after)
    before, after = skill_text_view(before), skill_text_view(after)  # Stories 8.2, 8.3, 8.10
    before, after = story_7_1b_view(before), story_7_1b_view(after)  # Story 7.1b: FND-001 and agent texts
    for msg_id in sorted(expected_ids):
        assert "error" not in before[msg_id], before[msg_id]
        assert after[msg_id] == before[msg_id], msg_id
