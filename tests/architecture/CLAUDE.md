# tests/architecture — AD-1 import graph and kernel invariants

Story 1.2a (FR-17, FR-19; AD-1, AD-2, AD-5, AD-15). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `import_rules.py` | Tracked data: AD-1 spine edges, foundation (`kernel`, `frameworkdata`), child barrels (`lifecycle.inspect`), module alias table, temporary edge list with story IDs. |
| `imports.py` | AST collection of every import (also inside functions, and `importlib.import_module`/`__import__` string literals) in `uxui_cli/`, `tools/`, `tests/`; a flat name of a `tools/` script is an edge to `tools/` from any file; an import of a `uxui_cli` module with no file (deleted, e.g. `uxui_cli.verifier`, Story 3.1) fails; `edges_of_source` for synthetic input; pure checkers `check_edges`, `check_rules`, `shell_errors`. |
| `source_scan.py` | AST scans: `git` argv literals and process calls (`subprocess` aliases, `os.system`/`popen`/`exec*`/`spawn*`, asyncio), self-decided exit codes (`sys.exit`/`os._exit`/`exit` aliases, `raise SystemExit`), Reason code literals. |

Tests using them: `tests/test_architecture_imports.py`, `tests/test_kernel_reason_codes.py`,
`tests/test_kernel_invariants.py`.

## Rules

- A story that turns a flat module into a shell, or deletes one, edits `MODULE_ALIASES` in the same change.
- A spine-violating edge that a code move cannot remove yet goes into `TEMP_EDGES` with the story ID
  that removes it; the removing story deletes the entry (stale entries fail the test).
- `uxui_cli/main.py` is the thin `cli` entry (alias `cli`, not a shell: it keeps the `__main__` guard);
  the CLI code is the `uxui_cli/cli/` package (node `cli`, composition root; `cli → mcp` allowed). Tests
  import only the `uxui_cli.cli` barrel or `uxui_cli.main`, never `uxui_cli.cli.<module>`.
- `TEMP_EDGES` must be empty once `kernel.VERSION >= 4.0.0-alpha.2`. The alias table may stay
  until Story 10.4 splits `cli`.
- Never weaken a check to make code pass: fix the import, or add a temporary edge with its story.
