# uxui_cli/release — release building and Verify gói

Story 1.2c (FR-17, FR-19; AD-1, AD-2, AD-15, AD-25). Owns distribution trees, the release bundle
(ZIPs, SBOM, `release-manifest.json`, `SHA256SUMS.txt`) and Verify gói (`uxui verify --package`).

## Imports (AD-1)

- May import: `kernel`, `frameworkdata`, `tokens`, `rules`, `hosts` (barrels only).
- Never imports `verify`, `lifecycle`, `context`, `mcp`, `cli` or `tools/` (`common`, `verify`, ...).
- Imported by: `cli` and `tools/` only, through this barrel. `verify` and `mcp` may not import it:
  `cli` passes `run_package_verify` to them as a callable (`verify.PackageVerify`).
- `uxui_cli/release_builder.py` is a shell that only re-exports this barrel (alias table entry).

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel. Import only from here: `from uxui_cli.release import ...`. |
| `payload.py` | The one Runtime payload generator (Story 1.6a, AD-3): `build_runtime_tree` (consumer ZIP and `_data/runtime`), `build_runtime_payload` (writes the data package found via `frameworkdata`), `generated_runtime_digest`, `check_payload_current` (Verify gói: generator digest == `_data` digest). |
| `distribution.py` | Consumer/source file sets, `populate_distribution`, `build_manifest`; Story 3.2: `runtime_code_files`; Story 8.5: `SOURCE_ONLY_FILES`, `ships_in`, `tree_kind` (code suffix `RUNTIME_CODE_SUFFIXES` or an execute bit); re-exports `frameworkdata.check_manifest` (alpha.1 text; moved there in Story 3.1). |
| `bundle.py` | `zip_deterministic` (fixed date), `check_release_version` (Story 1.5), `build_release_bundle` (`_staging` removed in `finally`). Story 8.6: `executables` keep mode 755 (the Claude adapter launchers). |
| `sbom.py` | Audit 2026-12-22 item 79 (TP-12): `parse_locked_requirements` (hash-locked file; an unpinned or unhashed line is refused), `build_sbom` (CycloneDX of every locked runtime package with its SHA-256 values; `DEPENDENCY_LICENSES`: a new package needs a line there or the build stops). |
| `git_build.py` | Story 1.8 (FR-16, AD-18): `build_release_from_git` (CLI `release build`): `require_framework_checkout` (`NOT_A_FRAMEWORK_CHECKOUT`), `WORKTREE_DIRTY` unless `allow_dirty`, `export_commit` (`git ls-files -z` paths on a clean tree, checked equal to the HEAD tree; the HEAD tree itself under `--allow-dirty`, so staged removals/renames never drop committed files; bytes of the HEAD blobs) into a temp dir, then `build_release_bundle` on that export. Story 1.9b: `export_wheel_source` (clean tree only: export of HEAD plus its payload in `uxui_cli/_data`, the source of `tools/build_release_wheel.py`); `--wheel` passes a wheel to the bundle. |
| `wheel.py` | Story 1.9b (FR-16, FR-20, AD-18): `wheel_file_name`, `check_wheel_name` (`RELEASE_VERSION_MISMATCH`), `wheel_problems` / `require_wheel_from_tree` (`MANIFEST_MISMATCH` unless every wheel file equals the export: `uxui_cli` code byte for byte, `_data/runtime` = the Runtime tree of the export, `.dist-info` = `pyproject.toml`). |
| `wheel_metadata.py` | Audit 2026-12-22 item 77: `read_wheel` (archive member names), `dist_info_problems` (fixed `.dist-info` file list, METADATA, entry points, licenses, `RECORD`); shared with `tools/check_wheel.py`. |
| `svg_check.py` | `check_svg`: SVG allow-list, no active/external content (alpha.1 `tools/verify.py:svg`). |
| `docs_check.py` | `slug`, `md_parts`, `check_link`, `check_docs`: Markdown/HTML anchors and links, SVG assets. |
| `package_verify.py` | `verify_package` (raises), `package_report` (alpha.1 dict), `run_package_verify` (CLI Envelope). |

## Rules

- Every function takes the Framework root as a parameter and the caller passes the version to stamp.
  The negative regression suite (`V-05`, `V-12`) calls `package_report` with the root of an edited copy,
  so it sees drift there (Story 3.2: no `tools/` script ships in a distribution any more).
- Verify gói runs in process: no subprocess, never `tools/verify.py`.
- Story 8.5 (FR-31, AD-3): the Runtime holds only data read at run time. `adapters/` is not in `CONSUMER_DIRS`
  (Host adapters ship as per-host release ZIPs); `SOURCE_ONLY_FILES` (`tokens/tokens.bundle.json`) stay in the source
  tree only. `verify_package` reads the tree kind (`tree_kind`: root MANIFEST.json `kind`, `source` without one) and
  checks drift of the token outputs that tree ships (`ships_in`); a source-only output in a Runtime tree is a FAIL.
- Story 3.2 (AD-2, audit `MV-01`): the Runtime is data only. A consumer tree never holds a `.py`, `.pyc`,
  `.sh`, `.js`, `.mjs` or `.cjs` file nor a file with an execute bit: `_ships` leaves them out and
  `populate_distribution` refuses to write a `MANIFEST.json` over one (`runtime_code_files`).
- alpha.13: the one exception is `RUNTIME_PAGE_SCRIPTS`, the browser probes `testing/*-probe.js` and `testing/probe-base.js`,
  by exact path. They are read by a person or a browser driver and run in the page under test only; no `uxui` command,
  hook or package script runs them. Any other code file, or an execute bit on a probe, is still refused.
- Errors are `UxuiError` subclasses with an enum Reason code. Message text is the alpha.1 text
  verbatim: the negative regression suite matches on it.
- `package_report` keeps the alpha.1 statuses (`PASS`, `FAIL`, `NOT RUN`) and fields;
  `run_package_verify` keeps the alpha.1 Envelope fields. Changing either is a behavior change that
  needs its own AC.
- `uxui verify --package` (`run_package_verify`) also runs `check_payload_current`; `tools/verify.py`
  on a copy or consumer tree does not (`payload=False`). Built payload paths are never source files:
  `populate_distribution` and `check_docs` skip them (`frameworkdata.is_built_payload_path`).
- Story 1.6b: with `_data/runtime` missing or empty, `run_package_verify` runs no check: `NOT RUN`,
  exit 3, and the Envelope adds `reasonCode: FRAMEWORK_DATA_MISSING`. `lifecycle` never calls `release`.
- Story 1.7: `run_package_verify(None)` is Verify gói of a wheel install (`main` passes
  `frameworkdata.source_checkout_root()`): `_data/runtime` must match its bundled Artifact manifest and the
  CLI version, then `verify_package(<_data/runtime>)` runs every package check, documentation links
  included, so Rule and contrast counts equal the checkout's. Only wheel mode adds `result.installMode`
  and `result.payload`; checkout mode keeps the alpha.1 fields.
- Every Markdown file shipped in the Runtime links only to files that are shipped (Maintainer docs under
  `docs/` are named as plain text, not linked); `tests/test_runtime_doc_links.py` fails otherwise. No
  check of Verify gói is skipped in any mode (AD-5: a PASS never hides an unchecked part).
- Build output must stay byte-identical for the same source tree, version and `commitSha`.
- Story 1.8: `uxui release build` never reads the work tree. A dirty tree (tracked edits, staged changes,
  untracked files that are not ignored) stops it before `--out` exists; `--allow-dirty` builds HEAD with
  `commitSha` `<sha>+dirty` and channel `dev`. `build_release_bundle(tree, ...)` stays the tree-level
  builder for tools and tests; only `build_release_from_git` decides what a release contains.
- Story 1.9b: `uxui release build` launches no build tool (AD-18). The release wheel is built by
  `tools/build_release_wheel.py` (`python -m build` on `export_wheel_source`, `SOURCE_DATE_EPOCH` =
  `WHEEL_SOURCE_DATE_EPOCH`); `--wheel` checks it against the build's own export before it enters
  `release-manifest.json` (`kind: wheel`) and `SHA256SUMS.txt`.
- Files ≤ 300 lines; this file ≤ 150 lines.
