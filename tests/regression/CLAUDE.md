# tests/regression — browser suite and negative regression suite tests

Story 1.4 (FR-38, AD-25; audit TP-08, DOC-04). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `suites.py` | Build a consumer distribution and the two staged fixtures (`tools/release.py`, `tools/stage_consumers.py`), run `tools/browser_smoke.py` / `tools/mutation_tests.py` as CI does, read their reports. |

Tests using it: `tests/test_regression_catalog.py` (catalog, reconcile rules, launch flags, CI job),
`tests/test_regression_suites.py` (no Chromium, no Playwright, disabled verifier Check in a copy).

## Rules

- The case catalog is `tools/regression-cases.json` (schema `tools/regression-cases.schema.json`),
  reconciled by `tools/regression_catalog.py`. It is the only source of the expected cases. Each
  suite declares `expectedCount`; a case list of another length fails the suite. The only pinned
  numbers are the Story 1.4 baseline (112 browser, 52 negative; Story 6.6: 54 negative) in `tests/test_regression_catalog.py`.
- AD-25: CI job `browser-and-negative` is a PR gate. A story that changes a behavior a case asserts
  fixes that case and the catalog in the same change.
- Every `needsBrowser: true` case runs only when Chromium launches; without it the case is
  `NOT_RUN` with `BROWSER_UNAVAILABLE`, never `PASS`, and the suite exits 3 (from its aggregated status).
- Tests here never need a browser: they make Chromium unavailable (`CHROMIUM_PATH` that cannot
  exist, or a shadowed `playwright`). The real browser run is the CI job.
- Standard library only; scratch data lives under pytest `tmp_path`.
