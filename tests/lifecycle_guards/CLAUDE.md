# tests/lifecycle_guards — write commands refuse files the Framework does not own

Story 2.4 (FR-1, FR-9; AD-5, AD-6, AD-8; audit LC-01, LC-06, LC-14). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `consumer.py` | Fake Release artifacts (`build_release`, with or without Skill `uxui-new`), one wrapper per write command (`init`, `install`, `update`, `rollback`, `uninstall`) over `tests.ledger.cli.run_cli`, `tree_state` (hash of every file and directory: "nothing written" checks), `refused` (exit 4 + Reason code); Story 2.6a: `path_stats` (mtime, size, inode, hash), `outside_transactions`. |
| `archives.py` | Story 2.11 (LC-08, LC-12, LC-14, LC-16): Release artifacts written from bytes (`build_zip`, `with_extra`): unsafe member names, NFC/NFD twins, file/directory conflicts, files the `MANIFEST.json` leaves out. Used by `tests/test_lifecycle_artifact_intake.py`. |

Tests using it: `tests/test_lifecycle_unmanaged_guards.py` (`UNMANAGED_COLLISION` for the four
projecting commands, untracked Managed block), `tests/test_lifecycle_block_guards.py`
(`AMBIGUOUS_MANAGED_BLOCK`, `NON_UTF8_FILE`, enum entries). The `baseline-cli` tests of LC-01 and LC-06
live in `tests/test_lifecycle_unmanaged_baseline.py` and import only `tests.ledger` (they run on a1e18fb).
Story 2.5 (FR-2; LC-02): `tests/test_lifecycle_modified_guards.py` (`MODIFIED_MANAGED_FILE` for `init`, `update`,
`rollback`, apply and dry-run; a drifted entry of another source is left alone); its `baseline-cli` test is
`tests/test_lifecycle_modified_baseline.py`.

Story 2.6a (FR-3, FR-5; LC-03): `tests/test_lifecycle_replan.py` (no write before the lock, `STALE_PLAN`, live vs
dead Journal, dry-run warning), `tests/test_lifecycle_concurrent_updates.py` (20 racing rounds); its `baseline-cli`
test is `tests/test_lifecycle_stale_plan_baseline.py` (Linux only). Lock holding and the fd signal: `tests/ledger/lock_wait.py`.

Story 2.6b (FR-3; LC-03): `tests/test_lifecycle_postconditions.py` (`POSTCONDITION_FAILED` by fault injection in-process
through `uxui_cli.main.main` with a patched `shutil.copytree` / `Path.write_bytes`; `BACKUP_INTEGRITY_FAILED` for
`rollback` apply and dry-run). Its LC-03 tests are `fixTests` of the ledger entry.

## Rules

- No `uxui_cli` import here; the CLI runs as a child process.
- Every refusal test compares `tree_state` of the whole Consumer repo before and after the command.
- Scratch data lives under pytest `tmp_path`.
