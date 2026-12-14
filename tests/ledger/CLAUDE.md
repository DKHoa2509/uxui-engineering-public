# tests/ledger — audit regression ledger infrastructure

Story 1.1 (FR-39, AD-19, AD-22). Test infrastructure only; nothing here is shipped in `uxui_cli`.

## Files

| File | Concern |
|---|---|
| `../audit-regression-ledger.json` | The ledger: finding ID → severity, fr, release, status, tests, proof. Canonical JSON (sorted keys, indent 2, LF). |
| `../audit-regression-ledger.schema.json` | JSON Schema draft 2020-12 of the ledger. |
| `constants.py` | PRD §7.1 versions, PRD §7.2 table (`MINIMUM_RELEASE`), baseline commit, env var names, timeouts. |
| `store.py` | Read ledger bytes (duplicate keys rejected), canonical format check. Stdlib only. |
| `ledger.py` | Schema + structural rules against `pytest --collect-only` node ids. |
| `gate.py` | SM-1 gate (`--release R1..R4`) and PR mode (`--version` / `--pyproject`). |
| `history_ids.py` | `read_deferred` (the `--history-parity-ids` list), `history_list_errors` (strict: listed but not a collected `history_parity` test, or marked but not listed, blocks the gate). |
| `cli.py` | `run_cli(...)`: `sys.executable -c <prelude>` → `uxui_cli.main:main`; call log (module path + `moduleTreeDigest`); `clone_framework`; `install_copy` (Story 1.7: `uxui_cli` alone in a site-packages dir, like a wheel install); `package_tree_digest`; Story 2.6a: `start_cli` (child started without waiting, `.wait()` logs the same record); Story 2.10b: `trust_artifacts=True` (default) trusts every `--artifact` ZIP of the argv (`main(argv, trust_catalog=bundled_trust_catalog().extended(...))` when the CLI has a Trust catalog, plain `main(argv)` on alpha.1). Stdlib only. |
| `lock_wait.py` | Story 2.6a: `hold_project_lock` (flock on alpha.1's `.uxui/transactions/.lock`), `wait_until_child_opens` (child fd on a path: Linux `/proc`, macOS `lsof`), `copy_repo_state`. Stdlib only. |
| `cli_scan.py` | AST scan forbidding `shutil.which("uxui")` and argv[0] `"uxui"` in `tests/`. |
| `fake_release.py` + `fake-consumer/` | Deterministic alpha.1-format consumer ZIP; Story 2.10b: `runtime_digest_of_manifest` / `zip_runtime` (AD-20 digest, equal to `frameworkdata.runtime_digest`, test-guarded). Stdlib only. |
| `outcome_plugin.py` | pytest plugin writing node id → outcome JSON (`UXUI_LEDGER_OUTCOMES`). |
| `proof.py` | History gate baseline-cli proof runner (baseline interpreter, baseline worktree). A CLI module outside the worktree counts as baseline code only when its package's `.py` bytes equal the worktree's (`install_copy`). |

## Rules

- Never import `uxui_cli` (except through `run_cli`'s child) or `tools/` from this package.
- `cli.py`, `lock_wait.py`, `fake_release.py`, `store.py`, `constants.py`, `proof.py` stay standard-library only:
  they run under the baseline interpreter at `a1e18fb`.
- Regression tests call the CLI only via `tests.ledger.cli.run_cli` (or `start_cli`); `baseline-cli` tests use only
  commands and flags that exist in alpha.1 and import nothing from `uxui_cli` except `uxui_cli.main`.
- Test names carry the finding ID (`test_lc_01_…`, `test_tp01_…`); every such test must be listed
  in the ledger entry of that ID.
- Closing an entry: set `status: closed`, list node ids (`tests/<file>.py::<name>`) in `tests`.
  `post-fix-only` needs `proofReason`.
- `baseline-cli` tests put `finding_marker("<ID>")` (constants.py) in the message of every assertion that
  checks the finding, and only there (never on setup assertions such as a checkout run or a build exit code).
  proof.py accepts a baseline failure only when the recorded AssertionError message carries the marker of
  every entry listing the test (Epic 1 review M1).
- Post-fix tests of a `baseline-cli` entry (they import `uxui_cli` or use flags alpha.1 lacks) go in
  `fixTests`: names carry the ID, the gate requires them to pass on the PR, the proof job never runs them.
- Do not move a `release` away from PRD §7.2; the gate blocks it.

## Run

- `python -m pytest -p no:cacheprovider tests` (ledger check included).
- `python -m tests.ledger.gate --pyproject pyproject.toml` (PR mode) or `--release R1 --evidence e.json`.
- CI runs the PR-mode gate in the `ubuntu-latest` `verify` jobs only: Linux outcomes are the evidence (Linux-only ledger tests such as LC-03 are `skipped` on macOS/Windows, whose jobs still fail on any failed test).
- Public CI runs a one-commit checkout: pytest with `-m "not history_parity"`, the gate with
  `--history-parity-ids tests/history_parity_ids.txt` (a listed test with no outcome is left to the history gate;
  the list must equal the collected `history_parity` tests, else the gate blocks).

## History gate (private checkout with full history, before each public release)

- `python -m pytest -p no:cacheprovider -p tests.ledger.outcome_plugin tests` (no `-m`: `history_parity` included),
  then the gate without `--history-parity-ids`.
- Baseline-cli proof: `git worktree add --detach <tmp>/baseline $BASELINE_COMMIT` (constants.py), a venv with the
  locked alpha.1 dependencies and `pip install --no-deps -e <tmp>/baseline`, copy `tests/` and
  `tools/version-checklist.json` outside the checkout, then from that copy `python -m tests.ledger.proof --python
  <venv python> --baseline-root <tmp>/baseline --tests-dir <copy>/tests --out <tmp>/proof-out`, and pass
  `--evidence <tmp>/proof-out/baseline-evidence.json` to the gate.
