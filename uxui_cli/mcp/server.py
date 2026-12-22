"""Optional read-only local MCP server: JSON-RPC 2.0 method routing (FR-13, FR-14; AD-17; Stories 4.1b, 4.2).

Security invariants (alpha.1):
- Strictly READ-ONLY: zero project file writes, zero network calls, zero arbitrary shell execution.
- Strict path containment: `--project` is the boundary of every `projectPath` and of the repo root found from it; Skill names validated against the allowlist (`hosts`).
- Stdout reserved exclusively for JSON-RPC 2.0 messages; diagnostics written only to stderr (`stdio`).

A thin transport: tools call the domain services (`tools`), the handshake reads the version table (`versions`).
Story 4.2 (MV-03, MV-04, MV-18): the frame is checked first (`jsonrpc`), notifications are never answered, and
until `initialize` has been answered every request except `initialize` and `ping` gets -32600.
Story 4.3 (MV-05): `params` of a method that reads them must be an object and `tools/call` must name a published
tool, else -32602; tool arguments are checked against the tool's schema before anything runs (`arguments`).
Story 4.4 (MV-16, MV-17): a relative `projectPath` is resolved against the server's `--project`, never the
process `cwd`; resources take `?projectPath=` with the same rules. A tool call whose project or arguments are
refused (`CALL_ARGUMENT_CODES`) is an `isError` tool result carrying the Reason code, no longer a -32000 error;
so is a tool whose Runtime read `frameworkdata.open_runtime` refuses for an open Journal (`RUNTIME_REFUSED_CODES`).
"""
from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, BinaryIO, TextIO

from ..context import TASK_HINT_NO_MATCH
from ..frameworkdata import INCOMPLETE_TRANSACTION, TrustCatalog
from ..kernel import PRODUCT_NAME, VERSION, UxuiError, find_repo_root
from ..verify import PackageVerify
from . import versions
from .arguments import INVALID_ARGUMENTS, argument_errors, invalid_arguments_result, refused_call_result
from .jsonrpc import (INTERNAL_ERROR, INVALID_PARAMS, INVALID_REQUEST, METHOD_NOT_FOUND, SERVER_ERROR, InvalidMessage,
                      error_response, parse_message)
from .prompts import PROMPTS_SPEC, prompt_result
from .resources import RESOURCES_SPEC, InvalidResourceQuery, parse_resource_uri, read_resource
from .startup import refuse_inside_project
from .stdio import MAX_LINE_BYTES, serve_lines, tool_text
from .tool_specs import TOOLS_SPEC
from .tools import TOOL_HANDLERS, ToolCall, call_tool

# Story 7.1b: the verify statuses an agent must not report as PASS.
INSTRUCTIONS = ("Read-only UXUI Engineering deterministic MCP server. Never fabricate PASS; always verify via uxui_verify. "
                "NO_NEW_ISSUES and PARTIAL are not PASS, and a repo that uses a Token bridge gets NO_NEW_ISSUES "
                "(TOKEN_BRIDGE_ACTIVE), never PASS.")
SKILL_READ_TOOL = "uxui_skill_read"  # prompts/get wraps the Skill of the prompt's name
INITIALIZE = "initialize"
PRE_INITIALIZE_METHODS = frozenset({INITIALIZE, "ping"})  # MCP 2024-11-05: only these before the handshake
# Methods that read fields of `params`: anything but an object there is -32602 (Story 4.3, MV-05). `initialize`
# keeps its alpha.1 answer to non-object params (the newest served version).
OBJECT_PARAMS_METHODS = frozenset({"tools/call", "resources/read", "prompts/get"})
# Story 4.4: Reason codes that refuse the arguments of one tool call (project outside the boundary or missing, a
# cursor of another query): an `isError` tool result the agent can correct, never a JSON-RPC error.
# Story 9.2 (FR-26): a Task hint of `uxui_context` / `uxui_rules` matching no keyword (`TASK_HINT_NO_MATCH`), with the
# same `suggestions` as the CLI error Envelope.
CALL_ARGUMENT_CODES = frozenset({"PATH_BOUNDARY_DENIED", "MISSING_PATH", INVALID_ARGUMENTS, TASK_HINT_NO_MATCH})
# Story 4.4 (AD-21): `frameworkdata.open_runtime` refuses every Runtime read while a Journal is open; a tool that needs
# Runtime data answers that as an `isError` tool result (status and doctor report the Journal instead). `PIN_MISMATCH`
# of `uxui_context` keeps its Story 4.1b -32000 error; `prompts/get` keeps -32000 for both.
RUNTIME_REFUSED_CODES = frozenset({INCOMPLETE_TRANSACTION})

ROOT_MARKERS = "design.config.json, .uxui/lock.json or .git"  # what `kernel.find_repo_root` looks for


class InvalidParams(Exception):
    """The request's `params` are wrong for its method: answered with -32602, never with a tool result.

    `prompts/get` naming no prompt of `PROMPTS_SPEC` (alpha.1), and since Story 4.3 a `tools/call` without a
    string `name` naming a published tool and any non-object `params` of `OBJECT_PARAMS_METHODS`.
    """


class UxuiMcpServer:
    def __init__(self, default_project_root: Path, *, allow_external_paths: bool = False, package_verify: PackageVerify | None = None,
                 trust_catalog: TrustCatalog | None = None):
        start = Path(default_project_root).resolve()
        # Audit 2026-12-22 item 60: `--project` itself is the boundary; the repo root found from it may lie above it.
        self.boundary_root, self.allow_external_paths = start.parent if start.is_file() else start, allow_external_paths
        self.default_root = find_repo_root(self.boundary_root)
        self.package_verify = package_verify  # Verify gói from `release`, injected by `cli` (AD-1: mcp never imports release)
        # Story 3.3 (AD-4): the Trust catalog the console entry point loaded; None trusts no catalog entry.
        self.trust_catalog = trust_catalog
        self.initialized = False  # one server serves one session: set once `initialize` has been answered

    def _resolve_target_root(self, project_path: str | None) -> Path:
        """Root of the project one call is about. Without `--allow-external-paths` neither `projectPath` nor the repo
        root found from it leaves `--project`, so no service (each looks for the repo root again) can climb out."""
        if not project_path:
            return self._inside_boundary(self.default_root, "--project")
        # MV-16: relative to `--project`, never the process cwd; `resolve` follows `..` and symlinks first.
        candidate = (self.boundary_root / project_path).resolve()
        if not self._allowed(candidate):
            raise UxuiError(f"Path outside allowed server project boundary: {project_path}", reason_code="PATH_BOUNDARY_DENIED")
        if not candidate.is_dir():
            raise UxuiError(f"Project directory does not exist: {project_path}", reason_code="MISSING_PATH")
        return self._inside_boundary(find_repo_root(candidate), project_path)

    def _allowed(self, path: Path) -> bool:
        return self.allow_external_paths or path.is_relative_to(self.boundary_root)

    def _inside_boundary(self, root: Path, asked: str) -> Path:
        if self._allowed(root):
            return root
        raise UxuiError(f"{asked} has no {ROOT_MARKERS} of its own and its repository root lies above the server's "
                        "--project directory, which is the boundary. Start the server with --project set to the "
                        "repository root, or pass projectPath of a repository inside --project",
                        reason_code="PATH_BOUNDARY_DENIED")

    def _run_tool(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        root = self._resolve_target_root(args.get("projectPath"))
        return call_tool(name, ToolCall(root=root, args=args, package_verify=self.package_verify, trust_catalog=self.trust_catalog))

    def _call_tool(self, name: str, args: Any) -> tuple[dict[str, Any], bool]:
        errors = argument_errors(name, args)
        if errors:  # MV-05: nothing is coerced or dropped, and no service runs
            return invalid_arguments_result(name, errors), True
        try:
            return self._run_tool(name, args)
        except UxuiError as e:
            if e.reason_code not in CALL_ARGUMENT_CODES:
                raise
            return refused_call_result(e), True

    def _initialize(self, params: Any) -> dict[str, Any]:
        return {
            "protocolVersion": versions.negotiate_version(params),
            "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
            "serverInfo": {"name": PRODUCT_NAME, "version": VERSION},
            "instructions": INSTRUCTIONS,
        }

    def _tools_call(self, params: Any) -> dict[str, Any]:
        name = params.get("name")
        if not isinstance(name, str):
            raise InvalidParams('tools/call needs "name": the name of a published tool')
        if name not in TOOL_HANDLERS:
            raise InvalidParams(f"Unknown tool: {name}")
        args = params.get("arguments")
        try:
            payload, is_err = self._call_tool(name, {} if args is None else args)  # left out = no arguments
        except UxuiError as e:
            if e.reason_code not in RUNTIME_REFUSED_CODES:
                raise
            payload, is_err = refused_call_result(e), True
        return {"content": [{"type": "text", "text": tool_text(payload)}], "isError": is_err}

    def _resources_read(self, params: Any) -> dict[str, Any]:
        uri = str(params.get("uri", ""))
        try:
            parsed = parse_resource_uri(uri)
        except InvalidResourceQuery as e:
            raise InvalidParams(str(e)) from None
        return {"contents": [read_resource(uri, parsed.base, self._resolve_target_root(parsed.project_path), self.trust_catalog)]}

    def _prompts_get(self, params: Any) -> dict[str, Any]:
        pname = str(params.get("name", ""))
        if pname not in PROMPTS_SPEC:
            raise InvalidParams(f"Unknown prompt: {pname}")
        skill_payload, _ = self._run_tool(SKILL_READ_TOOL, {"skillName": pname})  # a refusal is -32000, never an empty prompt
        return prompt_result(pname, params.get("arguments") or {}, skill_payload.get("content", ""))

    def _methods(self) -> dict[str, Callable[[Any], Any]]:
        return {
            INITIALIZE: self._initialize,
            "ping": lambda _params: {},
            "tools/list": lambda _params: {"tools": TOOLS_SPEC},
            "tools/call": self._tools_call,
            "resources/list": lambda _params: {"resources": RESOURCES_SPEC},
            "resources/read": self._resources_read,
            "prompts/list": lambda _params: {"prompts": list(PROMPTS_SPEC.values())},
            "prompts/get": self._prompts_get,
        }

    def handle_request(self, req: Any) -> dict[str, Any] | None:
        try:
            msg = parse_message(req)
        except InvalidMessage as e:
            return error_response(e.req_id, INVALID_REQUEST, str(e))
        if msg.is_notification:
            return None  # MV-04: never answered, whatever the method
        if not self.initialized and msg.method not in PRE_INITIALIZE_METHODS:
            return error_response(msg.req_id, INVALID_REQUEST, f"Server not initialized: send {INITIALIZE} first")
        handler = self._methods().get(msg.method)
        if handler is None:
            return error_response(msg.req_id, METHOD_NOT_FOUND, f"Method not found: {msg.method}")
        try:
            if msg.method in OBJECT_PARAMS_METHODS and not isinstance(msg.params, dict):
                raise InvalidParams(f"{msg.method} params must be an object")
            result = handler(msg.params)
        except InvalidParams as e:
            return error_response(msg.req_id, INVALID_PARAMS, str(e))
        except UxuiError as e:
            return error_response(msg.req_id, SERVER_ERROR, f"[{e.reason_code}] {e}")
        except Exception as e:
            return error_response(msg.req_id, INTERNAL_ERROR, f"Internal error: {type(e).__name__}: {e}")
        if msg.method == INITIALIZE:
            self.initialized = True
        return {"jsonrpc": "2.0", "id": msg.req_id, "result": result}

    def serve_stdio(self, stdin: BinaryIO | None = None, stdout: TextIO | None = None, *,
                    max_line_bytes: int = MAX_LINE_BYTES, stderr: TextIO | None = None) -> int:
        """Serve one session; `stdin` is read as bytes (default `sys.stdin.buffer`) so a line is read bounded.

        Story 8.6 (AD-2): a CLI inside the project or its git root serves nothing (`CLI_NOT_RESOLVABLE`, exit 3)."""
        refused = refuse_inside_project(self.default_root, stderr if stderr is not None else sys.stderr)
        if refused is not None:
            return refused
        return serve_lines(self.handle_request, stdin if stdin is not None else sys.stdin.buffer,
                           stdout if stdout is not None else sys.stdout, max_line_bytes=max_line_bytes, stderr=stderr)
