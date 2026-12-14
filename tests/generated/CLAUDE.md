# tests/generated — generated-file catalog and drift tests

Story 1.3 (FR-38; AD-15, AD-18; audit TP-06, TP-17). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `workspace.py` | Copy tracked Framework files to a scratch dir, scratch git repos (fixed identity, no `GIT_*`), run generators and `tools/check_generated_drift.py` with `uxui_cli` taken from the copy. |

Tests using it: `tests/test_generated_files.py` (catalog, markers, deterministic generators),
`tests/test_generated_drift.py` (TP-06, CI command), `tests/test_line_endings.py` (TP-17).

## Rules

- The catalog is `tools/generated-files.json` (schema `tools/generated-files.schema.json`): path ->
  generator -> marker kind. Marker text comes from `uxui_cli.kernel` (`generated.py`).
- A story that adds a generator, a generated file or a marker kind edits the catalog, the schema and
  `tests/test_generated_files.py` (`GENERATORS`, `MARKER_KINDS`) in the same change.
- Drift tests use the exact CI command `python tools/check_generated_drift.py`; never call its
  internals instead.
- `tools/stamp_version.py` (Story 1.5) owns the `stamped` files of `tools/version-checklist.json`, marker kind
  `none-stamped`; the catalog's stamp entries must equal that list (`tests/test_version_stamps.py`).
- Standard library only; scratch data lives under pytest `tmp_path`.
