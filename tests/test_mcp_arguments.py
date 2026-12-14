"""Story 4.3 (FR-13; AD-5, AD-17): tool arguments are validated with `jsonschema` before any service runs.

Post-fix checks through the server object: the service of a call with bad arguments is never called, the tool
result carries `INVALID_ARGUMENTS` (enum: `run`, `ERROR`, exit 2) and a JSON Pointer per bad argument, and
malformed `tools/call` requests get the protocol error -32602. The CLI-level regressions of MV-05 are in
`tests/test_mcp_arguments_baseline.py`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from uxui_cli import mcp
from uxui_cli.kernel import Level, Status, reason

INVALID_PARAMS = -32602
INPUT_ERROR_EXIT = 2  # AC: `INVALID_ARGUMENTS` is an input error, exit 2 (AD-5)
SERVICES = {"uxui_verify": "run_verify_request", "uxui_rules": "run_rules", "uxui_skill_read": "run_skill_read",
            "uxui_status": "run_status", "uxui_tokens": "run_tokens"}
# (tool, arguments, JSON Pointers the result must list)
BAD_CALLS: list[tuple[str, Any, list[str]]] = [
    ("uxui_verify", {"release": "false"}, ["/release"]),
    ("uxui_verify", {"scope": "everything"}, ["/scope"]),
    ("uxui_verify", {"packageMode": 1, "scope": "bogus", "x": True}, ["/packageMode", "/scope", "/x"]),
    ("uxui_rules", {"extra": 1}, ["/extra"]),
    ("uxui_rules", {"level": "BOGUS"}, ["/level"]),
    ("uxui_skill_read", {}, [""]),  # `skillName` is required
    ("uxui_status", {"projectPath": 7}, ["/projectPath"]),
    ("uxui_tokens", [], [""]),  # arguments must be an object
    ("uxui_verify", "x", [""]),
]


@pytest.fixture()
def server(tmp_path: Path) -> mcp.UxuiMcpServer:
    srv = mcp.UxuiMcpServer(_make_sample_web_repo(tmp_path))
    init = srv.handle_request({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}})
    assert init is not None and "result" in init
    return srv


def _calls_of(tool: str, monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    seen: list[Any] = []
    monkeypatch.setitem(mcp.TOOL_HANDLERS[tool].__globals__, SERVICES[tool], lambda req, **_kw: seen.append(req))
    return seen


def _tools_call(srv: mcp.UxuiMcpServer, params: Any) -> dict[str, Any]:
    resp = srv.handle_request({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": params})
    assert resp is not None
    return resp


def test_story_4_3_invalid_arguments_is_a_run_error_with_exit_2() -> None:
    code = reason("INVALID_ARGUMENTS")
    assert code.value == ("INVALID_ARGUMENTS", Level.RUN, Status.ERROR, INPUT_ERROR_EXIT)


@pytest.mark.parametrize(("tool", "args", "paths"), BAD_CALLS, ids=[f"{t}-{i}" for i, (t, _, _) in enumerate(BAD_CALLS)])
def test_story_4_3_bad_arguments_never_reach_the_service(
    server: mcp.UxuiMcpServer, monkeypatch: pytest.MonkeyPatch, tool: str, args: Any, paths: list[str],
) -> None:
    seen = _calls_of(tool, monkeypatch)
    resp = _tools_call(server, {"name": tool, "arguments": args})
    result = resp["result"]
    payload = json.loads(result["content"][0]["text"])
    assert result["isError"] is True
    assert payload["status"] == "ERROR" and payload["reasonCode"] == "INVALID_ARGUMENTS" and payload["exitCode"] == INPUT_ERROR_EXIT
    assert [e["path"] for e in payload["errors"]] == paths
    assert all(e["message"] for e in payload["errors"])
    assert seen == [], "the service must not run"


def test_story_4_3_valid_arguments_reach_the_service_unchanged(server: mcp.UxuiMcpServer, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Any] = []
    monkeypatch.setitem(mcp.TOOL_HANDLERS["uxui_verify"].__globals__, "run_verify_request",
                        lambda req, **_kw: seen.append(req) or ({"status": "PASS"}, 0))
    resp = _tools_call(server, {"name": "uxui_verify", "arguments": {"scope": "changed", "release": False, "packageMode": True}})
    assert resp["result"]["isError"] is False
    assert len(seen) == 1 and (seen[0].scope, seen[0].release, seen[0].package_mode) == ("changed", False, True)
    # `arguments` left out means no arguments (alpha.1), never an error.
    resp = _tools_call(server, {"name": "uxui_verify"})
    assert resp["result"]["isError"] is False and len(seen) == 2


@pytest.mark.parametrize("params", [
    {"name": "uxui_khong_ton_tai", "arguments": {}},
    {"arguments": {}},
    {"name": 5},
    {"name": None, "arguments": {}},
    "x",
    ["uxui_status"],
], ids=["unknown-tool", "missing-name", "number-name", "null-name", "string-params", "array-params"])
def test_story_4_3_malformed_tools_call_gets_invalid_params(server: mcp.UxuiMcpServer, params: Any) -> None:
    resp = _tools_call(server, params)
    assert "result" not in resp
    assert resp["error"]["code"] == INVALID_PARAMS


@pytest.mark.parametrize("method", ["resources/read", "prompts/get"])
def test_story_4_3_non_object_params_of_other_methods_get_invalid_params(server: mcp.UxuiMcpServer, method: str) -> None:
    resp = server.handle_request({"jsonrpc": "2.0", "id": 6, "method": method, "params": "x"})
    assert resp is not None and resp["error"]["code"] == INVALID_PARAMS


def test_story_4_3_unknown_prompt_keeps_its_alpha1_error(server: mcp.UxuiMcpServer) -> None:
    resp = server.handle_request({"jsonrpc": "2.0", "id": 7, "method": "prompts/get", "params": {"name": "nope"}})
    assert resp is not None and resp["error"] == {"code": INVALID_PARAMS, "message": "Unknown prompt: nope"}
