"""MV-08, MV-16, MV-17 regressions (Story 4.4; FR-14; AD-17, AD-19): every MCP call reads the project it names,
and no reply is cut.

`baseline-cli` proof: only `tests.ledger` helpers, the alpha.1 commands `mcp serve --project
[--allow-external-paths]` and `init --project --agents --apply --json`, and messages on stdin; no `uxui_cli`
import. On a1e18fb a relative `projectPath` is resolved against the server's cwd (MV-16), resources ignore
`?projectPath=` and answer `Unknown resource URI` (MV-17), and `uxui_rules {}` is cut at 120 000 characters with
`[TRUNCATED]` (MV-08), so the marked assertions fail.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest

from tests.ledger.cli import framework_root, run_cli
from tests.ledger.constants import finding_marker
from tests.test_mcp_jsonrpc_baseline import INITIALIZE, serve

REFERENCE_CONSUMERS = ("enterprise", "marketing")
TRUNCATED = "[TRUNCATED]"
RESOURCE_URIS = ("uxui://config", "uxui://rulebook", "uxui://rule-index", "uxui://skills")
# One valid call of every tool; `uxui_context` without a Task hint is the longest alpha.1 reply after `uxui_rules`.
EVERY_TOOL: list[tuple[str, dict[str, Any]]] = [
    ("uxui_status", {}), ("uxui_doctor", {}), ("uxui_context", {}), ("uxui_rules", {}), ("uxui_skills_list", {}),
    ("uxui_skill_read", {"skillName": "uxui-audit"}), ("uxui_verify", {"scope": "full"}), ("uxui_tokens", {}),
]


def consumer_copy(dest: Path, name: str) -> Path:
    return Path(shutil.copytree(framework_root() / "consumers" / name, dest))


def tool_call(req_id: int, name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "method": "tools/call", "params": {"name": name, "arguments": args}}


def resource_read(req_id: int, uri: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "method": "resources/read", "params": {"uri": uri}}


def reply(out: list[Any], req_id: int) -> dict[str, Any]:
    found = [m for m in out if isinstance(m, dict) and m.get("id") == req_id]
    return found[0] if len(found) == 1 else {"replies": found}


def tool_payload(msg: dict[str, Any]) -> tuple[Any, Any]:
    """(`isError`, parsed text) of a tool result; the raw text when it is not JSON, None without a result."""
    result = msg.get("result")
    if not isinstance(result, dict):
        return None, None
    text = result.get("content", [{}])[0].get("text")
    try:
        return result.get("isError"), json.loads(text)
    except (TypeError, json.JSONDecodeError):
        return result.get("isError"), text


def resource_text(msg: dict[str, Any]) -> Any:
    result = msg.get("result")
    contents = result.get("contents") if isinstance(result, dict) else None
    return contents[0].get("text") if isinstance(contents, list) and contents else None


def resource_answer(msg: dict[str, Any]) -> Any:
    """The text of a resource, else its JSON-RPC error message (Story 3.3: a tampered Runtime is refused)."""
    text = resource_text(msg)
    error = msg.get("error")
    return text if text is not None else (f"error: {error.get('message')}" if isinstance(error, dict) else None)


def test_mv16_relative_project_path_resolved_against_server_root(tmp_path: Path) -> None:
    marker = finding_marker("MV-16")
    goc = consumer_copy(tmp_path / "goc", "enterprise")
    web = consumer_copy(goc / "apps" / "web", "marketing")
    outside = tmp_path / "outside"
    outside.mkdir()
    (goc / "escape").symlink_to(outside, target_is_directory=True)
    proc, out = serve(goc, [INITIALIZE, tool_call(1, "uxui_status", {"projectPath": "apps/web"}),
                            tool_call(2, "uxui_status", {"projectPath": "../outside"}),
                            tool_call(3, "uxui_status", {"projectPath": "escape"})])
    is_error, status = tool_payload(reply(out, 1))
    root = status.get("projectRoot") if isinstance(status, dict) else None
    assert is_error is False and root is not None and Path(root).resolve() == web.resolve(), (
        f"{marker} projectPath apps/web must resolve to {web} under --project, not the server cwd; got {str(reply(out, 1))[:300]}")
    for req_id in (2, 3):  # `..` and a symlink out of --project
        is_error, payload = tool_payload(reply(out, req_id))
        code = payload.get("reasonCode") if isinstance(payload, dict) else None
        assert is_error is True and code == "PATH_BOUNDARY_DENIED", (
            f"{marker} request {req_id} must be an isError tool result with PATH_BOUNDARY_DENIED, got {str(reply(out, req_id))[:300]}")
    assert proc.returncode == 0, f"server must exit 0 at end of input, got {proc.returncode}: {proc.stderr[-500:]}"


def _distinct_runtime(repo: Path) -> None:
    """Install the Runtime into `repo`, then make its Rulebook, Rule index and Skills differ from the bundled ones.

    Story 3.3 (AD-4): the CLI refuses that Runtime (`PIN_MISMATCH`), so its resources answer an error where repo B's
    answer data; alpha.1 read the edited files. Either way A's answers differ from B's."""
    # No `--agents`: the repo has a config, which is the source of Hosts (Story 2.12, `CONFIG_IS_SOURCE`).
    proc = run_cli("init", "--project", str(repo), "--apply", "--json", timeout=120)
    assert proc.returncode == 0, proc.stdout[-500:] + proc.stderr[-500:]
    runtime = repo / "vendor" / "rulebook"
    with (runtime / "RULEBOOK.md").open("a", encoding="utf-8") as f:
        f.write("\n<!-- repo A only -->\n")
    index = json.loads((runtime / "rule-index.json").read_text(encoding="utf-8"))
    index["rules"] = index["rules"][:-1]
    (runtime / "rule-index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    skills = sorted(p for p in (runtime / "skills").iterdir() if p.is_dir())
    shutil.rmtree(skills[-1])


def test_mv17_resources_read_the_project_asked(tmp_path: Path) -> None:
    marker = finding_marker("MV-17")
    repo_a = consumer_copy(tmp_path / "repos" / "a", "enterprise")
    repo_b = consumer_copy(tmp_path / "repos" / "b", "marketing")
    _distinct_runtime(repo_a)
    expected: dict[str, dict[str, Any]] = {}
    for repo in (repo_a, repo_b):  # a server of that repo alone is the reference
        _, own = serve(repo, [INITIALIZE, *(resource_read(i, u) for i, u in enumerate(RESOURCE_URIS))])
        expected[str(repo)] = {u: resource_answer(reply(own, i)) for i, u in enumerate(RESOURCE_URIS)}
    for uri in RESOURCE_URIS:
        a_text, b_text = expected[str(repo_a)][uri], expected[str(repo_b)][uri]
        assert a_text is not None and b_text is not None and a_text != b_text, f"setup: {uri} must differ between A and B"

    asks = [(uri, repo) for uri in RESOURCE_URIS for repo in (repo_b, repo_a)]
    lines = [resource_read(i, f"{uri}?projectPath={quote(str(repo), safe='/')}") for i, (uri, repo) in enumerate(asks)]
    proc, out = serve(tmp_path / "hub", [INITIALIZE, *lines], "--allow-external-paths")
    for i, (uri, repo) in enumerate(asks):
        got = resource_answer(reply(out, i))
        assert got == expected[str(repo)][uri], (
            f"{marker} {uri}?projectPath={repo.name} must return that repo's data; got {str(reply(out, i))[:300]}")
    assert proc.returncode == 0, f"server must exit 0 at end of input, got {proc.returncode}: {proc.stderr[-500:]}"


@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
def test_mv08_every_reply_is_whole_json(tmp_path: Path, consumer: str) -> None:
    marker = finding_marker("MV-08")
    repo = consumer_copy(tmp_path / consumer, consumer)
    calls = [tool_call(i, name, args) for i, (name, args) in enumerate(EVERY_TOOL)]
    proc, out = serve(repo, [INITIALIZE, *calls])
    assert all(isinstance(m, dict) for m in out), f"stdout must hold only JSON-RPC lines, got {[m for m in out if not isinstance(m, dict)][:1]}"
    for i, (name, _) in enumerate(EVERY_TOOL):
        msg = reply(out, i)
        _, payload = tool_payload(msg)
        text = msg.get("result", {}).get("content", [{}])[0].get("text", "") if isinstance(msg.get("result"), dict) else ""
        assert isinstance(payload, (dict, list)) and TRUNCATED not in text, (
            f"{marker} {name} on {consumer} must return whole JSON without {TRUNCATED}; "
            f"got {len(text)} characters ending {text[-80:]!r}")
    assert proc.returncode == 0, f"server must exit 0 at end of input, got {proc.returncode}: {proc.stderr[-500:]}"
