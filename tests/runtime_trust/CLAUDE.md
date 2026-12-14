# tests/runtime_trust — Consumer repos for the Runtime trust tests

Story 3.3 (FR-10; AD-4, AD-20, AD-21; audit MV-01) and Story 3.6 AC 5. Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `concurrent.py` | Story 3.8 (AD-21): in-process `uxui verify --json`, `LockReadHook` (acts before each read of the project's Lock through `Path.read_bytes`), `RuntimeState` (saved Runtime tree + Lock + config a writer puts back), tree digest (NFR-3). |
| `project.py` | Consumer repos installed through `tests.ledger.cli.run_cli` (`init` from the payload: `local-dev`; `install` of a `two_releases` bundle), `verify` / MCP `uxui_verify` calls, and the edits a PR can make: lower `FND-001`, regenerate `MANIFEST.json` and the Lock Pin, edit Lock and config. |

Tests using it: `tests/test_runtime_trust_cli.py`, `tests/test_runtime_trust_fields.py`, `tests/test_runtime_version_cli.py`, `tests/test_runtime_concurrent_read.py`, `tests/test_runtime_open_journal.py`.

## Rules

- The Trust catalog changes only through the runner's `trust_zips` / `--artifact`; never an environment variable.
- Files ≤ 300 lines.
