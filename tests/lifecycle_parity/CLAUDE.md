# tests/lifecycle_parity — lifecycle commands before and after a code move

Story 2.1a (FR-3, FR-4, FR-7; AD-1, AD-20, AD-22). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `scenario.py` | `PRE_MOVE_COMMIT` (last commit before Story 2.1a), `pre_move_code_root` (clone checked out there, with this checkout's `_data` payload), the fixed command `script` (`init`, `install`, `update`, `rollback`, `uninstall`, `status`, `doctor`, `context`; success, refusal and tampered-Runtime paths), `run_script` (one record per step: exit code, `--json` Envelope, SHA-256 of every Consumer repo file), `alpha1_view` (Envelope cut to the pre-move side's fields). |

| `source.py` | Story 2.1c: `lifecycle_files`, `lifecycle_text`, `lifecycle_module` (top-level statements of every file of `uxui_cli/lifecycle/` as one AST), `imported_from_barrel`. Structural checks written for the flat `lifecycle.py` (Stories 1.6b, 2.1a, 2.1b) read the whole package through it. |

Tests using it: `tests/test_lifecycle_move_parity.py`, `tests/test_lifecycle_package.py` (Story 2.1c), `tests/test_hosts_config_move.py`.

## Rules

- Both sides run through `tests.ledger.cli.run_cli` on fresh copies of the same fixture with the same
  Release ZIPs (`two_releases`) and the same payload bytes; only the CLI code differs.
- Normalized, because they differ between two runs of the same code: time fields, Transaction IDs,
  `commitSha` (the sides run from different commits; `test_story_2_1a_lock_commit_sha_is_head_of_the_cli_checkout`
  checks it), the time/random part of Backup slot names, and the fixture's absolute root. Nothing else. Format changes made on
  purpose are compared in their alpha.1 form: Lock and Ownership manifest (Story 2.3), Backup slot `meta.json`
  without `schemaVersion` (Story 2.9).
- Envelopes may only add fields (AD-5): `alpha1_view` keeps the fields of the pre-move side, which must all be
  present in the same order; added fields (Story 2.2 follow-up `planOperations`) are dropped there and tested
  in their own tests (`tests/test_lifecycle_plan_operations.py`).
- Pure code moves (Stories 2.1b, 2.1c) keep this test green unchanged. The first story that changes
  lifecycle behavior on purpose moves `PRE_MOVE_COMMIT` forward or retires the test, in its own change.
- Story 2.12 retired the before/after comparison of `script` in `tests/test_lifecycle_move_parity.py` (config
  never written after init, no ROLLBACK_CONFIG_CONFLICT, Hosts and Channel from the config); the script still
  runs on this checkout and its reruns take no `--agents`. `pre_move_code_root` stays for `test_hosts_config_move.py`.
- Needs git history containing `PRE_MOVE_COMMIT`: tests using it are `history_parity` (history gate, private checkout
  with full history); public CI runs one commit and deselects them.
- Scratch data lives under pytest `tmp_path`.
