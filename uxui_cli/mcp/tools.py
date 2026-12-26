"""`tools/call`: each tool builds its domain's typed request from the arguments and calls the service (AD-17, AD-23).

Story 4.1b. A tool with a CLI command calls the function that command calls, with the same request type:
`uxui_status`/`status`, `uxui_doctor`/`doctor`, `uxui_context`/`context`, `uxui_rules`/`rules` (`context`),
`uxui_skills_list`/`skills list` (`hosts`), `uxui_verify`/`verify` (`verify`). `uxui_skill_read` (`hosts`)
and `uxui_tokens` (`tokens`) have no CLI command. No default is declared here: an argument left out keeps
the request type's default.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any, TypeVar

from ..frameworkdata import RUNTIME_TRUST_FIELD, TrustCatalog
from ..context import ContextRequest, DoctorRequest, RulesRequest, StatusRequest, run_context, run_doctor, run_rules, run_status
from ..hosts import InvalidSkillName, SkillReadRequest, SkillsListRequest, run_skill_read, run_skills_list
from ..kernel import Status, exit_code, is_mcp_arg, mcp_arg_name
from ..tokens import TokensRequest, run_tokens
from ..verify import SUMMARY_PART, PackageVerify, VerifyRequest, envelope_part, run_verify_request

PROJECT_FIELD = "project"  # request field that takes the project root the server resolved
# `uxui skills list` prints `runtimeRoot` too; alpha.1 `uxui_skills_list` returned only these.
SKILLS_LIST_MCP_FIELDS = ("count", "skills", RUNTIME_TRUST_FIELD)  # Story 4.4: plus the Runtime's trust

R = TypeVar("R")
ToolResult = tuple[dict[str, Any], bool]  # (payload, isError)


@dataclass(frozen=True)
class ToolCall:
    root: Path  # project root the server resolved for this call (boundary checked)
    args: dict[str, Any]
    package_verify: PackageVerify | None  # Verify gói wiring from `cli` (AD-1: `mcp` never imports `release`)
    trust_catalog: TrustCatalog | None  # Story 3.3 (AD-4): from the console entry point, through the server


def tool_request(cls: type[R], call: ToolCall) -> R:
    """`cls` from the call's arguments (already checked against the tool's schema, `arguments.py`); an argument
    left out keeps the request type's default; the project is always the root the server resolved."""
    values: dict[str, Any] = {}
    for f in fields(cls):
        if f.name == PROJECT_FIELD:
            values[f.name] = call.root
        elif is_mcp_arg(f) and mcp_arg_name(f) in call.args:
            values[f.name] = call.args[mcp_arg_name(f)]
    return cls(**values)


def _status(call: ToolCall) -> ToolResult:
    return run_status(tool_request(StatusRequest, call)), False


def _doctor(call: ToolCall) -> ToolResult:
    return run_doctor(tool_request(DoctorRequest, call)), False


def _context(call: ToolCall) -> ToolResult:
    return run_context(tool_request(ContextRequest, call), trust_catalog=call.trust_catalog), False


def _rules(call: ToolCall) -> ToolResult:
    return run_rules(tool_request(RulesRequest, call), trust_catalog=call.trust_catalog), False


def _skills_list(call: ToolCall) -> ToolResult:
    res = run_skills_list(tool_request(SkillsListRequest, call), trust_catalog=call.trust_catalog)
    return {k: res[k] for k in SKILLS_LIST_MCP_FIELDS}, False


def _skill_read(call: ToolCall) -> ToolResult:
    try:
        return run_skill_read(tool_request(SkillReadRequest, call), trust_catalog=call.trust_catalog), False
    except InvalidSkillName as e:  # alpha.1: a tool result with isError, not a protocol error
        return {"error": str(e)}, True


def _verify(call: ToolCall) -> ToolResult:
    req = tool_request(VerifyRequest, call)
    res, code = run_verify_request(req, package_verify=call.package_verify, trust_catalog=call.trust_catalog)
    res = envelope_part(res, req.part or SUMMARY_PART, req.page)  # alpha.13: the whole Envelope can be some MB
    # A finished run (PASS or FAIL) is a result; any other exit code marks the result as an error (alpha.1).
    return res, code not in (exit_code(Status.PASS), exit_code(Status.FAIL))


def _tokens(call: ToolCall) -> ToolResult:
    return run_tokens(tool_request(TokensRequest, call), trust_catalog=call.trust_catalog), False


TOOL_HANDLERS: dict[str, Callable[[ToolCall], ToolResult]] = {
    "uxui_status": _status,
    "uxui_doctor": _doctor,
    "uxui_context": _context,
    "uxui_rules": _rules,
    "uxui_skills_list": _skills_list,
    "uxui_skill_read": _skill_read,
    "uxui_verify": _verify,
    "uxui_tokens": _tokens,
}


def call_tool(name: str, call: ToolCall) -> ToolResult:
    """Run tool `name`; the server has checked that it exists and that its arguments match its schema."""
    return TOOL_HANDLERS[name](call)
