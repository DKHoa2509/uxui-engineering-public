"""Story 4.1b AC 4: the recorded alpha.1 MCP session and its replay through `uxui mcp serve` of one code root.

Split out of `tests/test_mcp_replay_parity.py` (file size); that test compares the replays of two code roots.
Tool texts and JSON resource texts are parsed, then only `runId`, `timestamp` and the absolute paths of the code
root and the run directory are normalized.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.story_parity import CODE_TOKEN

VOLATILE_KEYS = frozenset({"runId", "timestamp"})
PLACEHOLDER = "<volatile>"
RUN_TOKEN = "<RUN>"
# The replay runs `verify` of the Consumer once per side; bound the whole session.
SESSION_TIMEOUT_SEC = 300
TOOLS_LIST_ID = 3  # `tools/list` in `SESSION`

CALLS: list[tuple[str, dict[str, Any]]] = [
    ("uxui_status", {}),
    ("uxui_doctor", {}),
    ("uxui_context", {"task": "accessibility form"}),
    ("uxui_rules", {"level": "MUST", "task": "tokens"}),
    ("uxui_skills_list", {}),
    ("uxui_skill_read", {"skillName": "uxui-audit"}),
    ("uxui_verify", {"scope": "full"}),
    ("uxui_tokens", {}),
]
URIS = ("uxui://rulebook", "uxui://rule-index", "uxui://skills", "uxui://config")
SESSION: list[dict[str, Any]] = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize",
     "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "replay", "version": "1"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "ping"},
    {"jsonrpc": "2.0", "id": TOOLS_LIST_ID, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 4, "method": "resources/list"},
    {"jsonrpc": "2.0", "id": 5, "method": "prompts/list"},
    *({"jsonrpc": "2.0", "id": 10 + i, "method": "tools/call", "params": {"name": n, "arguments": a}}
      for i, (n, a) in enumerate(CALLS)),
    *({"jsonrpc": "2.0", "id": 30 + i, "method": "resources/read", "params": {"uri": u}} for i, u in enumerate(URIS)),
    {"jsonrpc": "2.0", "id": 40, "method": "prompts/get", "params": {"name": "uxui-audit", "arguments": {"scope": "src/"}}},
]

# Story 3.4a: response fields its Reason code mapping changed on purpose (AD-5, FR-12).
VERIFY_CALL_ID = 10 + [n for n, _ in CALLS].index("uxui_verify")


def _parsed_text(text: str) -> Any:
    try:
        return {"parsedText": json.loads(text)}
    except json.JSONDecodeError:
        return text


def _expand(msg: Any) -> Any:
    """Parse the JSON text inside tool results and JSON resources, so volatile keys inside are normalized."""
    result = msg.get("result") if isinstance(msg, dict) else None
    if isinstance(result, dict):
        for item in result.get("content", []) + result.get("contents", []):
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                item["text"] = _parsed_text(item["text"])
    return msg


def _normalize(value: Any, roots: dict[str, str]) -> Any:
    if isinstance(value, dict):
        return {k: (PLACEHOLDER if k in VOLATILE_KEYS else _normalize(v, roots)) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize(v, roots) for v in value]
    if isinstance(value, str):
        for path, token in roots.items():
            value = value.replace(path, token)
    return value


def _roots(code: Path, run_root: Path) -> dict[str, str]:
    paths = {str(code): CODE_TOKEN, str(code.resolve()): CODE_TOKEN, str(run_root): RUN_TOKEN, str(run_root.resolve()): RUN_TOKEN}
    return dict(sorted(paths.items(), key=lambda kv: len(kv[0]), reverse=True))  # longest first (macOS /private)


def replay(code: Path, run_root: Path, project: Path) -> dict[Any, Any]:
    payload = "".join(json.dumps(m) + "\n" for m in SESSION)
    cli = run_root.parent / "cli-install" / "uxui"  # Story 8.6: `UXUI_BIN` outside the project, never started
    cli.parent.mkdir(parents=True, exist_ok=True)
    cli.write_text("#!/bin/sh\n", encoding="utf-8")
    cli.chmod(0o755)
    proc = run_cli("mcp", "serve", "--project", str(project), input_text=payload, cwd=run_root, code_root=code,
                   env={"PYTHONDONTWRITEBYTECODE": "1", "UXUI_BIN": str(cli)}, timeout=SESSION_TIMEOUT_SEC)
    assert proc.returncode == 0, proc.stderr
    msgs = [_expand(json.loads(line)) for line in proc.stdout.splitlines() if line.strip()]
    return {m.get("id"): _normalize(m, _roots(code, run_root)) for m in msgs}
