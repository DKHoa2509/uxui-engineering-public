"""Story 4.4 (FR-14; AD-17, AD-23; NFR-3): per-project calls, Rule pages and no writes, checked after the fix.

Post-fix checks (they import `uxui_cli` or use `--cursor`, which alpha.1 lacks), listed as `fixTests` of MV-08,
MV-16 and MV-17. The `baseline-cli` regressions are in `tests/test_mcp_project_baseline.py`.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.ledger.cli import run_cli
from tests.test_mcp_project_baseline import EVERY_TOOL, RESOURCE_URIS
from uxui_cli import mcp
from uxui_cli.context import NEXT_CURSOR, RULES_PAGE_SIZE, RulesRequest, query_rules, run_rules
from uxui_cli.lifecycle import init_project, update_project
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs

INVALID_PARAMS, SERVER_ERROR = -32602, -32000
INPUT_ERROR_EXIT = 2


def _server(root: Path, **kw: Any) -> mcp.UxuiMcpServer:
    srv = mcp.UxuiMcpServer(root, **kw)
    assert "result" in (srv.handle_request({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}) or {})
    return srv


def _tool(srv: mcp.UxuiMcpServer, name: str, args: dict[str, Any]) -> tuple[bool, Any]:
    resp = srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    assert resp is not None and "result" in resp, resp
    return resp["result"]["isError"], json.loads(resp["result"]["content"][0]["text"])


def _resource(srv: mcp.UxuiMcpServer, uri: str) -> dict[str, Any]:
    resp = srv.handle_request({"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": uri}})
    assert resp is not None
    return resp


def _pages(fetch: Any) -> list[dict[str, Any]]:
    pages = [fetch(None)]
    while NEXT_CURSOR in pages[-1]:
        pages.append(fetch(pages[-1][NEXT_CURSOR]))
    return pages


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    return _make_sample_web_repo(tmp_path)


def test_mv08_rules_pages_join_to_the_full_list(repo: Path) -> None:
    srv = _server(repo)
    pages = _pages(lambda c: _tool(srv, "uxui_rules", {} if c is None else {"cursor": c})[1])
    full = [r["id"] for r in query_rules()["rules"]]
    assert len(full) > RULES_PAGE_SIZE == 50
    assert all(len(p["rules"]) <= RULES_PAGE_SIZE for p in pages) and NEXT_CURSOR not in pages[-1]
    joined = [r["id"] for p in pages for r in p["rules"]]
    assert joined == full and len(set(joined)) == len(joined)
    assert {p["matchedCount"] for p in pages} == {len(full)}


def test_mv08_cli_cursor_returns_the_same_page(repo: Path) -> None:
    srv = _server(repo)
    mcp_pages = _pages(lambda c: _tool(srv, "uxui_rules", {"level": "MUST"} if c is None else {"level": "MUST", "cursor": c})[1])
    assert len(mcp_pages) > 1

    def cli_page(cursor: str | None) -> dict[str, Any]:
        proc = run_cli("rules", "--project", str(repo), "--level", "MUST", *(("--cursor", cursor) if cursor else ()), "--json")
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return json.loads(proc.stdout)

    cli_pages = _pages(cli_page)
    assert [p["rules"] for p in cli_pages] == [p["rules"] for p in mcp_pages]
    assert [p.get(NEXT_CURSOR) for p in cli_pages] == [p.get(NEXT_CURSOR) for p in mcp_pages]


def test_mv08_bad_cursor_is_invalid_arguments(repo: Path) -> None:
    srv = _server(repo)
    first = _tool(srv, "uxui_rules", {})[1]
    for args in ({"cursor": "not-a-cursor"}, {"level": "MUST", "cursor": first[NEXT_CURSOR]}):
        is_error, payload = _tool(srv, "uxui_rules", args)
        assert is_error is True and payload["reasonCode"] == "INVALID_ARGUMENTS" and payload["exitCode"] == INPUT_ERROR_EXIT
    proc = run_cli("rules", "--project", str(repo), "--cursor", "not-a-cursor", "--json")
    assert proc.returncode == INPUT_ERROR_EXIT and json.loads(proc.stdout)["reasonCode"] == "INVALID_ARGUMENTS"


def test_mv08_page_size_is_declared_on_the_request_type(repo: Path) -> None:
    assert RulesRequest().page_size == RULES_PAGE_SIZE
    schema = next(t for t in mcp.TOOLS_SPEC if t["name"] == "uxui_rules")["inputSchema"]["properties"]
    assert "pageSize" not in schema and schema["cursor"] == {"type": "string"}
    pages = _pages(lambda c: run_rules(RulesRequest(project=repo, page_size=10, cursor=c)))
    baseline = Path(__file__).resolve().parents[1] / "governance/rule-baseline.json"
    required = json.loads(baseline.read_text(encoding="utf-8"))["requiredIds"]
    assert [len(p["rules"]) for p in pages] == [10] * 14 + [7]  # 127 retained, six advisory ARC rules, eight of alpha.11, six after
    assert [r["id"] for p in pages for r in p["rules"]] == required


def test_mv08_long_tool_text_is_never_cut(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    big = {"rules": [{"id": f"R-{i}", "text": "x" * 1000} for i in range(300)]}
    monkeypatch.setitem(mcp.TOOL_HANDLERS["uxui_tokens"].__globals__, "run_tokens", lambda _req, **_kw: big)
    _, payload = _tool(_server(repo), "uxui_tokens", {})
    assert payload == big


def test_mv16_missing_project_is_an_is_error_result(repo: Path) -> None:
    is_error, payload = _tool(_server(repo), "uxui_status", {"projectPath": "khong-co"})
    assert is_error is True and payload["reasonCode"] == "MISSING_PATH"


def test_mv17_resource_query_is_checked_like_the_tool_argument(tmp_path: Path, repo: Path) -> None:
    sub = repo / "apps" / "a+b c"
    sub.mkdir(parents=True)
    (sub / "design.config.json").write_text('{"marker": "sub"}', encoding="utf-8")
    srv = _server(repo)
    got = _resource(srv, "uxui://config?projectPath=apps/a%2Bb%20c")["result"]["contents"][0]
    assert got["uri"] == "uxui://config?projectPath=apps/a%2Bb%20c" and json.loads(got["text"]) == {"marker": "sub"}
    raw_plus = _resource(srv, "uxui://config?projectPath=apps/a+b%20c")["result"]["contents"][0]
    assert json.loads(raw_plus["text"]) == {"marker": "sub"}  # `+` is not a space (RFC 6570)
    outside = _resource(srv, f"uxui://config?projectPath={tmp_path}")
    assert outside["error"]["code"] == SERVER_ERROR and "[PATH_BOUNDARY_DENIED]" in outside["error"]["message"]
    for uri in ("uxui://config?x=1", "uxui://config?projectPath=a&projectPath=b", "uxui://config?projectPath="):
        assert _resource(srv, uri)["error"]["code"] == INVALID_PARAMS, uri
    assert "[UNKNOWN_RESOURCE]" in _resource(srv, "uxui://nope?projectPath=.")["error"]["message"]


def test_story_4_4_rules_follow_an_update_without_restart(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    r1, r2 = two_releases["r1"], two_releases["r2"]
    init_project(repo, **stack_inputs(repo), hosts=["claude"], profile="saas-erp-crm",
                 artifact_zip=Path(r1["consumerZip"]), trust_catalog=trusting(Path(r1["consumerZip"])), artifact_sha256=r1["consumerZipSha256"], apply=True)
    # Story 3.3 (AD-4): the server reads only Runtimes its Trust catalog holds (the CLI loads it in `cli/run.py`).
    srv = _server(repo, trust_catalog=trusting(Path(r1["consumerZip"]), Path(r2["consumerZip"])))
    first = _tool(srv, "uxui_rules", {})[1]
    assert (first["version"], first["runtimeTrust"]) == (r1["version"], "catalog")
    update_project(repo, artifact_zip=Path(r2["consumerZip"]), trust_catalog=trusting(Path(r2["consumerZip"])), artifact_sha256=r2["consumerZipSha256"],
                   target_version=r2["version"], apply=True)
    second = _tool(srv, "uxui_rules", {})[1]
    assert (second["version"], second["runtimeTrust"]) == (r2["version"], "catalog")


# Story 4.4 AC 3: the tools that need Runtime data (each reads it through `frameworkdata.open_runtime`).
RUNTIME_TOOLS = (("uxui_context", {}), ("uxui_rules", {}), ("uxui_skills_list", {}),
                 ("uxui_skill_read", {"skillName": "uxui-verify"}), ("uxui_verify", {"scope": "full"}), ("uxui_tokens", {}))


def _open_journal(repo: Path) -> None:
    journal = repo / ".uxui" / "transactions" / "active.json"
    journal.parent.mkdir(parents=True, exist_ok=True)  # `init` leaves the directory behind
    journal.write_text("{}", encoding="utf-8")


@pytest.mark.parametrize("locked", [False, True], ids=["cli-bundled", "local-dev"])
def test_story_4_4_runtime_tools_carry_runtime_trust(repo: Path, locked: bool) -> None:
    if locked:  # the CLI's own payload installed with a Lock and no catalog entry: `local-dev`
        init_project(repo, **stack_inputs(repo), hosts=["claude"], apply=True)
    srv = _server(repo)
    for name, args in RUNTIME_TOOLS:
        is_error, payload = _tool(srv, name, args)
        if name == "uxui_verify":  # the Envelope field of Story 3.3; a verdict may be FAIL on the sample repo
            assert "runtimeTrust" in payload, payload
            continue
        assert is_error is False, (name, payload)
        assert payload["runtimeTrust"] == ("local-dev" if locked else "cli-bundled"), name


@pytest.mark.parametrize("name,args", RUNTIME_TOOLS, ids=[n for n, _ in RUNTIME_TOOLS])
def test_story_4_4_open_journal_refuses_runtime_tools(repo: Path, name: str, args: dict[str, Any]) -> None:
    init_project(repo, **stack_inputs(repo), hosts=["claude"], apply=True)
    _open_journal(repo)
    is_error, payload = _tool(_server(repo), name, args)
    assert is_error is True and payload["reasonCode"] == "INCOMPLETE_TRANSACTION", payload


def test_story_4_4_status_and_doctor_report_an_open_journal(repo: Path) -> None:
    _open_journal(repo)
    srv = _server(repo)
    is_error, status = _tool(srv, "uxui_status", {})
    assert is_error is False and status["incompleteTransaction"] is True
    is_error, doctor = _tool(srv, "uxui_doctor", {})
    assert is_error is False and any(f["code"] == "INCOMPLETE_TRANSACTION" for f in doctor["findings"])


def _tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        h.update(p.relative_to(root).as_posix().encode("utf-8") + b"\0")
        if p.is_file() and not p.is_symlink():
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def test_story_4_4_calls_never_write_to_the_project(tmp_path: Path) -> None:
    repo_a = _make_sample_web_repo(tmp_path / "a")
    repo_b = Path(shutil.copytree(repo_a, tmp_path / "b" / "web-app"))
    init_project(repo_a, **stack_inputs(repo_a), hosts=["claude"], apply=True)
    hub = tmp_path / "hub"
    hub.mkdir()
    before = {r: _tree_hash(r) for r in (repo_a, repo_b)}
    for srv, targets in ((_server(repo_a), [None, "."]), (_server(hub, allow_external_paths=True), [str(repo_a), str(repo_b)])):
        for target in targets:
            extra = {} if target is None else {"projectPath": target}
            for name, args in EVERY_TOOL:  # a refused call (e.g. context of an uninitialized repo) is fine
                params = {"name": name, "arguments": {**args, **extra}}
                assert srv.handle_request({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": params})
            for uri in RESOURCE_URIS:
                assert "result" in _resource(srv, uri if target is None else f"{uri}?projectPath={target}")
    assert {r: _tree_hash(r) for r in (repo_a, repo_b)} == before
