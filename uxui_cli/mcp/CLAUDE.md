# uxui_cli/mcp — optional read-only stdio MCP server

Stories 4.1b, 4.2, 4.3, 4.4 (FR-13, FR-14; AD-1, AD-17, AD-23). Replaces the flat alpha.1 `uxui_cli/mcp_server.py` (deleted).
A thin transport: every tool calls a domain service; no business logic, no parameter default here.

## Imports (AD-1)

- May import only these barrels: `verify`, `context`, `hosts`,
  `tokens`, `lifecycle.inspect` (child barrel, read-only), `frameworkdata`, `kernel`.
  Never `release`, `config`, `rules`, `cli`, the `lifecycle` barrel, `tools/`.
- `find_repo_root`, `safe_inside`, `read_text` come from `kernel`, never from `context`.
- Only `cli` imports `mcp`, through this barrel, to start `uxui mcp serve`. Verify gói (`release`) is passed
  in by `cli` as `package_verify`.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel: `UxuiMcpServer`, the published specs, the version table, `TOOL_HANDLERS`. |
| `server.py` | `UxuiMcpServer`: project root per call (relative to `--project`; `boundary_root` = `--project` resolved, checked for the path asked and for the repo root found from it; `PATH_BOUNDARY_DENIED`, `MISSING_PATH`), JSON-RPC method table, error mapping (`CALL_ARGUMENT_CODES` → `isError`), `initialize`-first lifecycle. |
| `startup.py` | Story 8.6 (AD-2): `refuse_inside_project`: a CLI whose real path lies inside the project or its git root serves nothing (`CLI_NOT_RESOLVABLE` on stderr, exit 3, empty stdout). |
| `jsonrpc.py` | Error codes, `error_response`, `parse_message`: frame check (-32600) and request vs notification. |
| `stdio.py` | `serve_lines`: bytes read in chunks of at most `--max-line-bytes` + 1 (default `MAX_LINE_BYTES` 4 MiB), -32700/-32600 per bad line, diagnostics on stderr, stdout only JSON-RPC; `tool_text` (whole JSON, never cut since Story 4.4). |
| `versions.py` | `PROTOCOL_VERSIONS` (only `2024-11-05`), `negotiate_version` for `initialize`. |
| `tool_specs.py` | `TOOLS_SPEC` (`tools/list`, alpha.1 texts): `TOOL_REQUESTS` (tool → request type); `input_schema` builds each schema from the request type (Story 4.3); `readOnlyHint` on every tool. |
| `arguments.py` | `argument_errors` (`jsonschema` Draft 2020-12 against the published schema), `invalid_arguments_result` (`INVALID_ARGUMENTS`, Story 4.3), `refused_call_result` (Story 4.4). |
| `tools.py` | `tools/call`: one handler per tool → typed request (`tool_request`) → domain service. |
| `resources.py` | `RESOURCES_SPEC`, `parse_resource_uri` (`?projectPath=`, Story 4.4), `read_resource` (Rulebook, Rule index, Skill catalog, project config). |
| `prompts.py` | `PROMPTS_SPEC`, `prompt_result` (each prompt wraps the Skill of the same name). |

## Tool → service (AD-17, AD-23)

| Tool | Service (barrel) | Request | CLI command |
|---|---|---|---|
| `uxui_status` | `run_status` (`context`) | `StatusRequest` | `uxui status` |
| `uxui_doctor` | `run_doctor` (`context`) | `DoctorRequest` | `uxui doctor` |
| `uxui_context` | `run_context` (`context`) | `ContextRequest` | `uxui context` |
| `uxui_rules` | `run_rules` (`context`) | `RulesRequest` | `uxui rules` |
| `uxui_skills_list` | `run_skills_list` (`hosts`) | `SkillsListRequest` | `uxui skills list` |
| `uxui_verify` | `run_verify_request` (`verify`) | `VerifyRequest` | `uxui verify` |
| `uxui_skill_read` | `run_skill_read` (`hosts`) | `SkillReadRequest` | none |
| `uxui_tokens` | `run_tokens` (`tokens`) | `TokensRequest` | none |

- Argument names, accepted values, defaults and which fields are published come from the request types
  (`kernel.request_arg`: `mcp_name` alias `projectPath`, `choices`, `required`, `cli_only`, `internal`); `mcp`
  declares none. `project` always takes the root the server resolved. `strictPin` (`internal`) and `configRel`
  (`cli_only`) are not published, so MCP uses the request defaults.
- `uxui_verify` returns the summary unless `part` names a list (with `page`) or `full` (`verify.envelope_part`, alpha.13).
- `uxui_skills_list` drops `runtimeRoot` of the service result (alpha.1 MCP payload); `uxui_verify` is
  `isError` when the exit code is neither PASS nor FAIL; an invalid `skillName` is an `isError` result.

## Rules

- Strictly read-only: no project write, no network, no shell. Stdout carries only JSON-RPC messages.
- Story 4.1b kept alpha.1 responses (recorded session: `tests/test_mcp_replay_public.py`). Behaviour changed on purpose:
  `uxui_context` stops with `[PIN_MISMATCH]`/`[API_INCOMPATIBLE]` like `uxui context` (alpha.1 MCP listed
  the mismatch under `gaps`); skills are read from `vendor/rulebook` when it has `skills/` (the CLI rule).
- Story 4.2 (MV-03, MV-04, MV-18): no line stops the server. Bad frame (not an object, batch array, `jsonrpc` ≠
  `"2.0"`, `method` not a string, `id` null/bool/object) → -32600, `id` echoed only when valid; non-JSON → -32700;
  a line over the limit → -32600 with `id` null, skipped unread. A message without `id` is never answered. Before
  `initialize` is answered only `initialize` and `ping` run; others get -32600. The limit is a start-up flag, never
  a `design.config.json` key (`mcp` never imports `config`). Review H-4: nesting past the decoder's stack, `NaN`/`Infinity`
  and integers over the digit limit are -32700; a string `id` with a lone surrogate is -32600 (`id` null); a reply
  that is not UTF-8-encodable is written with `\uXXXX` escapes (`stdio.encode_message`).
- Story 4.3 (MV-05): arguments are validated against the published schema before the project root is resolved
  or any service runs; a violation is an `isError` result with `INVALID_ARGUMENTS` and one `{path, message}` per
  bad argument (JSON Pointer; an unknown argument is named). Protocol errors -32602: unknown tool, `tools/call`
  without a string `name`, non-object `params` of `tools/call`/`resources/read`/`prompts/get`, unknown prompt.
  `initialize` keeps its alpha.1 answer to non-object `params`.
- Story 4.4 (MV-08, MV-16, MV-17): a relative `projectPath` is joined to `--project`, then resolved
  (`..`, symlinks) and boundary checked; the process cwd never counts. Resources take `?projectPath=` (percent-decoded,
  `+` kept; any other or repeated parameter -32602) through the same check; a refused resource stays -32000. A tool
  call refused with `PATH_BOUNDARY_DENIED`, `MISSING_PATH` or `INVALID_ARGUMENTS` (bad Rule cursor) is an `isError`
  result with the CLI error fields. Tool text is never cut; `uxui_rules` pages come from the `context` service.
  Every Runtime tool result carries `runtimeTrust` from its service (`uxui_skills_list` keeps it in
  `SKILLS_LIST_MCP_FIELDS`). An open Journal makes `open_runtime` raise `INCOMPLETE_TRANSACTION`; `_tools_call` turns
  it (`RUNTIME_REFUSED_CODES`) into an `isError` result. `PIN_MISMATCH` of `uxui_context` and every refusal inside
  `prompts/get` stay -32000.
- Audit 2026-12-22 items 60, 61: `find_repo_root` may not climb above `--project` either (default project included);
  `uxui://config` goes through `kernel.project_file`.
- Story 3.3: the server holds the Trust catalog `cli` passes (`trust_catalog`, never loaded here) and hands it to
  every service; tools and resources read Runtime data only through `frameworkdata.open_runtime`, so an open
  Journal is `INCOMPLETE_TRANSACTION` and `uxui_verify` results carry `runtimeTrust`.
- Story 9.2 (FR-26): `TASK_HINT_NO_MATCH` (from the `context` barrel) is in `CALL_ARGUMENT_CODES`: `uxui_context` /
  `uxui_rules` with a Task hint matching no keyword give an `isError` result equal to the CLI error Envelope,
  `suggestions` included (`refused_call_result` adds the error's `fields`).
- Story 9.4 (FR-27): `uxui_context` takes `full` (`ContextRequest.full`, default false): by default each Rule entry is
  ID, level, title and shared text sits once in `rulesCommon`; one Rule in full is `uxui_rules` `ruleId`.
- Known alpha.1 gap kept, fixed later: one protocol version (Story 11.1).
- Files ≤ 300 lines; this file ≤ 150 lines.

Tests: `tests/test_mcp_package.py`, `tests/test_mcp_cli_parity.py`, `tests/test_mcp_replay_public.py`,
`tests/test_v4_mcp.py`, `tests/test_mcp_jsonrpc_baseline.py` (baseline-cli), `tests/test_mcp_jsonrpc_lines.py`,
`tests/test_mcp_arguments_baseline.py` (baseline-cli), `tests/test_mcp_arguments.py`, `tests/test_mcp_schema_parity.py`,
`tests/test_mcp_project_baseline.py` (baseline-cli), `tests/test_mcp_project_scope.py`, `tests/test_mcp_project_boundary.py`, `tests/test_task_hint_no_match.py`.
`tests/test_fnd001_token_bridge_text.py` (Story 7.1b: `initialize` `instructions` say `NO_NEW_ISSUES` / `PARTIAL` are not `PASS` and a Token bridge never gets `PASS`).
