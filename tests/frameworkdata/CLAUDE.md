# tests/frameworkdata — Runtime payload and Artifact manifest tests

Story 1.6a (FR-19; AD-3, AD-15, AD-20, AD-22; audit TP-01). Test infrastructure only.

## Files

| File | Concern |
|---|---|
| `data_reads.py` | AST scan of `uxui_cli/` and `tools/`: imports of `uxui_cli._data` and string constants naming a `_data` path, outside `uxui_cli/frameworkdata/`. Docstrings are skipped. Story 1.6b: `framework_root_uses` / `repo_framework_root_uses` (imports, names, attributes `FRAMEWORK_ROOT` outside `kernel`, `frameworkdata`, `constants.py`). |
| `trust.py` | Story 2.10b: `trusting(*zips)` = the bundled Trust catalog extended with those release ZIPs, for in-process `init_project` / `update_project` / `main(..., trust_catalog=)` callers. R1 release prep: `own_payload_trust()` = `catalog` when the bundled catalog lists the payload digest (release commit), else `local-dev`; tests that assert the trust of the CLI's own payload use it. |

Tests using it: `tests/test_frameworkdata_manifest.py` (Artifact manifest schema, legacy alpha.1
artifact, read gate), `tests/test_runtime_payload.py` (generator, `.gitignore`, Verify gói drift, ZIP
parity, CI steps), `tests/test_frameworkdata_reads.py` (Story 1.6b: `FRAMEWORK_ROOT` scan, `init` from
payload == ZIP Runtime, `FRAMEWORK_DATA_MISSING` on a tracked-only copy), Story 1.7:
`tests/test_wheel_install.py` (TP-01, baseline-cli, `install_copy`) and `tests/test_wheel_install_payload.py`
(no payload → exit 3, wheel-mode Verify gói, installer byte-code, `tools/check_wheel.py`, proof digest),
`tests/test_runtime_doc_links.py` (shipped Markdown links only to shipped files; wheel-mode doc link check).

## Rules

- `uxui_cli/_data` is build output of `python tools/build_runtime_payload.py`; build it before running
  tests. Tests that edit the payload work on a `tests.generated.workspace.copy_tracked` copy with its
  own payload, never on the checkout's `_data`.
- Tests read `_data` only through `uxui_cli.frameworkdata` functions.
- Scratch data lives under pytest `tmp_path`.
