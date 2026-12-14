# verify/baseline — the Baseline file verify owns (Stories 7.4, 7.5a)

FR-52; AD-5, AD-6, AD-10, AD-12, AD-13, AD-22. Pure: no file is read or written here.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel; import only from here (`from .baseline import ...` inside `verify`). |
| `baseline.schema.json` | JSON Schema of the Baseline (`schemaVersion` 1; entries `ruleId`, `checkId`, `file`, `snippet`, `occurrence`, `formula` = `uxuiFingerprint/v1`, `fingerprint`), package data. |
| `document.py` | `BaselineEntry` (sorted by `file` first; `computed()` recomputes the fingerprint), `recordable` (only an Issue with a `file`: never `EXCEPTION_EXPIRED` or the strict-tier Issue), `occurrence_of` (found from the Issue fingerprint, never recounted after exceptions), `entries_of`, `baseline_text` (`kernel.dump_json`, no run time). |
| `load.py` | `load_baseline(text, path)`: JSON + schema + (Story 7.5a) every stored fingerprint equals the recomputed one, else `BASELINE_INVALID` (ERROR, exit 2) with Envelope `baselineErrors` (`{pointer, error}`, first `MAX_LISTED_ERRORS`). |
| `filter.py` | Story 7.5a: `filter_report` moves the Issues an entry matches (`file` AND fingerprint) to the report key `baselinedIssues`; `baseline_gaps`: entries per App scope (None = shared) for `BASELINE_NOT_EMPTY`, independent of the Scope file. |
| `scope.py` | Story 7.5a: `scope_of_file` — the engine's App scope of an entry's `file` (`config.placement`), None when no App scope in scope checks it. |
| `plan.py` | `render_baseline`: Baseline text and counts (total, per App scope in scope, `shared`, Story 7.5a `added`/`removed`; `changes()` lists the first `MAX_LISTED_CHANGES`). With an existing Baseline: only its entries still reported stay, unless `rewrite`. |

## Rules

- One fingerprint function: `verify.fingerprint.issue_fingerprint`. Nothing here hashes (a test greps the package).
- Order (AD-10): raw Issues -> live exceptions -> Baseline. `consumer_scan` filters last (after the Scope file);
  `verify/baseline_run.py` (`project_baseline`) runs one full verify with `baseline_filter=False` (every current
  Issue) and returns `BaselineUpdate.render(existing, rewrite=)`; `cli` hands the text to `lifecycle.baseline_project`
  (AD-6; Managed file, source `baseline`, at `paths.baseline`, default `<paths.root>/governance/uxui-baseline.json`).
- `baseline_read.read_baseline` reads `paths.baseline` (safe reader, staged index, or next to an external config)
  before the scan, so an invalid Baseline stops the run before any Issue is filtered.
- A run that filters an Issue always has `BASELINE_NOT_EMPTY` (count >= 1): never `PASS`. An empty Baseline adds no gap.

Tests: `tests/test_baseline_record.py` (Story 7.4), `tests/test_baseline_filter.py`, `tests/test_baseline_filter_scopes.py` (Story 7.5a).
