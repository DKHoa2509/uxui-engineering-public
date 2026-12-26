"""Story 4.1b: the `mcp` package on the shared domain services.

AC 1: package layout, AD-1 imports of `mcp`, `_list_skills_data` / `_tokens_summary` moved to `hosts` / `tokens`.
AC 2: each tool builds its domain's typed request and calls the service; the six tools with a CLI command call
the same function with the same request as the command (`tests/test_mcp_cli_parity.py`).
AC 3: a row added to the protocol version table is answered by `initialize` without touching tools or resources.
AC 4 (replay of an alpha.1 session) is `tests/test_mcp_replay_public.py`.

Covers FR-13, FR-14; AD-1, AD-17, AD-23.
"""
from __future__ import annotations

import ast
import dataclasses
import inspect
import textwrap
from pathlib import Path

import pytest

from tests.architecture import MODULE_ALIASES, collect_edges
from tests.conftest import _make_sample_web_repo
from uxui_cli import hosts, mcp, tokens
from uxui_cli.frameworkdata import bundled_runtime_dir, open_bundled_runtime

ROOT = Path(__file__).resolve().parents[1]
MCP_DIR = ROOT / "uxui_cli" / "mcp"
MAX_LINES = 300
MAX_CLAUDE_MD_LINES = 150
# AD-1: what `mcp` may import (besides its own modules).
MCP_MAY_IMPORT = frozenset(
    {f"uxui_cli/{p}/__init__.py" for p in ("context", "hosts", "tokens", "verify", "frameworkdata", "kernel")}
    | {"uxui_cli/lifecycle/inspect/__init__.py"}
)
MCP_MAY_NOT = ("release", "config", "rules", "cli", "lifecycle")
TOOLS = ("uxui_status", "uxui_doctor", "uxui_context", "uxui_rules", "uxui_skills_list", "uxui_skill_read",
         "uxui_verify", "uxui_tokens")
# Tool -> (domain barrel module, service, request type name).
TOOL_SERVICES = {
    "uxui_status": ("context", "run_status", "StatusRequest"),
    "uxui_doctor": ("context", "run_doctor", "DoctorRequest"),
    "uxui_context": ("context", "run_context", "ContextRequest"),
    "uxui_rules": ("context", "run_rules", "RulesRequest"),
    "uxui_skills_list": ("hosts", "run_skills_list", "SkillsListRequest"),
    "uxui_skill_read": ("hosts", "run_skill_read", "SkillReadRequest"),
    "uxui_verify": ("verify", "run_verify_request", "VerifyRequest"),
    "uxui_tokens": ("tokens", "run_tokens", "TokensRequest"),
}
FAKE_VERSION = "2099-01-01"


def _code_files() -> list[Path]:
    return sorted(p for p in MCP_DIR.rglob("*.py") if "__pycache__" not in p.parts)


def _imports(path: Path) -> list[ast.ImportFrom]:
    return [n for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, ast.ImportFrom)]


# --- AC 1: layout and imports ------------------------------------------------------------------------------

def test_story_4_1b_mcp_is_a_package_with_barrel_claude_md_and_small_files() -> None:
    assert not (ROOT / "uxui_cli/mcp_server.py").exists()
    assert "uxui_cli/mcp_server.py" not in MODULE_ALIASES
    assert (MCP_DIR / "__init__.py").is_file()
    assert len((MCP_DIR / "CLAUDE.md").read_text(encoding="utf-8").splitlines()) <= MAX_CLAUDE_MD_LINES
    for p in _code_files():
        assert len(p.read_text(encoding="utf-8").splitlines()) <= MAX_LINES, p.name
    for name in mcp.__all__:
        assert hasattr(mcp, name), name


def test_story_4_1b_mcp_imports_only_allowed_barrels() -> None:
    edges = [e for e in collect_edges(ROOT) if e.src.startswith("uxui_cli/mcp/")]
    assert edges, "the import scan must see the package"
    for e in edges:
        assert e.tgt.startswith("uxui_cli/mcp/") or e.tgt in MCP_MAY_IMPORT, f"{e.src}:{e.line} -> {e.module}"
        top = e.tgt.split("/")[1]
        if top in MCP_MAY_NOT:
            assert e.tgt == "uxui_cli/lifecycle/inspect/__init__.py", f"{e.src}:{e.line} -> {e.module}"


def test_story_4_1b_mcp_takes_repo_root_and_safe_paths_from_kernel() -> None:
    kernel_names = ("find_repo_root", "safe_inside", "read_text")
    for p in _code_files():
        for n in _imports(p):
            for a in n.names:
                if a.name in kernel_names:
                    assert n.module == "kernel" and n.level == 2, f"{p.name}: {a.name} from {n.module}"


def test_story_4_1b_skill_and_token_logic_moved_to_hosts_and_tokens(tmp_path: Path) -> None:
    for p in _code_files():
        src = p.read_text(encoding="utf-8")
        assert "_list_skills_data" not in src and "_tokens_summary" not in src, p.name
        tree = ast.parse(src)
        modules = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        consts = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        assert "yaml" not in modules, p.name  # Skill frontmatter parsing lives in `hosts`
        assert not consts & {"*/SKILL.md", "tokens/tokens.bundle.json", "tokens/modes.json"}, p.name
    assert "list_skills_data" in hosts.__all__ and "tokens_summary" in tokens.__all__
    repo = _make_sample_web_repo(tmp_path)
    listed = hosts.run_skills_list(hosts.SkillsListRequest(project=repo))
    assert listed["count"] == len(listed["skills"]) > 0 and listed["runtimeRoot"] == str(bundled_runtime_dir())
    read = hosts.run_skill_read(hosts.SkillReadRequest(project=repo, skill_name="uxui-audit"))
    assert read["skillName"] == "uxui-audit" and "uxui-audit" in read["content"]
    with pytest.raises(hosts.InvalidSkillName, match="Invalid skillName"):
        hosts.run_skill_read(hosts.SkillReadRequest(project=repo, skill_name="../../etc/passwd"))
    summary = tokens.run_tokens(tokens.TokensRequest(project=repo))
    assert summary == tokens.tokens_summary(open_bundled_runtime())
    assert summary["contrastPairCount"] > 0 and summary["bundleKeys"]


# --- AC 2: each tool calls its domain service with a typed request ------------------------------------------

def test_story_4_1b_every_tool_calls_its_domain_service_with_its_request_type() -> None:
    assert set(mcp.TOOL_HANDLERS) == set(TOOLS) == {t["name"] for t in mcp.TOOLS_SPEC}
    for tool, (domain, service, request) in TOOL_SERVICES.items():
        fn = mcp.TOOL_HANDLERS[tool]
        tree = ast.parse(textwrap.dedent(inspect.getsource(fn)))
        called = {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
        assert service in called, tool
        assert any(isinstance(n, ast.Name) and n.id == request for n in ast.walk(tree)), tool
        module = getattr(__import__(f"uxui_cli.{domain}", fromlist=[service]), service)
        assert fn.__globals__[service] is module, tool  # the handler's module holds the barrel's function


def test_story_4_1b_mcp_declares_no_default() -> None:
    for p in _code_files():
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            # No `args.get("x", default)`: a missing argument keeps the request type's default.
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get":
                target = ast.unparse(n.func.value)
                assert not (target.endswith("args") and len(n.args) > 1), f"{p.name}:{n.lineno} {ast.unparse(n)}"
        for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
            assert not any(isinstance(s, ast.AnnAssign) and s.value is not None for s in cls.body
                           if cls.name != "ProtocolVersion"), f"{p.name}: {cls.name} declares a default"
    from uxui_cli.verify import VerifyRequest

    props = next(t for t in mcp.TOOLS_SPEC if t["name"] == "uxui_verify")["inputSchema"]["properties"]
    req = VerifyRequest()
    assert (props["scope"]["default"], props["release"]["default"], props["packageMode"]["default"]) == \
        (req.scope, req.release, req.package_mode)


def test_story_4_1b_tool_arguments_map_to_request_fields_by_name() -> None:
    # Story 4.3: the names come from the request types (`kernel.mcp_arg_name`; `projectPath` is a declared alias).
    from uxui_cli.context import RulesRequest
    from uxui_cli.hosts import SkillReadRequest
    from uxui_cli.kernel import mcp_arg_name
    from uxui_cli.verify import VerifyRequest

    by_field = {f.name: mcp_arg_name(f) for cls in (RulesRequest, VerifyRequest, SkillReadRequest)
                for f in dataclasses.fields(cls)}
    assert [by_field[n] for n in ("project", "task", "rule_id", "package_mode", "skill_name")] == \
        ["projectPath", "task", "ruleId", "packageMode", "skillName"]


@pytest.mark.parametrize("tool", TOOLS)
def test_story_4_1b_tool_without_arguments_gets_the_request_defaults(tool: str, tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _make_sample_web_repo(tmp_path)
    _, service, request = TOOL_SERVICES[tool]
    seen: list[object] = []
    canned = ({}, 0) if service == "run_verify_request" else {"count": 0, "skills": [], "runtimeRoot": "", "runtimeTrust": None}
    # Tests import only the barrel (AD-1): replace the service in the namespace the handler reads at call time.
    monkeypatch.setitem(mcp.TOOL_HANDLERS[tool].__globals__, service, lambda req, **_kw: seen.append(req) or canned)
    srv = mcp.UxuiMcpServer(repo)
    # Story 4.3: `skillName` is required by the schema, so that tool gets only it.
    required = {"skillName": "uxui-audit"} if tool == "uxui_skill_read" else {}
    srv._call_tool(tool, required)
    cls = type(seen[0])
    assert cls.__name__ == request and dataclasses.is_dataclass(cls)
    assert seen == [cls(project=srv.default_root, **({"skill_name": "uxui-audit"} if required else {}))]


# --- AC 3: protocol version table ---------------------------------------------------------------------------

def _initialize(srv: mcp.UxuiMcpServer, version: str) -> dict:
    resp = srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                               "params": {"protocolVersion": version, "capabilities": {}}})
    assert resp is not None
    return resp


def test_story_4_1b_version_table_has_only_2024_11_05() -> None:
    assert [(r.version, r.via_initialize) for r in mcp.PROTOCOL_VERSIONS] == [("2024-11-05", True)]


def test_story_4_1b_initialize_answers_a_row_added_to_the_version_table(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path)
    srv = mcp.UxuiMcpServer(repo)
    assert _initialize(srv, FAKE_VERSION)["result"]["protocolVersion"] == "2024-11-05"  # alpha.1 answer
    # Story 4.2 (MV-18): requests other than initialize/ping need the handshake first.
    tools_before = srv.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    resources_before = srv.handle_request({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})

    # The barrel exports the table object itself; the handshake reads it at call time.
    table = mcp.PROTOCOL_VERSIONS
    table.insert(0, mcp.ProtocolVersion(FAKE_VERSION))
    try:
        _check_fake_row_served(srv, tools_before, resources_before)
    finally:
        table.remove(mcp.ProtocolVersion(FAKE_VERSION))
    assert [r.version for r in mcp.PROTOCOL_VERSIONS] == ["2024-11-05"]
    # Only the version module reads the table.
    for p in _code_files():
        if p.name not in ("versions.py", "__init__.py"):
            assert "PROTOCOL_VERSIONS" not in p.read_text(encoding="utf-8"), p.name


def _check_fake_row_served(srv: mcp.UxuiMcpServer, tools_before: object, resources_before: object) -> None:
    assert _initialize(srv, FAKE_VERSION)["result"]["protocolVersion"] == FAKE_VERSION
    assert _initialize(srv, "2024-11-05")["result"]["protocolVersion"] == "2024-11-05"
    assert _initialize(srv, "1999-01-01")["result"]["protocolVersion"] == FAKE_VERSION  # newest served
    assert srv.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}) == tools_before
    assert srv.handle_request({"jsonrpc": "2.0", "id": 3, "method": "resources/list"}) == resources_before


def test_story_4_1b_initialize_without_object_params_keeps_alpha1_answer(tmp_path: Path) -> None:
    srv = mcp.UxuiMcpServer(_make_sample_web_repo(tmp_path))
    resp = srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": "x"})
    assert resp is not None and resp["result"]["protocolVersion"] == "2024-11-05"
