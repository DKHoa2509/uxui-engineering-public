"""MV-03, MV-04, MV-18 regressions (Story 4.2; FR-13; AD-17, AD-19): bad JSON-RPC lines never stop the server.

`baseline-cli` proof: only `tests.ledger` helpers and the alpha.1 command `mcp serve --project`; messages go in
on stdin. No `uxui_cli` import. On a1e18fb the server answers `method: 5` with -32601 and then dies on the same
method without `id`, answers notifications and `id: null`, answers a 5 MiB line in full and serves `tools/list`
before `initialize`, so the marked assertions fail.

`SCENARIOS` is reused by `tests/test_mcp_jsonrpc_lines.py` to check stdout/stderr of every scenario.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker

INVALID_REQUEST, PARSE_ERROR = -32600, -32700
MIB = 1024 * 1024
OVERSIZED_LINE_BYTES = 5 * MIB  # AC: a 5 MiB line against the default 4 MiB limit
INIT_ID = "init"
INITIALIZE = {"jsonrpc": "2.0", "id": INIT_ID, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
NOTIFICATIONS = [
    {"jsonrpc": "2.0", "method": "tools/list"},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "method": "khong-ton-tai"},
]


def _line(message: Any) -> str:
    return message if isinstance(message, str) else json.dumps(message)


def _oversized_ping() -> str:
    """A valid `ping` (id 2) padded to 5 MiB: alpha.1 answers it, the fixed server rejects the line unread."""
    head = '{"jsonrpc":"2.0","id":2,"method":"ping","params":{"pad":"'
    tail = '"}}'
    return head + "x" * (OVERSIZED_LINE_BYTES - len(head) - len(tail)) + tail


# Scenario name → stdin lines (dict = JSON message, str = raw line).
SCENARIOS: dict[str, list[Any]] = {
    "mv03-non-string-method": [INITIALIZE, {"jsonrpc": "2.0", "id": 1, "method": 5}, {"jsonrpc": "2.0", "method": 5},
                               {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}],
    "mv04-notifications": [INITIALIZE, *NOTIFICATIONS, {"jsonrpc": "2.0", "id": 9, "method": "ping"}],
    "mv04-null-id": [INITIALIZE, {"jsonrpc": "2.0", "id": None, "method": "ping"}],
    "mv18-oversized-line": [INITIALIZE, _oversized_ping(), {"jsonrpc": "2.0", "id": 3, "method": "tools/list"}],
    "mv18-before-initialize": [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, {"jsonrpc": "2.0", "id": 2, "method": "ping"},
                               INITIALIZE, {"jsonrpc": "2.0", "id": 3, "method": "tools/list"}],
    "malformed-lines": [INITIALIZE, "{not json", "[1, 2]", {"id": 4, "method": "ping"},
                        {"jsonrpc": "2.0", "id": 5, "method": "ping"}],
}


def serve(project: Path, lines: list[Any], *flags: str) -> tuple[subprocess.CompletedProcess[str], list[Any]]:
    """Run one `uxui mcp serve` session; stdout lines that are not JSON stay as raw strings."""
    project.mkdir(parents=True, exist_ok=True)
    payload = "".join(_line(m) + "\n" for m in lines)
    proc = run_cli("mcp", "serve", "--project", str(project), *flags, input_text=payload, timeout=60)
    out: list[Any] = []
    for raw in proc.stdout.splitlines():
        try:
            out.append(json.loads(raw))
        except json.JSONDecodeError:
            out.append(raw)
    return proc, out


def _by_id(out: list[Any], req_id: Any) -> list[dict[str, Any]]:
    return [m for m in out if isinstance(m, dict) and "id" in m and m["id"] == req_id]


def _code(msg: dict[str, Any]) -> Any:
    err = msg.get("error")
    return err.get("code") if isinstance(err, dict) else None


def _is_tool_list(msg: dict[str, Any]) -> bool:
    result = msg.get("result")
    return isinstance(result, dict) and isinstance(result.get("tools"), list) and bool(result["tools"])


def test_mv03_non_string_method_keeps_server_alive(tmp_path: Path) -> None:
    marker = finding_marker("MV-03")
    proc, out = serve(tmp_path / "p", SCENARIOS["mv03-non-string-method"])
    first = _by_id(out, 1)
    assert [_code(m) for m in first] == [INVALID_REQUEST], f"{marker} id 1 with method 5 must get -32600, got {first}; stderr={proc.stderr[-500:]}"
    second = _by_id(out, 2)
    assert len(second) == 1 and _is_tool_list(second[0]), f"{marker} tools/list id 2 after a bad method must be answered, got {out[-2:]}"
    unanswerable = [m for m in out if isinstance(m, dict) and m.get("id") is None]
    assert [_code(m) for m in unanswerable] == [INVALID_REQUEST], f"{marker} method 5 without id must get one -32600 with id null, got {unanswerable}"
    assert proc.returncode == 0, f"{marker} server must stay alive and exit 0 at end of input, got {proc.returncode}: {proc.stderr[-500:]}"


def test_mv04_notification_never_answered(tmp_path: Path) -> None:
    marker = finding_marker("MV-04")
    proc, out = serve(tmp_path / "p", SCENARIOS["mv04-notifications"])
    after_init = [m for m in out if not (isinstance(m, dict) and m.get("id") == INIT_ID)]
    assert [m.get("id") if isinstance(m, dict) else m for m in after_init] == [9], (
        f"{marker} notifications must never be answered; expected only the reply to id 9, got {after_init}")

    proc, out = serve(tmp_path / "q", SCENARIOS["mv04-null-id"])
    replies = [m for m in out if not (isinstance(m, dict) and m.get("id") == INIT_ID)]
    assert len(replies) == 1 and isinstance(replies[0], dict), f"{marker} id null must get exactly one reply, got {replies}"
    assert _code(replies[0]) == INVALID_REQUEST and "result" not in replies[0], (
        f"{marker} id null must get -32600 and no result, got {replies[0]}")


def test_mv18_oversized_line_answered_and_server_continues(tmp_path: Path) -> None:
    marker = finding_marker("MV-18")
    proc, out = serve(tmp_path / "p", SCENARIOS["mv18-oversized-line"])
    assert not _by_id(out, 2), f"{marker} a 5 MiB line must not be served, got a reply for its id 2: {str(_by_id(out, 2))[:200]}"
    rejected = [m for m in out if isinstance(m, dict) and m.get("id") is None]
    assert [_code(m) for m in rejected] == [INVALID_REQUEST], f"{marker} a 5 MiB line must get -32600, got {str(rejected)[:300]}"
    after = _by_id(out, 3)
    assert len(after) == 1 and _is_tool_list(after[0]), f"{marker} the request after a 5 MiB line must be answered, got {str(out)[-300:]}"
    assert proc.returncode == 0, f"{marker} server must exit 0 at end of input, got {proc.returncode}"


def test_mv18_request_before_initialize_rejected(tmp_path: Path) -> None:
    marker = finding_marker("MV-18")
    proc, out = serve(tmp_path / "p", SCENARIOS["mv18-before-initialize"])
    early = _by_id(out, 1)
    assert len(early) == 1 and _code(early[0]) == INVALID_REQUEST and "initialize" in early[0]["error"].get("message", ""), (
        f"{marker} tools/list before initialize must get -32600 asking for initialize, got {str(early)[:300]}")
    assert _by_id(out, 2) == [{"jsonrpc": "2.0", "id": 2, "result": {}}], f"{marker} ping before initialize must get an empty result, got {_by_id(out, 2)}"
    later = _by_id(out, 3)
    assert len(later) == 1 and _is_tool_list(later[0]), f"{marker} tools/list after initialize must be answered, got {later}"
    assert proc.returncode == 0, f"{marker} server must exit 0 at end of input, got {proc.returncode}"
