"""v4 read-only stdio MCP server end-to-end and vendor tamper detection."""
from __future__ import annotations

import json
from pathlib import Path
import pytest

from uxui_cli.constants import EXIT_CONFLICT, ConflictError, sha256_file
from uxui_cli.context import project_doctor, project_status, resolve_context
from uxui_cli.lifecycle import init_project
from uxui_cli.verify import run_verify

from tests.ledger.cli import run_cli
from tests.conftest import _make_sample_web_repo
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs


def test_mcp_stdio_end_to_end_and_security(tmp_path: Path, two_releases: dict) -> None:
    """Spawn real `uxui mcp serve` subprocess and verify JSON-RPC 2.0 MCP protocol + read-only security."""
    repo = _make_sample_web_repo(tmp_path)
    init_project(
        repo,
        **stack_inputs(repo),
        hosts=["claude", "codex"],
        profile="saas-erp-crm",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    before_hashes = {p.relative_to(repo).as_posix(): sha256_file(p) for p in sorted(repo.rglob("*")) if p.is_file()}

    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "1.0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 4, "method": "resources/list"},
        {"jsonrpc": "2.0", "id": 5, "method": "prompts/list"},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "uxui_status", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "uxui_doctor", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "uxui_context", "arguments": {"task": "enterprise"}}},
        {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "uxui_rules", "arguments": {"profile": "saas-erp-crm", "level": "MUST"}}},
        {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "uxui_skills_list", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "uxui_skill_read", "arguments": {"skillName": "uxui-audit"}}},
        {"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "uxui_verify", "arguments": {"scope": "full"}}},
        {"jsonrpc": "2.0", "id": 13, "method": "tools/call", "params": {"name": "uxui_tokens", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 14, "method": "resources/read", "params": {"uri": "uxui://config"}},
        {"jsonrpc": "2.0", "id": 15, "method": "prompts/get", "params": {"name": "uxui-audit", "arguments": {"scope": "src/"}}},
        # Security negative cases:
        {"jsonrpc": "2.0", "id": 16, "method": "tools/call", "params": {"name": "uxui_status", "arguments": {"projectPath": str(tmp_path.parent)}}},
        {"jsonrpc": "2.0", "id": 17, "method": "tools/call", "params": {"name": "uxui_skill_read", "arguments": {"skillName": "../../etc/passwd"}}},
        {"jsonrpc": "2.0", "id": 18, "method": "tools/call", "params": {"name": "uxui_unknown_tool", "arguments": {}}},
    ]
    payload = "\n".join(json.dumps(r) for r in requests) + "\n{broken json\n"

    # Story 3.3 (AD-4): the server reads only trusted Runtimes; the runner trusts the r1 release.
    proc = run_cli("mcp", "serve", "--project", str(repo), input_text=payload, timeout=30,
                   trust_zips=(two_releases["r1"]["consumerZip"],))
    assert proc.returncode == 0, proc.stderr
    lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    by_id = {m["id"]: m for m in lines if m.get("id") is not None}

    assert by_id[1]["result"]["serverInfo"]["name"] == "uxui-engineering"
    assert len(by_id[3]["result"]["tools"]) == 8
    assert len(by_id[4]["result"]["resources"]) == 4
    assert len(by_id[5]["result"]["prompts"]) == 4

    # Check tool results
    st_data = json.loads(by_id[6]["result"]["content"][0]["text"])
    assert st_data["initialized"] is True and st_data["pinMatch"] is True
    ctx_data = json.loads(by_id[8]["result"]["content"][0]["text"])
    assert ctx_data["pinStatus"] == "PINNED_OK"
    rules_data = json.loads(by_id[9]["result"]["content"][0]["text"])
    assert rules_data["matchedCount"] > 0
    sk_data = json.loads(by_id[10]["result"]["content"][0]["text"])
    assert sk_data["count"] == 18
    audit_skill = json.loads(by_id[11]["result"]["content"][0]["text"])
    assert "uxui-audit" in audit_skill["content"]
    ver_data = json.loads(by_id[12]["result"]["content"][0]["text"])
    assert ver_data["status"] == "PASS"
    tok_data = json.loads(by_id[13]["result"]["content"][0]["text"])
    assert tok_data["contrastPairCount"] == 160
    assert "uxui-audit" in by_id[15]["result"]["messages"][0]["content"]["text"]

    # Check security rejections
    # Story 4.4 (AD-17): a project outside the boundary is an `isError` tool result, no longer JSON-RPC -32000.
    assert by_id[16]["result"]["isError"] is True
    assert json.loads(by_id[16]["result"]["content"][0]["text"])["reasonCode"] == "PATH_BOUNDARY_DENIED"
    assert by_id[17]["result"]["isError"] is True
    # Story 4.3 (AD-17): an unknown tool is a protocol error (-32602), no longer an `isError` tool result.
    assert by_id[18]["error"]["code"] == -32602 and "result" not in by_id[18]
    parse_errs = [m for m in lines if m.get("id") is None and m.get("error", {}).get("code") == -32700]
    assert len(parse_errs) == 1

    # Strictly read-only: ZERO files modified in project!
    after_hashes = {p.relative_to(repo).as_posix(): sha256_file(p) for p in sorted(repo.rglob("*")) if p.is_file()}
    assert before_hashes == after_hashes


def test_silent_vendor_tamper_caught_everywhere(tmp_path: Path, two_releases: dict) -> None:
    """Tampering vendor/rulebook/tokens/tokens.css WITHOUT editing MANIFEST.json MUST be caught by status, doctor, context, verify & MCP."""
    repo = _make_sample_web_repo(tmp_path)
    init_project(
        repo,
        **stack_inputs(repo),
        hosts=["codex"],
        profile="saas-erp-crm",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    # Tamper runtime file silently without changing MANIFEST.json
    tokens_css = repo / "vendor/rulebook/tokens/tokens.css"
    tokens_css.write_text(tokens_css.read_text(encoding="utf-8") + "\n/* tampered */\n", encoding="utf-8")

    st = project_status(repo)
    assert st["pinMatch"] is False
    assert st["runtimeIntegrityError"] is not None

    doc = project_doctor(repo)
    assert doc["status"] == "ISSUES_FOUND"
    assert any(f["code"] == "PIN_MISMATCH" for f in doc["findings"])

    with pytest.raises(ConflictError) as exc:
        resolve_context(repo, strict_pin=True)
    assert exc.value.reason_code == "PIN_MISMATCH"

    ver, code = run_verify(repo, scope="full")
    assert code == EXIT_CONFLICT
    assert ver["status"] == "BLOCKED"
    assert ver["reasonCode"] == "PIN_MISMATCH"

    # Also verify MCP server catches silent vendor tampering
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "uxui_status", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "uxui_verify", "arguments": {"scope": "full"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "uxui_context", "arguments": {}}},
    ]
    proc = run_cli("mcp", "serve", "--project", str(repo), input_text="\n".join(json.dumps(r) for r in reqs) + "\n", timeout=30)
    assert proc.returncode == 0
    by_id = {m["id"]: m for m in (json.loads(l) for l in proc.stdout.splitlines() if l.strip())}
    assert json.loads(by_id[2]["result"]["content"][0]["text"])["pinMatch"] is False
    assert by_id[3]["result"]["isError"] is True
    assert json.loads(by_id[3]["result"]["content"][0]["text"])["reasonCode"] == "PIN_MISMATCH"
    # Story 4.1b: `uxui_context` shares `uxui context`'s request default (strict Pin) and stops like it.
    assert "[PIN_MISMATCH]" in by_id[4]["error"]["message"]
