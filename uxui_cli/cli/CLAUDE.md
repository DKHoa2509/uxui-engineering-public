# uxui_cli/cli — the `uxui` command line

AD-1 node `cli`, the composition root. Split out of the flat `uxui_cli/main.py` (pure move;
`tests/test_cli_split_parity.py`). `uxui_cli/main.py` stays the thin entry: the console script
`uxui = uxui_cli.main:main`, the ledger CLI prelude (`from uxui_cli.main import main`) and
`python -m uxui_cli.main` keep working.

## Imports (AD-1)

- May import the barrels of `lifecycle` (and its child barrel `lifecycle.inspect`), `verify`, `context`,
  `release`, `hosts`, `tokens`, `mcp` (only to start `uxui mcp serve`), plus `frameworkdata`, `kernel`.
- Wiring lives here: Verify gói (`release.run_package_verify`) is passed into `verify` and `mcp` as
  `package_verify`; neither imports `release`.
- Nobody imports `cli` except `uxui_cli/main.py` and tests (through this barrel only).

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel: `main`, `build_parser`, `COMMAND_HANDLERS`, `command_key`, `emit`. |
| `run.py` | `main(argv, *, trust_catalog=None)`: loads the bundled Trust catalog when none is given (Story 2.10b; tests pass an extended one) and hands it to handlers as `args.trust_catalog`; parse (`SystemExit` → its code), dispatch by `command_key`, map `UxuiError` / any other exception (`INTERNAL_ERROR`, exit 5). A usage error with `--json` / `--format` prints an Envelope (`UsageExit`); output is UTF-8 whatever the console; `PROJECT_MUST_EXIST` commands refuse a missing `--project`. |
| `parser.py` | `build_parser`: every command and flag. Service parameters default to `argparse.SUPPRESS` (AD-23): the request type holds the default. |
| `output.py` | Story 3.7: `OUTPUT_FORMATS`, `emit_sarif` (`verify --format sarif`: the SARIF log of the Envelope, errors included). `emit` (Envelope on stdout), `emit_uxui_error`, `emit_internal_error` (diagnostic on stderr; traceback with `--verbose`, Story 3.4a). |
| `commands/__init__.py` | `COMMAND_HANDLERS` (`"init"`, …, `"skills list"`, `"release build"`, `"mcp serve"` → handler), `command_key`. |
| `commands/lifecycle.py` | `init`, `install`, `check-update`, `update`, `rollback`, `repair`, `uninstall`. Story 5.3: `init`/`install` pass `context.detect_stack` and `context.seed_config` of it to `init_project`, nothing else. |
| `commands/context.py` | `status`, `doctor`, `context`, `rules`, `skills list`: typed request → service. |
| `commands/verify.py` | `verify`: `VerifyRequest` → `run_verify_request`; `--format sarif` prints SARIF, same exit code (Story 3.7); alpha.13: `--format summary` / `--part` print `verify.envelope_part`; without `--json` and `--format`, `output.emit_review` writes the non-empty `consistencySignals` to stderr. |
| `commands/release.py` | `release build`. |
| `commands/tokens.py` | Story 6.8 `tokens export`: `lifecycle.export_out_rel` first (`PATH_BOUNDARY_DENIED`, exit 2), `open_runtime`, render bound to `tokens.export_files`, `lifecycle.tokens_export_project`. |
| `commands/baseline.py` | Story 7.4 `baseline`: `open_runtime`, `verify.project_baseline` (one full run, rendered), `lifecycle.baseline_project` (AD-6); dry-run unless `--apply`; Story 7.5a: shrinks a Baseline on disk, `--rewrite` records again. |
| `commands/mcp.py` | `mcp serve`. |

## Rules

- A handler takes `(args, as_json)`, prints one Envelope through `emit` and returns the exit code from
  `kernel.exit_code` (or the service's). No business logic, no parameter default for a service field.
- A new command: flags in `parser.py`, handler in the domain module, entry in `COMMAND_HANDLERS`.
- Story 2.12 (AD-9): `init`/`install --agents` and `init`/`update --channel` default to None (not given); the planner
  refuses them with `CONFIG_IS_SOURCE` once `design.config.json` exists, so no default value may stand in for them.
- Tests that replace a service patch the handler's namespace (`COMMAND_HANDLERS[key].__globals__`), the
  way MCP tests patch `mcp.TOOL_HANDLERS`.
- Files ≤ 300 lines; this file ≤ 150 lines.

Tests: `tests/test_cli_split_parity.py`, `tests/test_mcp_cli_parity.py`, `tests/test_context_package.py`,
`tests/test_architecture_imports.py`, `tests/test_v4_cli.py`.
