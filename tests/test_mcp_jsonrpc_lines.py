"""Story 4.2 (FR-13; AD-1, AD-9, AD-17): malformed and oversized JSON-RPC lines, post-fix checks.

These use `--max-line-bytes` (absent in alpha.1) or import the `mcp` barrel, so the MV-18 ones are `fixTests`
of the ledger entry; the alpha.1-provable regressions are in `tests/test_mcp_jsonrpc_baseline.py`.
"""
from __future__ import annotations

import ast
import io
import json
from pathlib import Path
from typing import Any

import pytest

from uxui_cli import mcp
from tests.ledger.cli import run_cli
from tests.test_mcp_jsonrpc_baseline import INIT_ID, INITIALIZE, INVALID_REQUEST, PARSE_ERROR, SCENARIOS, serve

REPO = Path(__file__).resolve().parents[1]
MCP_DIR = REPO / "uxui_cli" / "mcp"
CONFIG_SCHEMA = REPO / "schemas" / "design.config.v2.schema.json"
SMALL_LIMIT = 1024  # AC: `--max-line-bytes 1024` against a 2 KiB line
TWO_KIB = 2 * 1024


def _padded_ping(req_id: int, size: int) -> str:
    head = '{"jsonrpc":"2.0","id":%d,"method":"ping","params":{"pad":"' % req_id
    return head + "x" * (size - len(head) - 3) + '"}}'


def _is_response(msg: Any) -> bool:
    return (isinstance(msg, dict) and msg.get("jsonrpc") == "2.0" and "id" in msg
            and (("result" in msg) != ("error" in msg)))


def test_story_4_2_malformed_lines_get_parse_or_invalid_request_errors(tmp_path: Path) -> None:
    proc, out = serve(tmp_path / "p", SCENARIOS["malformed-lines"])
    assert proc.returncode == 0, proc.stderr
    codes = [(m["id"], m["error"]["code"]) for m in out if "error" in m]
    assert codes == [(None, PARSE_ERROR), (None, INVALID_REQUEST), (4, INVALID_REQUEST)]
    assert out[-1] == {"jsonrpc": "2.0", "id": 5, "result": {}}


@pytest.mark.parametrize("scenario", sorted(SCENARIOS))
def test_story_4_2_stdout_only_json_rpc_and_diagnostics_on_stderr(tmp_path: Path, scenario: str) -> None:
    lines = SCENARIOS[scenario]
    proc, out = serve(tmp_path / "p", lines)
    assert proc.returncode == 0, proc.stderr
    assert out and all(_is_response(m) for m in out), [str(m)[:200] for m in out if not _is_response(m)]
    sent_ids = [m["id"] for m in lines if isinstance(m, dict) and isinstance(m.get("id"), (str, int))]
    # Every message with a valid id gets exactly one reply with that id; id null only for lines without one.
    assert sorted(map(str, sent_ids)) == sorted(str(m["id"]) for m in out if m["id"] is not None)
    assert len([m for m in out if m["id"] is None]) <= len(lines) - len(sent_ids)
    if scenario in ("malformed-lines", "mv18-oversized-line"):
        assert "uxui mcp:" in proc.stderr  # parse errors and oversized lines are diagnosed on stderr


def test_mv18_max_line_bytes_flag_limits_lines(tmp_path: Path) -> None:
    lines = [INITIALIZE, _padded_ping(7, TWO_KIB), {"jsonrpc": "2.0", "id": 8, "method": "ping"}]
    proc, out = serve(tmp_path / "p", lines, "--max-line-bytes", str(SMALL_LIMIT))
    assert proc.returncode == 0, proc.stderr
    assert [m["id"] for m in out] == [INIT_ID, None, 8]
    assert out[1]["error"]["code"] == INVALID_REQUEST and str(SMALL_LIMIT) in out[1]["error"]["message"]
    # Without the flag the same 2 KiB line is served (default 4 MiB).
    proc, out = serve(tmp_path / "q", lines)
    assert [m["id"] for m in out] == [INIT_ID, 7, 8]


@pytest.mark.parametrize("value", ["0", "-1"])
def test_mv18_max_line_bytes_must_be_positive(tmp_path: Path, value: str) -> None:
    proc = run_cli("mcp", "serve", "--project", str(tmp_path), "--max-line-bytes", value, input_text="", timeout=60)
    assert proc.returncode == 2 and "max-line-bytes" in proc.stderr and not proc.stdout.strip()


class _RecordingStdin(io.BytesIO):
    """Binary stdin that records the most bytes any single read handed out."""

    def __init__(self, data: bytes) -> None:
        super().__init__(data)
        self.largest_read = 0

    def readline(self, size: int | None = -1) -> bytes:
        chunk = super().readline(size)
        self.largest_read = max(self.largest_read, len(chunk))
        return chunk

    def read(self, size: int | None = -1) -> bytes:
        chunk = super().read(size)
        self.largest_read = max(self.largest_read, len(chunk))
        return chunk


def test_mv18_oversized_line_never_held_whole_in_memory(tmp_path: Path) -> None:
    long_line = _padded_ping(2, 64 * SMALL_LIMIT)
    data = "".join(json.dumps(m) + "\n" if isinstance(m, dict) else m + "\n" for m in
                   [INITIALIZE, long_line, {"jsonrpc": "2.0", "id": 3, "method": "ping"}]).encode("utf-8")
    stdin, stdout, stderr = _RecordingStdin(data), io.StringIO(), io.StringIO()
    srv = mcp.UxuiMcpServer(tmp_path)
    assert srv.serve_stdio(stdin, stdout, max_line_bytes=SMALL_LIMIT, stderr=stderr) == 0
    out = [json.loads(line) for line in stdout.getvalue().splitlines()]
    assert [m["id"] for m in out] == [INIT_ID, None, 3] and out[1]["error"]["code"] == INVALID_REQUEST
    assert stdin.largest_read <= SMALL_LIMIT + 1  # the line is skipped in bounded chunks, never read whole
    assert f"{len(long_line) + 1} bytes" in stderr.getvalue()


def test_mv18_mcp_never_imports_config_and_config_has_no_mcp_server_key() -> None:
    assert mcp.MAX_LINE_BYTES == 4 * 1024 * 1024
    for path in sorted(MCP_DIR.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                names = [node.module or ""] + [a.name for a in node.names]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            assert not any(n == "config" or n.endswith(".config") or n.startswith("config.") for n in names), path.name
    mcp_cfg = json.loads(CONFIG_SCHEMA.read_text(encoding="utf-8"))["properties"]["agentIntegration"]["properties"]["mcp"]
    assert set(mcp_cfg["properties"]) == {"enabled", "mode"} and mcp_cfg["additionalProperties"] is False  # alpha.1 keys only


@pytest.mark.parametrize("message, reply_id", [
    ({"jsonrpc": "2.0", "id": True, "method": "ping"}, None),
    ({"jsonrpc": "2.0", "id": {"a": 1}, "method": "ping"}, None),
    ({"jsonrpc": "1.0", "id": 6, "method": "ping"}, 6),
    ({"jsonrpc": "2.0", "id": 6}, 6),
    ("ping", None),
])
def test_story_4_2_invalid_frames_get_invalid_request(tmp_path: Path, message: Any, reply_id: Any) -> None:
    resp = mcp.UxuiMcpServer(tmp_path).handle_request(message)
    assert resp is not None and resp["id"] == reply_id and resp["error"]["code"] == INVALID_REQUEST and "result" not in resp


def test_story_4_2_unknown_method_with_id_still_method_not_found(tmp_path: Path) -> None:
    srv = mcp.UxuiMcpServer(tmp_path)
    srv.handle_request(INITIALIZE)
    assert srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": "khong-ton-tai"})["error"]["code"] == -32601
    assert srv.handle_request({"jsonrpc": "2.0", "method": "khong-ton-tai"}) is None


# --- Review H-4: no single line stops the server (Story 4.2 AC: every bad line gets an error, the next is served) ---

DEEP_NESTING = 200_000  # far past the decoder's recursion limit (default 1000 frames)
BIG_INT_DIGITS = 5_000  # past Python's int/str conversion limit (4300 digits)
METHOD_NOT_FOUND = -32601
H4_LINES = {
    "deep-array": ("[" * DEEP_NESTING + "]" * DEEP_NESTING, None, PARSE_ERROR),
    "deep-params": ('{"jsonrpc":"2.0","id":11,"method":"ping","params":' + '{"a":' * DEEP_NESTING + "1"
                    + "}" * DEEP_NESTING + "}", None, PARSE_ERROR),
    "lone-surrogate-id": ('{"jsonrpc":"2.0","id":"\\ud800","method":"ping"}', None, INVALID_REQUEST),
    "lone-surrogate-method": ('{"jsonrpc":"2.0","id":12,"method":"\\udfff"}', 12, METHOD_NOT_FOUND),
    "nan-id": ('{"jsonrpc":"2.0","id":NaN,"method":"ping"}', None, PARSE_ERROR),
    "huge-int-id": ('{"jsonrpc":"2.0","id":' + "9" * BIG_INT_DIGITS + ',"method":"ping"}', None, PARSE_ERROR),
}


@pytest.mark.parametrize("case", sorted(H4_LINES))
def test_story_4_2_h4_bad_line_gets_an_error_and_the_server_keeps_serving(tmp_path: Path, case: str) -> None:
    line, want_id, want_code = H4_LINES[case]
    proc, out = serve(tmp_path / "p", [INITIALIZE, line, {"jsonrpc": "2.0", "id": 99, "method": "ping"}])
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert all(isinstance(m, dict) for m in out), out  # every stdout line is JSON
    errors = [m for m in out if "error" in m]
    assert [(m["id"], m["error"]["code"]) for m in errors] == [(want_id, want_code)], errors
    assert out[-1] == {"jsonrpc": "2.0", "id": 99, "result": {}}


def test_story_4_2_h4_reply_with_a_lone_surrogate_is_written_as_utf8(tmp_path: Path) -> None:
    """In process, through a strict UTF-8 stdout like the real one: the echoed method name is a `\\u` escape."""
    raw = io.BytesIO(b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n'
                     b'{"jsonrpc":"2.0","id":2,"method":"\\ud800"}\n{"jsonrpc":"2.0","id":3,"method":"ping"}\n')
    out_bytes = io.BytesIO()
    stdout = io.TextIOWrapper(out_bytes, encoding="utf-8", errors="strict", newline="\n")
    assert mcp.UxuiMcpServer(tmp_path).serve_stdio(raw, stdout, stderr=io.StringIO()) == 0
    stdout.flush()
    replies = [json.loads(x) for x in out_bytes.getvalue().decode("utf-8").splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3] and replies[1]["error"]["code"] == METHOD_NOT_FOUND
