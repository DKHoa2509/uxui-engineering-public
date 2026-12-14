"""Story 4.1b AC 2: the six MCP tools with a CLI command call the same function with the same request type.

Each pair runs once through `uxui_cli.main.main` and once through the MCP server, with the service replaced
by a recorder in both handler modules; the recorded requests must be equal (type and every field). Pairs come from
the request types: the CLI options and the MCP arguments name the same request fields.

Covers FR-13, FR-14; AD-17, AD-23.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import uxui_cli.main as cli_main
from tests.conftest import _make_sample_web_repo
from uxui_cli import mcp
from uxui_cli.cli import COMMAND_HANDLERS

# (tool, CLI argv after `--project <p>` is inserted, MCP arguments, service name)
PAIRS: list[tuple[str, list[str], dict[str, Any], str]] = [
    ("uxui_status", ["status"], {}, "run_status"),
    ("uxui_doctor", ["doctor"], {}, "run_doctor"),
    ("uxui_context", ["context"], {}, "run_context"),
    ("uxui_context", ["context", "--task", "accessibility form"], {"task": "accessibility form"}, "run_context"),
    ("uxui_context", ["context", "--full"], {"full": True}, "run_context"),  # Story 9.4
    ("uxui_rules", ["rules"], {}, "run_rules"),
    ("uxui_rules", ["rules", "--profile", "saas-erp-crm", "--task", "tokens", "--level", "MUST", "--id", "a11y-001"],
     {"profile": "saas-erp-crm", "task": "tokens", "level": "MUST", "ruleId": "a11y-001"}, "run_rules"),
    ("uxui_skills_list", ["skills", "list"], {}, "run_skills_list"),
    ("uxui_verify", ["verify"], {}, "run_verify_request"),
    ("uxui_verify", ["verify", "--scope", "changed", "--release", "--package"],
     {"scope": "changed", "release": True, "packageMode": True}, "run_verify_request"),
]
# What each recorder returns: enough for `cli` to print and exit, and for the MCP tool to shape its payload.
CANNED: dict[str, Any] = {
    "run_doctor": {"status": "HEALTHY"},
    "run_skills_list": {"runtimeRoot": "", "runtimeTrust": None, "count": 0, "skills": []},
    "run_verify_request": ({"status": "PASS"}, 0),
}
CLI_PAIRS = {"uxui_status": "status", "uxui_doctor": "doctor", "uxui_context": "context", "uxui_rules": "rules",
             "uxui_skills_list": "skills list", "uxui_verify": "verify"}


def _recorder(service: str, seen: list[Any]) -> Any:
    def record(req: Any, **_wiring: Any) -> Any:
        seen.append(req)
        return CANNED.get(service, {"recorded": True})
    return record


@pytest.mark.parametrize(("tool", "argv", "args", "service"), PAIRS,
                         ids=[f"{t}-{'args' if a else 'defaults'}" for t, _, a, _ in PAIRS])
def test_story_4_1b_tool_and_cli_command_build_the_same_request_for_the_same_service(
    tool: str, argv: list[str], args: dict[str, Any], service: str, tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    # Tests import only the `mcp` barrel (AD-1); the handler's namespace is where it looks the service up.
    mcp_ns = mcp.TOOL_HANDLERS[tool].__globals__
    # Since the `cli` split the command handler's module is where `cli` looks the service up.
    cli_ns = COMMAND_HANDLERS[CLI_PAIRS[tool]].__globals__
    assert cli_ns[service] is mcp_ns[service], "cli and mcp must import one function"
    repo = _make_sample_web_repo(tmp_path).resolve()
    srv = mcp.UxuiMcpServer(repo)
    assert srv.default_root == repo

    cli_seen: list[Any] = []
    mcp_seen: list[Any] = []
    monkeypatch.setitem(cli_ns, service, _recorder(service, cli_seen))
    monkeypatch.setitem(mcp_ns, service, _recorder(service, mcp_seen))

    cli_main.main([*argv, "--project", str(repo), "--json"])
    capsys.readouterr()
    srv._call_tool(tool, args)

    assert len(cli_seen) == len(mcp_seen) == 1
    assert type(cli_seen[0]) is type(mcp_seen[0])
    assert cli_seen[0] == mcp_seen[0]


def test_story_4_1b_every_tool_with_a_cli_command_is_covered() -> None:
    assert {t for t, *_ in PAIRS} == set(CLI_PAIRS)
    assert set(mcp.TOOL_HANDLERS) - set(CLI_PAIRS) == {"uxui_skill_read", "uxui_tokens"}


def test_story_4_1b_cli_declares_no_default_for_verify_and_skills_list() -> None:
    import argparse
    import dataclasses

    from uxui_cli.hosts import SkillsListRequest
    from uxui_cli.verify import VERIFY_SCOPES, VerifyRequest

    sub = next(a for a in cli_main.build_parser()._actions if isinstance(a, argparse._SubParsersAction))
    skills = next(a for a in sub.choices["skills"]._actions if isinstance(a, argparse._SubParsersAction))
    for parser, cls in ((sub.choices["verify"], VerifyRequest), (skills.choices["list"], SkillsListRequest)):
        names = {f.name for f in dataclasses.fields(cls)}
        for action in parser._actions:
            if action.dest in ("json", "format", "help", "verbose"):  # output flags, not request fields (3.4a, 3.7)
                continue
            assert action.dest in names, action.dest
            assert action.default is argparse.SUPPRESS, (action.dest, action.default)
    assert tuple(sub.choices["verify"]._option_string_actions["--scope"].choices) == VERIFY_SCOPES
