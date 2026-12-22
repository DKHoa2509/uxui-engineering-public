# uxui_cli/frameworkdata — the one gate to Framework data

Story 1.6a, 1.6b, 1.7, 2.1a, 2.3 (FR-3, FR-4, FR-7, FR-19; AD-3, AD-4, AD-20, AD-22; audit TP-01). Foundation package: every package may import it.

## Imports (AD-1)

- Imports only `kernel` (barrel) from `uxui_cli`; third-party: `jsonschema`.
- Never imports `release`, `tools/` or any domain package. Import it only through this barrel.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel. Import only from here: `from uxui_cli.frameworkdata import ...`. |
| `artifact_manifest.py` | Artifact manifest (build, schema check, alpha.1 `MANIFEST.json` → in-memory manifest), Runtime digest, tree digest, `check_runtime_tree`; `as_recorded`: the bytes of an installed Runtime with git's CRLF line endings undone (`core.autocrlf`). |
| `artifact-manifest.schema.json` | JSON Schema (draft 2020-12) of the Artifact manifest, `schemaVersion` 1. Shipped as package data. |
| `bundled.py` | The only reader of `uxui_cli/_data` (via `importlib.resources`): bundled Runtime, Artifact manifest, digest, payload check; `bundled_runtime_dir` / `framework_file` (Framework data for every CLI command, Story 1.6b); `payload_output_dir` for the generator; `is_built_payload_path`. |
| `install_source.py` | `stage_bundled_runtime` (`init` without `--artifact` copies and checks the payload, byte-code left out; another `--version` → `VERSION_MISMATCH`), `framework_source_root` (directory above `uxui_cli`: generator, release build). |
| `checkout.py` | Story 1.7: `source_checkout_root()` (Framework checkout or None for a wheel install; markers `pyproject.toml` + generator script), `is_source_checkout`. Verify gói and the missing-payload hint use it. |
| `lock.py` | Story 2.1a: the project Lock `.uxui/lock.json` (`LOCK_REL`, `lock_file`, `read_lock`, `write_lock`, `delete_lock`), `build_init_lock` / `build_update_lock` (alpha.1 fields and order; Story 2.2: `build_init_lock(..., commit_sha=)` lets the pure `lifecycle` planner pass the SHA it read beforehand), `current_commit_sha` (HEAD of the CLI's checkout or `UNKNOWN_COMMIT_SHA`), `framework_commit_sha` (that SHA for the CLI's own checkout); Story 2.12: `lock_with_hosts` (`adapters` from the config's Hosts, for `rollback`). |
| `lock_format.py` | Story 2.3: Lock `schemaVersion` 2 JSON Schema (`lock_schema`, `lock_errors`, `validate_lock`), `lock_schema_version`/`is_legacy_lock`, `lock_pin` (either format), `installed_runtime_digest` (AD-20 digest from `MANIFEST.json`), `legacy_pin_holds` with `pinned_descriptor_sha256`, `verify_locked_runtime` (the one Runtime-vs-Lock check of status, context, verify). `require_lock_object`, `lock_api_problem` (the one check of `runtimeApiVersion`). |
| `journal_location.py` | Story 2.7 (AD-21, AD-22): `OPEN_JOURNAL_REL` (`.uxui/transactions/active.json`, alpha.1 place), `open_journal_file` (through `kernel.safe_inside`: a symlinked Journal or parent is `SYMLINK_FORBIDDEN`, full review H-2), `has_open_journal` (exists check only, a symlink there counts as open; the Journal's schema and content belong to `lifecycle`). |
| `lock.schema.json` | JSON Schema (draft 2020-12) of the Lock, `schemaVersion` 2. Shipped as package data. |
| `runtime-requirements.txt` | Audit 2026-12-22 item 78: the hash-locked runtime dependencies, written by `tools/lock_dependencies.py` from `pyproject.toml` (never by hand). Shipped as package data so an installer of a checked wheel can use `pip install --require-hashes`; `release` builds the SBOM from it. |
| `project_runtime.py` | `VENDOR_RUNTIME_REL` (`vendor/rulebook`) and `RULE_INDEX_FILE` (Story 3.3: `project_runtime_dir` removed; `open_runtime` replaces it); review H-3: `in_project_runtime_dir(rel)`, a predicate (verify leaves Runtime File UI out of `SCOPE_EXCLUDED` only with a Lock). |
| `token_exports.py` | Story 6.8: Lock field `tokensExports` (`TOKEN_EXPORT_FORMATS`, `TOKEN_EXPORT_FILE_NAMES`, `lock_tokens_exports` (empty for an old Lock), `lock_with_tokens_exports`); schema in `lock.schema.json`. `project_runtime.runtime_member_rel`: Runtime name of a `vendor/rulebook/` path (lookup only). |
| `runtime_reader.py` | Story 3.3 (AD-4, AD-20, AD-21): `open_runtime(project, catalog)` → `OpenedRuntime` (verified bytes in memory + `trust`, `version`, `digest`; `read_text`/`read_json`/`names`, `materialized(prefix="")` = private 0700 snapshot, Story 8.5: only the files under `prefix`), `open_bundled_runtime()` (`cli-bundled`). Story 4.4: `RUNTIME_TRUST_FIELD` (`runtimeTrust`), the result field read-only services put `trust` in. Story 3.8: `OpenedRuntime.lock` = the Lock the bytes were checked against (same read; None for `cli-bundled`), so callers never read the Lock again. Codes: `PIN_MISMATCH`, `UNTRUSTED_RUNTIME`, `INCOMPLETE_TRANSACTION`, `RUNTIME_UNSUPPORTED` (BLOCKED, exit 4), `RUNTIME_CHANGED_DURING_READ` (NOT_RUN, exit 3). |
| `trust.py` | Story 2.10b (AD-4): Trust catalog (`trust-catalog.json` + `trust-catalog.schema.json`, package data, outside the payload) — `TrustCatalog`, `parse_trust_catalog`, `bundled_trust_catalog` (console entry point only), `runtime_trust` (`catalog` / `local-dev` / `cli-bundled` / `UNTRUSTED_RUNTIME`), `append_trust_entry` (append only, used by `tools/trust_catalog.py add`). |
| `installed_runtime.py` | Story 2.1a: alpha.1 Pin digest `manifest_sha256` (SHA-256 of `MANIFEST.json` bytes), `verify_package_manifest` (consumer kind, no symlink, then `check_runtime_tree` with no skip list: Story 2.11), `verify_installed_runtime_integrity` (status, doctor, context, verify); Story 3.1: `check_manifest(root, version=)` (alpha.1 `tools/common.py` text; moved from `release`, used by `verify` and `release`). |

## Data model

- Runtime tree = the consumer data tree with a root `MANIFEST.json` descriptor (alpha.1 format). The
  consumer ZIP and `uxui_cli/_data/runtime` hold the same tree, built by `release.build_runtime_tree`.
- Artifact manifest = `{schemaVersion, version, files, generated?}`; `files` lists every file of the
  tree except the root descriptor (it cannot hash itself). `check_runtime_tree` has no skip list:
  any extra, missing or changed file fails, and the descriptor's `version` and `files` must equal
  the manifest's.
- Runtime digest (AD-20) = SHA-256 of `dump_json({"files", "version"})`: sorted keys, indent 2, LF.
  No time, commit, marker or schema version enters it.
- An alpha.1 `MANIFEST.json` (`version`, `kind`, `files`) becomes an in-memory Artifact manifest via
  `artifact_manifest_from_legacy` (`kind` dropped); its digest is computed the same way.
- Lock (AD-22: owned here), `schemaVersion` 2 since Story 2.3 (`lock.schema.json`): `runtimeVersion`,
  `runtimeApiVersion`, `originRepo`, `releaseTag`, `commitSha`, `channel`, `assetName`, `assetSha256`,
  `manifestSha256` (SHA-256 of `MANIFEST.json` bytes, kept for alpha.1 readers and `packageManifestSha256`;
  not the Pin), `runtimeDigest` (the Pin: AD-20 Runtime digest, same for the same version whatever the time
  or commit), `configSchemaVersion`, `adapters`. `write_lock` schema-checks every `schemaVersion` 2 Lock.
  The alpha.1 Lock (`schemaVersion` 1, Pin `manifestSha256`) is still read in memory; only a write command
  upgrades it (`upgrade_lock`, AD-25). `lifecycle` decides when the Lock is written, this package what it holds.
  Story 2.10a (LC-13): `commitSha` is the commit the Artifact manifest names (`lock_commit_sha`) or null, never a
  git call; a Runtime from the CLI's payload gets `assetName` `PAYLOAD_ASSET_NAME`, `assetSha256` null, `channel` `dev`.

## Rules

- A project cloned with `core.autocrlf=true` has CRLF in `vendor/rulebook/`. Only checks of an **installed** Runtime or a
  Backup slot (`open_runtime`, `verify_installed_runtime_integrity`) use `as_recorded` / `descriptor_sha256`: a file
  whose LF form has the recorded hash is that file. A Release artifact, the bundled payload and `check_tree_bytes`
  itself stay byte-exact (`tests/test_windows_clone_crlf.py`).
- No module outside this package reads `_data` (imports `uxui_cli._data` or names a `_data` path);
  `tests/test_frameworkdata_manifest.py` scans `uxui_cli/` and `tools/` for it.
- `_data` is build output of `python tools/build_runtime_payload.py`; only `_data/__init__.py` is tracked.
- Missing or empty `_data/runtime` (or a data file missing from it) raises `UnavailableError` with
  `FRAMEWORK_DATA_MISSING` (`run`, `NOT_RUN`, exit 3) naming the rebuild command (Story 1.6b).
- Story 1.6b: every CLI read of Framework data calls this barrel; no module outside `kernel`,
  `frameworkdata` and the `constants.py` shell names `FRAMEWORK_ROOT`
  (`tests/test_frameworkdata_reads.py` scans `uxui_cli/` and `tools/`). A project's own
  `vendor/rulebook` is read only through `open_runtime` (Story 3.3).
- Story 1.7: the wheel ships `_data` (`pyproject.toml` package-data). pip compiles the payload's `.py`
  on install, so reads of the bundled payload (and only those) skip `__pycache__`
  (`INSTALLER_BYTECODE_DIRS`); every other tree check has no skip list (Story 2.11, LC-12:
  `verify_package_manifest` too, so a staged artifact or an installed Runtime with an unlisted file under
  `node_modules/`, `.git/`, ... is `MANIFEST_MISMATCH` naming the path; `status` reports it with `pinMatch: false`). In a wheel install
  the missing-payload message says to reinstall the wheel (`REINSTALL_HINT`).
- Story 2.1a: Lock read/write, the Pin digest and the installed-Runtime check moved here unchanged from
  `lifecycle.py` (same bytes, same errors, LC-xx findings not fixed). The Pin is still the alpha.1
  `MANIFEST.json` hash, not the AD-20 `runtime_digest` / `check_runtime_tree`; switching is a
  behavior change for its own story, made here. `tests/test_lifecycle_move_parity.py` compares every
  lifecycle command with the pre-move code (`tests/lifecycle_parity/`).
- Story 2.3: the `schemaVersion` 2 Runtime check is `runtimeDigest` == AD-20 digest of the installed
  `MANIFEST.json`, then the tree check (`verify_installed_runtime_integrity`; no skip list since Story 2.11).
  `schemas/lock.schema.json` (shipped in the Runtime) is a byte copy of `lock.schema.json` (test-guarded).
- Story 2.10b: `runtime_trust` takes the catalog as a parameter; only `cli/run.py` calls `bundled_trust_catalog`
  (test-guarded). No environment variable or CLI flag changes the catalog. The catalog is append only: a release
  adds `{version, runtimeDigest}` with `python tools/trust_catalog.py add --version X` before its release commit;
  the release workflow runs `check` (`tests/test_frameworkdata_trust.py`, `tests/test_release_trust_catalog.py`).
  The Lock field `runtimeTrust: "untrusted-allowed"` is written only when `--allow-untrusted-runtime` was used.
- Story 3.3: read-only commands (verify, `context`, `rules`, `skills`, `tokens`, MCP tools/resources) read Runtime
  data only via `open_runtime` (catalog passed in, same `runtime_trust`). No Lock → `cli-bundled`; the repo's
  `packagePath`, `packageManifestSha256` and `vendor/rulebook` are not read. Tree check without skip list; Lock read
  before and after (one retry). `lifecycle` (write pipeline, AD-21) and `release` (generator, Verify gói, AD-3) keep
  path access (`tests/test_runtime_single_reader.py`). `MIN_SUPPORTED_RUNTIME` lives in `kernel/identity.py`.
- Files ≤ 300 lines; this file ≤ 150 lines.
