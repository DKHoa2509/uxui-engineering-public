# uxui_cli/kernel — foundation package

Story 1.2a (FR-17, FR-19; AD-1, AD-2, AD-5, AD-15). Every package may import `kernel`;
`kernel` imports nothing else from `uxui_cli` and never imports `tools/`.

## Files

| File | Concern |
|---|---|
| `__init__.py` | Barrel. Import only from here: `from uxui_cli.kernel import ...` / `from .kernel import ...`. |
| `version.py` | `VERSION` only: the single version source (AD-15). One string-literal assignment, read statically by setuptools (`pyproject.toml` dynamic `attr`); wheel metadata carries `pep440_version(VERSION)` (Story 1.5). |
| `identity.py` | Product name, runtime API version and range, default origin repo. |
| `exit_codes.py` | Named exit codes 0–5. Only `kernel` may name them. |
| `reason_codes.py` | `ReasonCode` enum (code, level, status, exit code), `reason()`, `CONFORMANCE_GAP_CODES` (Story 3.4a); re-exports `statuses.py`. |
| `statuses.py` | `Level`, `Status`, `FileStatus`, `STATUS_FOR_RUN_EXIT`, `RUN_CODE_EXITS` (split out of `reason_codes.py` at the Epic 7 merge, 300-line limit). |
| `results.py` | `exit_code(status, reason_code, release)`, `aggregate_status`, `decide_run`, `run_reason_codes` (Story 3.4a), `warning_entry`. |
| `envelope.py` | Story 3.4b: the verify Envelope JSON Schema (`verify-envelope.schema.json`, shipped as package data), `verify_envelope_errors`, `conformance_gap` (`{code, count, detail?}` item), `attach_envelope_fields` / `error_envelope_fields` (added fields of the CLI error Envelope, also for a non-`UxuiError`). |
| `errors.py` | `UxuiError` (+ optional `paths`, Story 2.4, and `fields`, Story 2.5: added fields of the CLI error Envelope) + `InvalidError`/`UnavailableError`/`ConflictError`, `require`. |
| `jsonio.py` | Fail-closed JSON parse, atomic `write_text`/`write_json`, SHA-256 helpers; `load_source_json` reads Framework source files with the alpha.1 error text (Story 1.2b). `load_json(path, rel=...)`: the error names the file. |
| `paths.py` | `FRAMEWORK_ROOT` (only `frameworkdata` and the `constants.py` shell use it, Story 1.6b), `find_repo_root`, `safe_inside`; `project_file` (read-only services: an in-project symlink is followed, a real path outside the project refused); `source_inside` (alpha.1 path rules and text, Story 1.2b); `list_files` (alpha.1 `files`, Story 1.2c). `require_existing_project`: `MISSING_PATH` for a `--project` that does not exist. |
| `htmlparse.py` | `html_ids(text)`: IDs declared in an HTML string (`html.parser`), used by package link checks; `HtmlIdCollector` (Story 3.1), the parser `verify.ConsumerHtml` extends. |
| `generated.py` | Generated-file marker text (Story 1.3, AD-15): `generated_marker_text`, `comment_marker_line`, `dtcg_marker`. Story 8.2: optional `source` names the file the generator reads. |
| `git.py` | The only `git` subprocess launcher: fixed argv, no shell, `GIT_*` env removed. Story 1.8: `git_toplevel`, `git_worktree_changes` (untracked included, ignored not), `git_ls_files`, `git_ls_tree`, `git_read_blobs` (raw blob bytes) for the release export. Story 3.4a: `git_marker_root` (nearest `.git` upward, never starts git). Story 3.5: `git_version`, `git_work_tree_root`, `git_commit`, `git_upstream`, `git_merge_base`, `git_diff_names`, `git_untracked`, `git_index`, `git_project_files` (review H-3: files git lists under the project, index or index + untracked; Story 6.2: index with `--recurse-submodules`, then untracked in a second call) — each takes its timeout from the caller; a timeout raises `TIMEOUT`, a missing git `NO_GIT`. |
| `git_programs.py` | Alpha.9: `programs_off` — git options that empty every `filter.<name>.clean`/`.process`/`.required` and `hook.<name>.event` key of any config level (user level too: Git LFS reads the repository's config). `git.py` lists the keys before each call that compares the work tree (`git diff`, `git status`); a new call of that kind must do the same and pass `--ignore-submodules=dirty`. `core.fsmonitor` and `core.hooksPath` are off in every call. Result: maybe an unchanged filtered file too many, never a changed one missed; a name not UTF-8, or holding `=` with git before 2.31, fails the call (`NO_GIT`). Not covered, on purpose: in a partial clone git may download missing objects from the configured remote; stopping that would break `verify` in CI that clones this way. |
| `git_project.py` | `git_project_files` (tracked and untracked files of the project, those of checked-out submodules at any depth included; which ones a sparse checkout left out), `git_submodules`, `git_tree_links`. |
| `person_names.py` | `same_person`: names compared without case, extra white space or Unicode form (EXC-002: exception register, Token bridge). |
| `git_index_file.py` | Audit 2026-12-22 item 12: `git_hook_index_file` — the `GIT_INDEX_FILE` a commit hook got from git (`git commit -a`, `git commit <file>`), only when it is a regular file directly in the git directory of the checked work tree; passed on as the `index_file` argument of `git_index`, `git_diff_names`, `git_project_files`. |
| `git_ignore.py` | `git check-ignore` queries, launched through `git.py`: Story 5.6 `git_check_ignore` (paths a `.gitignore` ignores, None outside a work tree or when git fails, never raises); Story 8.6 `git_ignore_rule`, `git_tracked_under`. |
| `cli_location.py` | Story 8.6 (AD-2): `check_cli_location(path, project_root)` → `CliLocation` (real path; refused inside the project root, its `.git` holder or git work tree root, unless under a directory a tracked `.gitignore` ignores with no tracked file under it), `running_cli_location`, `project_roots`, `INSIDE_PROJECT`. Git through `git_ignore.py` (`git_ignore_rule`, `git_tracked_under`). |
| `host_probe.py` | Story 8.6: `host_version(executable)`: the only `<Host CLI> --version` launcher (no shell, stdin closed, timeout); `UnavailableError` when it cannot start. |
| `runinfo.py` | `now_utc`, `new_run_id`, `env_info`; `platform_info` (alpha.1 `environment`, no `cwd`; Story 1.2c). Story 3.2: `os_label` reads the OS without starting `uname`/`file` (AD-2). |
| `request_args.py` | Story 4.3 (AD-23): `request_arg` field metadata of the typed service requests (MCP alias, CLI flag alias, `choices`, `required`, `cli_only`/`internal` with reason), `mcp_arg_name`, `cli_flag_name`, `is_mcp_arg`, `TRANSPORT_CLI_ONLY_FLAGS` (`--json`, `--format`, `--verbose`). |
| `semver.py` | SemVer parse, channel, precedence; `pep440_version` (Story 1.5). |

`uxui_cli/constants.py` and `uxui_cli/__init__.py` are shells that only re-export this barrel.

## Result model rules (AD-5)

- Every Reason code declares `level`:
  - `run`: decides the whole run; carries exactly one status and one exit code.
    Status follows the exit code (`RUN_CODE_EXITS`): 4 → `BLOCKED`, 3 → `NOT_RUN`, 2 or 5 → `ERROR`,
    0 → `N/A` or `NO_NEW_ISSUES`.
  - `check` / `file`: status at Check or file level; never an exit code.
  - `warning`: warning only; no status, no exit code.
- `exit_code(status, reason_code, release)` is the only mapping to a process exit code. Code outside
  `kernel` never names `EXIT_*`, never passes `exit_code=`, never returns a literal exit code.
- The exit code of a verify run is derived from its aggregated status only. Aggregation order:
  `BLOCKED` > `FAIL` > `NOT_RUN` > `PARTIAL` > `NO_NEW_ISSUES` > `PASS` > `N/A`; `ERROR` is not ordered.
- Run `reasonCode` = heaviest code that led to exactly the aggregated status; within one status,
  `run` codes come before `check`/`file` codes, then enum declaration order.
- Any enum code may be cited in Envelope `warnings` (`{code, count}`, see `warning_entry`) or in a
  `doctor` finding; then its status and exit code do not apply to the run.
- Warning-only codes (`warning` level): `JS_SYNTAX_NOT_CHECKED` (Story 3.1, consumer verify; no longer cited since
  Story 6.3, kept), `RUNTIME_OLDER_THAN_CLI`
  (Story 3.6: the Runtime used is older than the CLI's own payload), `SOURCE_ADAPTER_MISSING` (Story 5.3: `init`
  proposes an App scope with File UI no installed Source adapter reads), `TARGET_GITIGNORED` (Story 5.6: a path the
  `init` plan writes is ignored by git; item `{code, count, path, consequence}` of the plan's `warnings`),
  `PROJECT_CONFIG_IGNORED` (Story 5.7: `verify --config` replaced the existing project `design.config.json`),
  `ADAPTER_UNUSABLE` and `HOST_NOT_AVAILABLE` (Story 5.8: `doctor` findings only; `ISSUES_FOUND`/`HEALTHY` are
  `doctor` status values, never Reason codes),
  `DUPLICATE_SKILL_SOURCE` (Story 8.4: `doctor` finding only), `DUPLICATE_INSTRUCTION_SOURCE` (Story 8.7: `doctor` finding only).
- Story 5.4 (AD-9): `UNKNOWN_APP_SCOPE` (`--app-scope` names no App scope of the config; `verify` and `context`) and
  `APP_SCOPE_OUT_OF_SCOPE` (`verify --app-scope` names an App scope declared `inScope: false`): `run`, `ERROR`, exit 2.
  `--release --app-scope` stays `INVALID_SCOPE`.
- Story 6.3 (AD-11): `file`-level codes without exit code: `PARSE_ERROR_RECOVERED`, `CLASS_EXPRESSION_UNANALYZED`
  (file `PARTIAL`), `ADAPTER_DEPENDENCY_MISSING` (file `NOT_RUN`); Story 6.9b: `SOURCE_FILE_REFUSED` (file `NOT_RUN`).
- Story 6.4 (AD-11): `TAILWIND_CLASS_UNRESOLVED` (`check`, `NOT_RUN`, no exit code): a Check is not run on one file
  holding a Tailwind class it cannot resolve; the run is at most `PARTIAL`.
- Story 6.7 (AD-11): `TAILWIND_CONFIG_UNRESOLVED` (`check`, `NOT_RUN`, no exit code): a file uses a class of a theme
  section some Tailwind config candidate of its App scope could not be read statically; at most `PARTIAL`.
- Story 6.9 (FR-25): `EXCEPTION_EXPIRED` (`run`, `FAIL`, exit 1; `RUN_CODE_EXITS` maps `FAIL` to exit 1) and
  `EXCEPTION_INVALID` (`run`, `ERROR`, exit 2), emitted by `verify` for the exception register.
- Story 7.4 (FR-52): `BASELINE_INVALID` (`run`, `ERROR`, exit 2): the Baseline file fails its schema (`baselineErrors`).
- Story 7.2 (AD-14): `TOKEN_UNRESOLVED` (`check`, `NOT_RUN`, no exit code): a token value a Check needs does not resolve.
- Story 7.3a (FR-57): `TOKEN_ROLE_UNMAPPED`, `TOKEN_THEME_UNDECLARED` (`check`, `NOT_RUN`, no exit code): a contrast
  pair role has no bridged token; a `tokenSources` selector redefines a token without being a declared theme/density.
- Story 3.3: `LOCK_MISSING` is only `verify --release` on a project without a Lock; a write command on a project
  that was never installed is `UNINITIALIZED`. Keep the two apart.
- Non-verify commands print `status: "ERROR"` for every error (even exit-4 codes such as
  `PIN_MISMATCH`); their exit code is the Reason code's (`UxuiError.exit_code`).
- Story 3.4a: the exit code comes from the status (PRD §3 table); the Reason code only picks 2 or 5 for
  `ERROR` and the EXC-003 carve-out (`exit_code("NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE", release=True)` is 0).
  A `run` code must agree with `status` (ValueError otherwise), except `ERROR`, which non-verify commands
  print for every error code. Verify prints `ERROR` for `INVALID_SCOPE` / `MISSING_CONFIG` (alpha.1: `FAIL`).
- Levels below `run`: `check` codes carry a Check status, `file` codes a `FileStatus` (`UNSUPPORTED`).
  Unchecked ones (`check` `NOT_RUN`, `file` `UNSUPPORTED`) lead to run `PARTIAL` or `NOT_RUN`
  (`run_reason_codes`); none ever sets the run exit code.
- Conformance gaps: `CONFORMANCE_GAP_CODES` (the seven `NO_NEW_ISSUES` codes) in enum order = `reasonCode`
  priority. Keep them together and in order; `EXCEPTIONS_ACTIVE` stays last.
- Story 3.4b: every verify Envelope carries `conformanceGaps` (schema in `envelope.py`; the gap `code` enum equals
  `CONFORMANCE_GAP_CODES`). The engine that fills it lives in `verify` (`verify.engine.aggregate_run`).

## Rule for new Reason codes

A story that emits a new Reason code has an AC line that adds the code to `ReasonCode` with its
`level`, status and — only for `run` codes — exit code, in the same change. Story 1.2a loaded only
the codes of alpha.1. Added since: `BROWSER_UNAVAILABLE` (`check`, `NOT_RUN`; Story 1.4), `RELEASE_VERSION_MISMATCH` (`run`, `ERROR`, exit 2; Story 1.5), `FRAMEWORK_DATA_MISSING` (`run`, `NOT_RUN`, exit 3; Story 1.6b), `WORKTREE_DIRTY` (`run`, `BLOCKED`, exit 4; Story 1.8), `NOT_A_FRAMEWORK_CHECKOUT` (`run`, `NOT_RUN`, exit 3; Story 1.8), `AMBIGUOUS_MANAGED_BLOCK` and `NON_UTF8_FILE` (`run`, `BLOCKED`, exit 4; Story 2.4), `STALE_PLAN` (`run`, `BLOCKED`, exit 4; Story 2.6a), `POSTCONDITION_FAILED` (`run`, `ERROR`, exit 5; Story 2.6b), `BACKUP_INTEGRITY_FAILED` (`run`, `BLOCKED`, exit 4; Story 2.6b), `LOCK_SYSTEM_ERROR` (`run`, `ERROR`, exit 5; Story 2.6c), `UNTRUSTED_JOURNAL` (`run`, `BLOCKED`, exit 4; Story 2.7). `WRITE_FAILED` (`run`, `BLOCKED`, exit 4). Story 3.4a: the verify codes `NO_SUPPORTED_FILES`, `REQUIRED_ADAPTER_EMPTY`, `TIMEOUT`, `NO_GIT`, `GIT_VERSION_UNSUPPORTED`, `RUNTIME_CHANGED_DURING_READ` (`run`, `NOT_RUN`, exit 3), `NO_CHANGED_FILES` (`run`, `N/A`, exit 0), `BASE_NOT_FOUND`, `CONFIG_INVALID` (`run`, `ERROR`, exit 2), `UNSUPPORTED_SOURCE_FILE` (`file`, `UNSUPPORTED`), `RULE_NOT_IN_RUNTIME` (`check`, `NOT_RUN`) and the seven gap codes (`run`, `NO_NEW_ISSUES`, exit 0); `INVALID_ARGUMENTS` (`run`, `ERROR`, exit 2; Story 4.3); `LOCK_MISSING`, `RUNTIME_UNSUPPORTED` (`run`, `BLOCKED`, exit 4) and `RUNTIME_OLDER_THAN_CLI` (`warning`; Stories 3.3, 3.6). Story 2.12: `CONFIG_IS_SOURCE` (`run`, `ERROR`, exit 2); `CONFIG_INVALID` now also for a config that is not a JSON object (lifecycle, `status`, `context`, verify). `ARCHIVE_UNSAFE_NAME`, `ARCHIVE_PATH_CONFLICT` (`run`, `BLOCKED`, exit 4; Story 2.11). Released codes are never renamed or removed. Unknown codes raise at
`UxuiError` construction, and `tests/test_kernel_invariants.py` fails on any literal code not in the enum.
Story 9.2: `TASK_HINT_NO_MATCH` (`run`, `ERROR`, exit 2; a Task hint matching no keyword, with `suggestions`).
Story 8.2: `WORKFLOW_CONTRACT_INVALID` (`run`, `ERROR`, exit 2): the Workflow contract fails the schema `hosts` owns.

## Version (AD-15, Story 1.5)

- Change the version only in `version.py`, then run `tools/stamp_version.py` and every other generator of
  `tools/generated-files.json`. Generators read `VERSION` from this barrel; `tools/common.py` only re-exports it.
- `tools/version-checklist.json` lists every file that must carry it; `tests/test_version_stamps.py` checks them.
- `uxui release build --version X` with X != `VERSION` stops with `RELEASE_VERSION_MISMATCH` before writing.

## Other rules

- Subprocesses start only from `kernel` with fixed argument lists, never through a shell.
- Writes go through `write_text` / `write_json` (temp file + fsync + `os.replace` + directory fsync, Story 2.7: `fsync_dir`).
- Files ≤ 300 lines; this file ≤ 150 lines.
