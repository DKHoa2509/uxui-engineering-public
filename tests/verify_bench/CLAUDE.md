# tests/verify_bench — benchmark of verify and `uxui status`, SM-2 coverage

Story 6.10b (NFR-1, FR-21, FR-22; AD-24; audit TR-21). Test infrastructure only. Test using it:
`tests/test_verify_benchmark.py` (the full-size benchmark runs only with `UXUI_BENCHMARK=1`; minutes).

## Files

| File | Concern |
|---|---|
| `stats.py` | `p95` (sample at rank ceil(0.95 n) of the sorted samples), `MIN_P95_SAMPLES` (20), `machine` (cores, Python, OS, `runner: ci` when `CI` is set: CI numbers are recorded apart). |
| `synthetic.py` | `TARGET` (the target repo's counts: 7,000 File UI `.tsx`/`.css`, 8,900 `.ts`; Story 7.6a: 700 `__tests__` files nothing imports, so every run builds the import graph), `Shape.scaled`, `files` (generated texts over `apps/*`, `packages/*`; 30% of `.ts` call `cn()`/`cva()`), `write_files`, `touch` (a trailing comment: a real edit, a cache miss). |
| `run.py` | `install` (fake consumer ZIP + `init --apply` + config + git commit), `run_benchmark` (`full` cold and warm, `changed` 100 and 20 files, `staged` 20 files (after one untimed staged run), `uxui status --json`; each p95 over `runs`; Story 7.6a: `changed`/`staged` 20 files once on an empty cache, each measure's `cacheStates` from the Envelope `cache.state`), `budgets_missed` (NFR-1 budgets). Only files under `sourceRoots` are touched (a Runtime file would be `PIN_MISMATCH`). |
| `coverage.py` | `ui_coverage(envelope, paths, cfg, trusted_lock=, imports=)`: File UI a Source adapter checked (partial included, `notRunFiles` excluded) over the project's File UI as PRD §3 defines them, built by `config.select_ui_files` (`project_ui_files`: test/story globs out unless imported, `vendor/rulebook/` out with a trusted Lock, `SCOPE_EXCLUDED`/`UNSUPPORTED` in); `repo_coverage(envelope, repo)` lists a test project, its config, Lock and import graph; `SM2_MIN_COVERAGE` (95%). The sweep reading a file does not count. The caller never supplies the denominator (7.6 follow-up). |

## Rules

- Never reads or writes a real repo; every project lives under `tmp_path`. Measurements on the target repo are taken by hand on a
  `mktemp -d` copy and recorded in the story's completion notes, never by a test.
- Files ≤ 300 lines.
