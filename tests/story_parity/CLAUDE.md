# tests/story_parity — recorded output shapes of the CLI and MCP server

Test infrastructure only. Each module asserts fields that a story added on purpose and drops them, so the rest can be
checked against a recorded shape. No other commit of the Framework is read.

## Files

| File | Concern |
|---|---|
| `cli_run.py` | `run_normalized(code, run_root, project, argv)`: one CLI run, JSON output with `runId`, `timestamp` and the absolute paths of the code root (`<CODE>`) and run directory (`<RUN>`) normalized. Used by `tests/test_frontend_architecture_parity.py`. |
| `mcp_session.py` | Story 4.1b AC 4: the recorded alpha.1 MCP `SESSION` (`CALLS`, `URIS`, `TOOLS_LIST_ID`, `VERIFY_CALL_ID`) and `replay(code, run_root, project)` through `uxui mcp serve`, normalized the same way. Used by `tests/test_mcp_replay_public.py`, `tests/test_frontend_architecture_parity.py`. |
| `stack_view.py` | Story 5.2 (FR-24, MV-11): asserts and drops the `detectedStack` fields and `appScopeProfiles` (`context`, `doctor`). |
| `precedence_view.py` | Story 5.5 (FR-54): asserts the 3-tier `policyPrecedence`, `projectRules == []`, floor-first `rules` (`mandatoryFloorRuleCount`), and drops the fields. |
| `doctor_view.py` | Story 5.8 (FR-24; E2E-03): asserts and drops the `ADAPTER_UNUSABLE` / `HOST_NOT_AVAILABLE` findings and their `repairPreview` lines; status from the remaining findings. |
| `task_hints.py` | Story 9.1 (FR-26): `check_hint_report`, `check_task_selection` (every Rule returned for a Task hint is selected by `rules.match_task_hint`, and at least one). |
| `verify_keys.py` | The verify Envelope keys and `uxui_verify` arguments later stories added on purpose (Envelope order). |
| `frontend_architecture.py`, `rules-before-alpha11.json` | The Rules, texts and counts added since public alpha.3, verified and projected back for `tests/test_frontend_architecture_parity.py` and `tests/test_verify_check_declarations.py`. |
| `versions.py` | `code_version(code_root)` (its `VERSION`), `mask_versions` (every SemVer / PEP 440 spelling of the given versions becomes `<FRAMEWORK_VERSION>`). |

## Rules

- A story that adds an Envelope field on purpose adds its assertion here; never drop a field unasserted.
- Scratch data lives under pytest `tmp_path` / `tmp_path_factory`.
