"""MV-05 regressions (Story 4.3; FR-13; AD-17, AD-19): tool arguments are checked against the published schema.

`baseline-cli` proof: only `tests.ledger` helpers, the alpha.1 command `mcp serve --project`, and messages on
stdin; no `uxui_cli` import. The server runs on a copy of the Reference consumer `consumers/enterprise`. On
a1e18fb `{"release": "false"}` runs verify with `release=True`, `scope: "everything"` reaches verify
(`INVALID_SCOPE`), an unknown `uxui_rules` argument is ignored, an unknown tool or a missing `name` is an
`isError` tool result, and non-object `params` get -32603, so the marked assertions fail.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from tests.ledger.cli import framework_root
from tests.ledger.constants import finding_marker
from tests.test_mcp_jsonrpc_baseline import INITIALIZE, serve

INVALID_PARAMS = -32602
INVALID_ARGUMENTS = "INVALID_ARGUMENTS"
# Exactly the fields of the INVALID_ARGUMENTS tool payload: a verify Envelope would carry many more.
INVALID_ARGUMENTS_FIELDS = {"status", "reasonCode", "error", "exitCode", "errors"}
REFERENCE_CONSUMER = "enterprise"


def _consumer_copy(tmp_path: Path) -> Path:
    return Path(shutil.copytree(framework_root() / "consumers" / REFERENCE_CONSUMER, tmp_path / REFERENCE_CONSUMER))


def _call(req_id: int, name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "method": "tools/call", "params": {"name": name, "arguments": args}}


def _reply(out: list[Any], req_id: int) -> dict[str, Any]:
    found = [m for m in out if isinstance(m, dict) and m.get("id") == req_id]
    return found[0] if len(found) == 1 else {"replies": found}


def _tool_payload(reply: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """(`isError`, parsed text of the first content item) of a tool result; `{}` when there is none."""
    result = reply.get("result")
    if not isinstance(result, dict):
        return None, {}
    try:
        payload = json.loads(result["content"][0]["text"])
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        return result.get("isError"), {}
    return result.get("isError"), payload if isinstance(payload, dict) else {}


def _assert_invalid_arguments(reply: dict[str, Any], paths: list[str], marker: str) -> None:
    is_error, payload = _tool_payload(reply)
    assert is_error is True and payload.get("reasonCode") == INVALID_ARGUMENTS, (
        f"{marker} expected an isError tool result with {INVALID_ARGUMENTS}, got {str(reply)[:400]}")
    assert [e.get("path") for e in payload.get("errors", [])] == paths, (
        f"{marker} expected the bad argument paths {paths}, got {payload.get('errors')}")
    assert set(payload) == INVALID_ARGUMENTS_FIELDS, (
        f"{marker} no service may run on invalid arguments; payload fields {sorted(payload)}")


def test_mv05_string_release_rejected(tmp_path: Path) -> None:
    marker = finding_marker("MV-05")
    proc, out = serve(_consumer_copy(tmp_path), [INITIALIZE, _call(1, "uxui_verify", {"release": "false"})])
    _assert_invalid_arguments(_reply(out, 1), ["/release"], marker)
    assert proc.returncode == 0, f"server must exit 0 at end of input, got {proc.returncode}: {proc.stderr[-500:]}"


def test_mv05_unknown_scope_and_unknown_rules_argument_rejected(tmp_path: Path) -> None:
    marker = finding_marker("MV-05")
    proc, out = serve(_consumer_copy(tmp_path), [
        INITIALIZE,
        _call(1, "uxui_verify", {"scope": "everything"}),
        _call(2, "uxui_rules", {"level": "MUST", "extra": 1}),
    ])
    _assert_invalid_arguments(_reply(out, 1), ["/scope"], marker)
    _assert_invalid_arguments(_reply(out, 2), ["/extra"], marker)
    assert proc.returncode == 0, f"server must exit 0 at end of input, got {proc.returncode}: {proc.stderr[-500:]}"


def test_mv05_unknown_tool_missing_name_and_non_object_params_get_invalid_params(tmp_path: Path) -> None:
    marker = finding_marker("MV-05")
    proc, out = serve(_consumer_copy(tmp_path), [
        INITIALIZE,
        _call(1, "uxui_khong_ton_tai", {}),
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"arguments": {}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": "x"},
    ])
    for req_id in (1, 2, 3):
        reply = _reply(out, req_id)
        err = reply.get("error")
        code = err.get("code") if isinstance(err, dict) else None
        assert code == INVALID_PARAMS and "result" not in reply, (
            f"{marker} request {req_id} must get protocol error {INVALID_PARAMS}, got {str(reply)[:300]}")
    assert proc.returncode == 0, f"server must exit 0 at end of input, got {proc.returncode}: {proc.stderr[-500:]}"
