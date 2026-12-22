# verify/workers — per-file work in worker processes (Story 6.10a)

Story 6.10a (FR-22; AD-2, AD-10, AD-21, AD-24). Each file of a verify run is analysed alone (`analyze`), in the main
process or in `verify.workers` processes; the Envelope never depends on the count.

## Files

| File | Concern |
|---|---|
| `job.py` | `ScanJob` (sent once per process: adapters, runnable Checks, owners, Tailwind setup, known tokens, cache dir, key base), `WorkItem` (one file's texts), `FileWork` (what comes back). |
| `analyze.py` | One file: adapter facts (verify cache), `.ts` pre-filter (no class-merge function name in the text: class-string step skipped, sweep still runs), Tailwind themes, partial/unresolved entries, the Checks needing only this file, sweep merge. Checks with `CheckDecl.gathers` only get their fact kinds handed back (`FileWork.gathered`). A file no reader may read (`source_limits.SourceRefused`) is refused whole (`FileWork.refused`), never cached. |
| `pool.py` | `run_items`: results in item order; `process_count` = min(`verify.workers`, items / `MIN_FILES_PER_WORKER`), 1 = main process; the pool itself is `../process_pool.py` (`spawn`; stopped, then killed when the run is cancelled, so every loop over files calls `stop_if_cancelled`); `channel` (the one result hook tests record). |

## Rules

- No fact crosses a process boundary but the kinds a gathering Check declares (none in R2; risk `SPA-43`).
- Workers start the CLI's own interpreter and package (`spawn`), never a Consumer repo file (AD-2); parsers load once
  per process (`adapters.jsx_parse`, one parser per grammar per thread).
- Diagnostics on stderr only. The scan loop that consumes `FileWork` stays in `consumer_scan.py`; reading texts and
  building the job is `scan_work.py`.
- Tests: `tests/test_verify_workers.py`.
