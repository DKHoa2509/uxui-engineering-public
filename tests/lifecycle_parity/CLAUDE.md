# tests/lifecycle_parity — lifecycle command script and package source view

Story 2.1a (FR-3, FR-4, FR-7; AD-1, AD-20, AD-22). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `scenario.py` | The fixed command `script` (`init`, `install`, `update`, `rollback`, `uninstall`, `status`, `doctor`, `context`; success, refusal and tampered-Runtime paths), `run_script` (one record per step: exit code, `--json` Envelope, SHA-256 of every Consumer repo file), `alpha1_format` (a Lock or Ownership manifest in its alpha.1 form). |
| `source.py` | Story 2.1c: `lifecycle_files`, `lifecycle_text`, `lifecycle_module` (top-level statements of every file of `uxui_cli/lifecycle/` as one AST), `imported_from_barrel`. Structural checks written for the flat `lifecycle.py` (Stories 1.6b, 2.1a, 2.1b) read the whole package through it. |

Tests using it: `tests/test_lifecycle_move_parity.py`, `tests/test_lifecycle_package.py`, `tests/test_hosts_config_move.py`,
`tests/test_lifecycle_format_upgrade_synthetic.py`, `tests/test_alpha1_install_synthetic.py`.

## Rules

- Commands run through `tests.ledger.cli.run_cli` with the Release ZIPs of `two_releases`.
- Normalized, because they differ between two runs of the same code: time fields, Transaction IDs, `commitSha`, the
  time/random part of Backup slot names, and the fixture's absolute root. Format changes made on purpose are recorded in
  their alpha.1 form: Lock and Ownership manifest (Story 2.3), Backup slot `meta.json` without `schemaVersion` (Story 2.9).
- Story 2.12 (config never written after init, Hosts and Channel from the config): reruns take no `--agents`.
- Scratch data lives under pytest `tmp_path`.
