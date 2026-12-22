"""Reason code enum (AD-5): every code declares its `level`; `run` codes carry one status and one exit code.

Rule (see CLAUDE.md): the story that first emits a new code adds it here in the same change,
with `level`, status and (only for `run`) exit code. Released codes are never renamed or removed.
"""
from __future__ import annotations

from enum import Enum

from .exit_codes import EXIT_CONFLICT, EXIT_FINDINGS, EXIT_INTERNAL, EXIT_INVALID, EXIT_OK, EXIT_UNAVAILABLE
from .statuses import RUN_CODE_EXITS, STATUS_FOR_RUN_EXIT, FileStatus, Level, Status

__all__ = ["CONFORMANCE_GAP_CODES", "RUN_CODE_EXITS", "STATUS_FOR_RUN_EXIT", "FileStatus", "Level", "ReasonCode",
           "Status", "is_reason_code", "reason"]


_RUN = Level.RUN
_E, _N, _B = Status.ERROR, Status.NOT_RUN, Status.BLOCKED
_NNI = Status.NO_NEW_ISSUES


class ReasonCode(Enum):
    """Value = (code, level, status, exit code). The code string equals the member name."""

    # Generic error classes of alpha.1 (default code of each UxuiError subclass).
    INTERNAL_ERROR = ("INTERNAL_ERROR", _RUN, _E, EXIT_INTERNAL)
    INVALID_INPUT = ("INVALID_INPUT", _RUN, _E, EXIT_INVALID)
    DEPENDENCY_UNAVAILABLE = ("DEPENDENCY_UNAVAILABLE", _RUN, _N, EXIT_UNAVAILABLE)
    CONFLICT_OR_TRUST_FAILURE = ("CONFLICT_OR_TRUST_FAILURE", _RUN, _B, EXIT_CONFLICT)
    # Input errors (exit 2).
    DUPLICATE_JSON_KEY = ("DUPLICATE_JSON_KEY", _RUN, _E, EXIT_INVALID)
    INVALID_JSON = ("INVALID_JSON", _RUN, _E, EXIT_INVALID)
    INVALID_SEMVER = ("INVALID_SEMVER", _RUN, _E, EXIT_INVALID)
    MISSING_PATH = ("MISSING_PATH", _RUN, _E, EXIT_INVALID)
    MISSING_RULE_INDEX = ("MISSING_RULE_INDEX", _RUN, _E, EXIT_INVALID)
    UNSUPPORTED_SCHEMA = ("UNSUPPORTED_SCHEMA", _RUN, _E, EXIT_INVALID)
    INVALID_SCOPE = ("INVALID_SCOPE", _RUN, _E, EXIT_INVALID)
    MISSING_CONFIG = ("MISSING_CONFIG", _RUN, _E, EXIT_INVALID)
    UNINITIALIZED = ("UNINITIALIZED", _RUN, _E, EXIT_INVALID)
    # MCP tool arguments that break the published `inputSchema` (Story 4.3).
    INVALID_ARGUMENTS = ("INVALID_ARGUMENTS", _RUN, _E, EXIT_INVALID)
    # Story 9.2 (FR-26; SA-01, E2E-04): a Task hint that matches no keyword of the `rules` table. The error lists
    # the closest keywords in `suggestions`. A blank hint is no Task hint (no filter), never this code.
    TASK_HINT_NO_MATCH = ("TASK_HINT_NO_MATCH", _RUN, _E, EXIT_INVALID)
    # alpha.1 raised these through the base UxuiError, i.e. exit 5 (MCP only).
    # Story 6.8: PATH_BOUNDARY_DENIED is now a CLI contract (`tokens export --out`): ERROR, exit 2 (CHANGELOG).
    PATH_BOUNDARY_DENIED = ("PATH_BOUNDARY_DENIED", _RUN, _E, EXIT_INVALID)
    UNKNOWN_RESOURCE = ("UNKNOWN_RESOURCE", _RUN, _E, EXIT_INTERNAL)
    # Missing preconditions (exit 3).
    MISSING_VERIFIER = ("MISSING_VERIFIER", _RUN, _N, EXIT_UNAVAILABLE)
    # Trust failures and conflicts (exit 4).
    PATH_TRAVERSAL = ("PATH_TRAVERSAL", _RUN, _B, EXIT_CONFLICT)
    SYMLINK_FORBIDDEN = ("SYMLINK_FORBIDDEN", _RUN, _B, EXIT_CONFLICT)
    API_INCOMPATIBLE = ("API_INCOMPATIBLE", _RUN, _B, EXIT_CONFLICT)
    PIN_MISMATCH = ("PIN_MISMATCH", _RUN, _B, EXIT_CONFLICT)
    INCOMPLETE_TRANSACTION = ("INCOMPLETE_TRANSACTION", _RUN, _B, EXIT_CONFLICT)
    CONCURRENT_LOCK = ("CONCURRENT_LOCK", _RUN, _B, EXIT_CONFLICT)
    ARTIFACT_DIGEST_MISMATCH = ("ARTIFACT_DIGEST_MISMATCH", _RUN, _B, EXIT_CONFLICT)
    MALFORMED_ARCHIVE = ("MALFORMED_ARCHIVE", _RUN, _B, EXIT_CONFLICT)
    CORRUPT_ARCHIVE = ("CORRUPT_ARCHIVE", _RUN, _B, EXIT_CONFLICT)
    ARCHIVE_LIMIT_EXCEEDED = ("ARCHIVE_LIMIT_EXCEEDED", _RUN, _B, EXIT_CONFLICT)
    ARCHIVE_PATH_TRAVERSAL = ("ARCHIVE_PATH_TRAVERSAL", _RUN, _B, EXIT_CONFLICT)
    ARCHIVE_SYMLINK = ("ARCHIVE_SYMLINK", _RUN, _B, EXIT_CONFLICT)
    ARCHIVE_DUPLICATE_CASEFOLD = ("ARCHIVE_DUPLICATE_CASEFOLD", _RUN, _B, EXIT_CONFLICT)
    ARCHIVE_ZIP_BOMB = ("ARCHIVE_ZIP_BOMB", _RUN, _B, EXIT_CONFLICT)
    # Story 2.11 (FR-7, FR-9; LC-14, LC-16): member names unsafe on some OS; a member both file and directory.
    ARCHIVE_UNSAFE_NAME = ("ARCHIVE_UNSAFE_NAME", _RUN, _B, EXIT_CONFLICT)
    ARCHIVE_PATH_CONFLICT = ("ARCHIVE_PATH_CONFLICT", _RUN, _B, EXIT_CONFLICT)
    MISSING_MANIFEST = ("MISSING_MANIFEST", _RUN, _B, EXIT_CONFLICT)
    MALFORMED_MANIFEST = ("MALFORMED_MANIFEST", _RUN, _B, EXIT_CONFLICT)
    WRONG_DISTRIBUTION_KIND = ("WRONG_DISTRIBUTION_KIND", _RUN, _B, EXIT_CONFLICT)
    MANIFEST_MISMATCH = ("MANIFEST_MISMATCH", _RUN, _B, EXIT_CONFLICT)
    UNMANAGED_COLLISION = ("UNMANAGED_COLLISION", _RUN, _B, EXIT_CONFLICT)
    MODIFIED_MANAGED_FILE = ("MODIFIED_MANAGED_FILE", _RUN, _B, EXIT_CONFLICT)
    MODIFIED_MANAGED_BLOCK = ("MODIFIED_MANAGED_BLOCK", _RUN, _B, EXIT_CONFLICT)
    VERSION_MISMATCH = ("VERSION_MISMATCH", _RUN, _B, EXIT_CONFLICT)
    DOWNGRADE_REFUSED = ("DOWNGRADE_REFUSED", _RUN, _B, EXIT_CONFLICT)
    MAJOR_UPGRADE_REFUSED = ("MAJOR_UPGRADE_REFUSED", _RUN, _B, EXIT_CONFLICT)
    CHANNEL_EXCLUDED = ("CHANNEL_EXCLUDED", _RUN, _B, EXIT_CONFLICT)
    BACKUP_NOT_FOUND = ("BACKUP_NOT_FOUND", _RUN, _B, EXIT_CONFLICT)
    ROLLBACK_CONFIG_CONFLICT = ("ROLLBACK_CONFIG_CONFLICT", _RUN, _B, EXIT_CONFLICT)
    # alpha.1 doctor-only findings; as run codes they are consistency conflicts (exit 4).
    MANAGED_MODIFIED = ("MANAGED_MODIFIED", _RUN, _B, EXIT_CONFLICT)
    MANAGED_MISSING = ("MANAGED_MISSING", _RUN, _B, EXIT_CONFLICT)
    # Story 8.4 (FR-31, SA-13): a `doctor` finding only (a Host reads one Skill in two directories); warning level,
    # no status, no exit code. alpha.1 name kept.
    DUPLICATE_SKILL_SOURCE = ("DUPLICATE_SKILL_SOURCE", Level.WARNING, None, None)
    # Story 8.7 (FR-32, SA-14): a `doctor` finding only (a Host reads the Managed block in two instruction files);
    # warning level, no status, no exit code.
    DUPLICATE_INSTRUCTION_SOURCE = ("DUPLICATE_INSTRUCTION_SOURCE", Level.WARNING, None, None)
    # Check-level codes (no exit code). Story 1.4: a browser/negative regression case needing Chromium on a machine
    # without it. Never PASS; the suite aggregates to NOT_RUN (exit 3 from that status).
    BROWSER_UNAVAILABLE = ("BROWSER_UNAVAILABLE", Level.CHECK, _N, None)
    # Warning-only codes (no status, no exit code).
    # Story 3.1 (FR-10, AD-2): consumer verify no longer runs Node on JS files; `warnings` counts the selected
    # `.js`/`.mjs` files whose syntax was not checked. The run status never depends on Node. Story 6.3: no longer
    # emitted (the JSX/TSX adapter parses those files; a syntax error is `PARSE_ERROR_RECOVERED`); kept, released.
    JS_SYNTAX_NOT_CHECKED = ("JS_SYNTAX_NOT_CHECKED", Level.WARNING, None, None)
    # Story 1.5: `uxui release build --version X` with X != kernel VERSION (exit 2; `install` keeps VERSION_MISMATCH).
    RELEASE_VERSION_MISMATCH = ("RELEASE_VERSION_MISMATCH", _RUN, _E, EXIT_INVALID)
    # Story 1.6b (AD-3): `uxui_cli/_data/runtime` (the Runtime payload bundled with the CLI install) is
    # missing or empty, so a command that needs Framework data cannot run. Message names the rebuild command.
    FRAMEWORK_DATA_MISSING = ("FRAMEWORK_DATA_MISSING", _RUN, _N, EXIT_UNAVAILABLE)
    # Story 1.8 (FR-16, AD-18): `uxui release build` on a dirty work tree without `--allow-dirty`. Nothing written.
    WORKTREE_DIRTY = ("WORKTREE_DIRTY", _RUN, _B, EXIT_CONFLICT)
    # Story 1.8: `uxui release build` from a CLI install that is not a git checkout of the Framework
    # (wheel install, or a source tree without git). No ZIP is built.
    NOT_A_FRAMEWORK_CHECKOUT = ("NOT_A_FRAMEWORK_CHECKOUT", _RUN, _N, EXIT_UNAVAILABLE)
    # Story 2.4 (FR-1, FR-9, AD-8): a Host instruction file holds a number of `uxui-core` marker pairs other
    # than 0 or 1 (a stray marker, or two pairs). No write command touches it.
    AMBIGUOUS_MANAGED_BLOCK = ("AMBIGUOUS_MANAGED_BLOCK", _RUN, _B, EXIT_CONFLICT)
    # Story 2.4 (FR-9, LC-14): a Host instruction file a write command must read is not UTF-8 (alpha.1: exit 5).
    NON_UTF8_FILE = ("NON_UTF8_FILE", _RUN, _B, EXIT_CONFLICT)
    # Story 2.6a (FR-3, FR-5, AD-6, LC-03): the state re-read under the project lock differs from the snapshot
    # the plan was made on (another Transaction committed in between). Nothing outside `.uxui/transactions/` is written.
    STALE_PLAN = ("STALE_PLAN", _RUN, _B, EXIT_CONFLICT)
    # Story 2.6b (FR-3, AD-6, LC-03): after the files are written, the Runtime on disk does not match the Pin of the
    # Lock about to be written, or a `managed` entry of the new Ownership manifest does not match its file. The
    # Transaction rolls back to its preimages; the old Lock is kept. A defect of the write itself, not of the input.
    POSTCONDITION_FAILED = ("POSTCONDITION_FAILED", _RUN, _E, EXIT_INTERNAL)
    # Story 2.6b (FR-3, LC-03): the Backup slot `rollback --to X` would use holds a Runtime that does not match the Pin
    # of the slot's own Lock. The slot is not used; nothing is written (dry-run and apply).
    BACKUP_INTEGRITY_FAILED = ("BACKUP_INTEGRITY_FAILED", _RUN, _B, EXIT_CONFLICT)
    # Story 2.6c (FR-9, LC-19): taking the project lock failed with an OS error that is not lock contention (on
    # Windows an errno of `msvcrt.locking` other than EACCES/EDEADLK). No retry; the Envelope names the errno.
    # Not `CONCURRENT_LOCK`: no other process holds the lock.
    LOCK_SYSTEM_ERROR = ("LOCK_SYSTEM_ERROR", _RUN, _E, EXIT_INTERNAL)
    # A write command could not write a project path (no permission, read-only or full disk). Not a CLI defect: the
    # Envelope names the path, and what the command had changed was rolled back.
    WRITE_FAILED = ("WRITE_FAILED", _RUN, _B, EXIT_CONFLICT)
    # Story 2.7 (FR-5, AD-7, LC-05): the open Journal fails its JSON Schema, lists a path outside the Framework zone
    # (AD-8, derived without reading the Journal or the Transaction directory), or claims saved preimages without the
    # `pre-<txId>/.complete` marker (or with preimages that do not match it). Recovery touches nothing.
    UNTRUSTED_JOURNAL = ("UNTRUSTED_JOURNAL", _RUN, _B, EXIT_CONFLICT)
    # Story 3.4a (FR-12, AD-5, MV-15): verify Reason codes. `PIN_MISMATCH`, `INCOMPLETE_TRANSACTION`,
    # `INVALID_SCOPE`, `MISSING_CONFIG` and `INTERNAL_ERROR` are declared above (alpha.1).
    # Run cannot check anything (exit 3): empty `sourceRoots`; `--scope full` with no CSS or no HTML file;
    # verify timeout (`verify.timeoutSeconds`); git present but failing; git too old; Runtime changed mid-read.
    NO_SUPPORTED_FILES = ("NO_SUPPORTED_FILES", _RUN, _N, EXIT_UNAVAILABLE)
    REQUIRED_ADAPTER_EMPTY = ("REQUIRED_ADAPTER_EMPTY", _RUN, _N, EXIT_UNAVAILABLE)
    TIMEOUT = ("TIMEOUT", _RUN, _N, EXIT_UNAVAILABLE)
    NO_GIT = ("NO_GIT", _RUN, _N, EXIT_UNAVAILABLE)
    GIT_VERSION_UNSUPPORTED = ("GIT_VERSION_UNSUPPORTED", _RUN, _N, EXIT_UNAVAILABLE)
    RUNTIME_CHANGED_DURING_READ = ("RUNTIME_CHANGED_DURING_READ", _RUN, _N, EXIT_UNAVAILABLE)
    # `--scope changed`/`staged` with an empty Scope file: nothing to check (exit 0).
    NO_CHANGED_FILES = ("NO_CHANGED_FILES", _RUN, Status.NA, EXIT_OK)
    # Input errors of verify (exit 2): base ref of `--scope changed` not found; invalid `design.config.json`.
    BASE_NOT_FOUND = ("BASE_NOT_FOUND", _RUN, _E, EXIT_INVALID)
    CONFIG_INVALID = ("CONFIG_INVALID", _RUN, _E, EXIT_INVALID)
    # File level: a selected source file no Source adapter checks (file status `UNSUPPORTED`, no exit code).
    UNSUPPORTED_SOURCE_FILE = ("UNSUPPORTED_SOURCE_FILE", Level.FILE, FileStatus.UNSUPPORTED, None)
    # Story 6.3 (FR-22, AD-11), file level, no exit code: a JS/TS file `tree-sitter` parsed with a recovered syntax
    # error, or one with a class/style expression the JSX adapter cannot read statically, is only partly checked
    # (file `PARTIAL`: the run is at most `PARTIAL`); a file whose Source adapter's parser cannot be loaded, or (6.9b)
    # that the sweep refuses (symlink, outside the root, not a regular file, too large, too long a line), is `NOT_RUN`.
    PARSE_ERROR_RECOVERED = ("PARSE_ERROR_RECOVERED", Level.FILE, Status.PARTIAL, None)
    CLASS_EXPRESSION_UNANALYZED = ("CLASS_EXPRESSION_UNANALYZED", Level.FILE, Status.PARTIAL, None)
    ADAPTER_DEPENDENCY_MISSING = ("ADAPTER_DEPENDENCY_MISSING", Level.FILE, _N, None)
    SOURCE_FILE_REFUSED = ("SOURCE_FILE_REFUSED", Level.FILE, _N, None)
    # Check level: a Rule the Check needs is not in the pinned Runtime (Check `NOT_RUN`, no exit code).
    # Registered here so the engine tests of Story 3.4b have a real `check` code; Story 6.1 first emits it.
    RULE_NOT_IN_RUNTIME = ("RULE_NOT_IN_RUNTIME", Level.CHECK, _N, None)
    # Check level, no exit code, the Check `NOT_RUN` there, the run at most `PARTIAL`: a Tailwind class (6.4, FR-22) or
    # config value (6.7, FR-23) the static resolver cannot give (`bg-primary`, a call, a spread; AD-11).
    TAILWIND_CLASS_UNRESOLVED = ("TAILWIND_CLASS_UNRESOLVED", Level.CHECK, _N, None)
    TAILWIND_CONFIG_UNRESOLVED = ("TAILWIND_CONFIG_UNRESOLVED", Level.CHECK, _N, None)
    # Stories 7.2/7.3a (FR-51, FR-57; AD-14): token value unresolved; contrast pair role unmapped; undeclared theme.
    TOKEN_UNRESOLVED = ("TOKEN_UNRESOLVED", Level.CHECK, _N, None)
    TOKEN_ROLE_UNMAPPED = ("TOKEN_ROLE_UNMAPPED", Level.CHECK, _N, None)
    TOKEN_THEME_UNDECLARED = ("TOKEN_THEME_UNDECLARED", Level.CHECK, _N, None)
    # Story 2.10b (FR-4, FR-10, AD-4): the Runtime digest is not in the Trust catalog and differs from the CLI
    # install's own payload. `init`, `install`, `update` write nothing unless `--allow-untrusted-runtime`.
    UNTRUSTED_RUNTIME = ("UNTRUSTED_RUNTIME", _RUN, _B, EXIT_CONFLICT)
    # Story 2.10a (FR-4, AD-20, LC-04): `init`/`install` on a repo whose installed Runtime is newer than this CLI
    # install. Checked before `DOWNGRADE_REFUSED` (and wins over it); nothing is written.
    CLI_OLDER_THAN_RUNTIME = ("CLI_OLDER_THAN_RUNTIME", _RUN, _B, EXIT_CONFLICT)
    # Story 2.12 (FR-8, AD-9, LC-11, LC-13): `design.config.json` exists and is the only source of Hosts and Channel;
    # `init`/`install --agents` or `init`/`update --channel` is refused, nothing written. The error names the key to edit.
    CONFIG_IS_SOURCE = ("CONFIG_IS_SOURCE", _RUN, _E, EXIT_INVALID)
    # Story 3.3 (FR-10, AD-4): `verify --release` on a project without a Lock (no pinned Runtime to certify against).
    # A write command on an uninstalled directory uses `UNINITIALIZED` instead.
    LOCK_MISSING = ("LOCK_MISSING", _RUN, _B, EXIT_CONFLICT)
    # Story 3.6 (FR-12, AD-5, AD-20): the pinned Runtime is older than `kernel.MIN_SUPPORTED_RUNTIME`.
    RUNTIME_UNSUPPORTED = ("RUNTIME_UNSUPPORTED", _RUN, _B, EXIT_CONFLICT)
    # Story 3.6: the pinned Runtime is older than the Runtime bundled with this CLI install (warning only).
    RUNTIME_OLDER_THAN_CLI = ("RUNTIME_OLDER_THAN_CLI", Level.WARNING, None, None)
    # Story 5.4 (FR-53; AD-9): `verify --app-scope` / `context --app-scope` with a name no App scope of the config has;
    # `verify --app-scope` naming an App scope declared `inScope: false` (refused before any of its files is opened).
    UNKNOWN_APP_SCOPE = ("UNKNOWN_APP_SCOPE", _RUN, _E, EXIT_INVALID)
    APP_SCOPE_OUT_OF_SCOPE = ("APP_SCOPE_OUT_OF_SCOPE", _RUN, _E, EXIT_INVALID)
    # Story 5.3 (FR-24; audit E2E-03): `init` proposes an App scope holding File UI that no installed Source adapter
    # reads (warning only; the Envelope names the App scope, the suffixes and the missing Source adapter).
    SOURCE_ADAPTER_MISSING = ("SOURCE_ADAPTER_MISSING", Level.WARNING, None, None)
    # Story 5.6 (FR-55; audit TR-18): a path `init` plans to write is ignored by git (`git check-ignore`), so it does
    # not travel with the repo (warning only: an item of the plan's `warnings`, no status, no exit code).
    TARGET_GITIGNORED = ("TARGET_GITIGNORED", Level.WARNING, None, None)
    # Story 5.7 (FR-55; AD-9): `verify --config` names a file other than the project's own `design.config.json`, which
    # exists and is not read (warning only: item `{code, count, path}` of `warnings`; the run carries EXTERNAL_CONFIG).
    PROJECT_CONFIG_IGNORED = ("PROJECT_CONFIG_IGNORED", Level.WARNING, None, None)
    # Story 5.8 (FR-24; audit E2E-03): `doctor` findings only (no verify status, no exit code; `doctor` keeps its
    # alpha.1 `ISSUES_FOUND` and exit): a Source adapter of an App scope reads none of its File UI; a Host of
    # `agentIntegration.hosts` whose CLI is not on PATH.
    ADAPTER_UNUSABLE = ("ADAPTER_UNUSABLE", Level.WARNING, None, None)
    HOST_NOT_AVAILABLE = ("HOST_NOT_AVAILABLE", Level.WARNING, None, None)
    # Story 8.2 (FR-56, AD-15, AD-22): `workflows/workflow-contracts.json` does not match the JSON Schema `hosts`
    # owns (or names a Skill twice). The Skill and Host adapter generators stop before writing anything.
    WORKFLOW_CONTRACT_INVALID = ("WORKFLOW_CONTRACT_INVALID", _RUN, _E, EXIT_INVALID)
    # Story 8.6 (FR-28, AD-2, SA-02): no step of the `uxui` CLI resolution order (`hosts.CLI_RESOLUTION_ORDER`) gives a
    # CLI outside the project and its git root, or `uxui mcp` runs from a CLI inside them. `uxui mcp` exits 3 with it;
    # the Claude Code launcher exits with the same value; `doctor` only names it in a finding (AD-5).
    CLI_NOT_RESOLVABLE = ("CLI_NOT_RESOLVABLE", _RUN, _N, EXIT_UNAVAILABLE)
    # Story 6.9 (FR-25, AD-5, Rule EXC-002): an exception register entry past its `expires` (an Issue naming it, run
    # FAIL, exit 1); an entry breaking a register condition (`verify.exceptions`; the run stops, ERROR, exit 2).
    EXCEPTION_EXPIRED = ("EXCEPTION_EXPIRED", _RUN, Status.FAIL, EXIT_FINDINGS)
    EXCEPTION_INVALID = ("EXCEPTION_INVALID", _RUN, _E, EXIT_INVALID)
    # Story 7.1a (AD-14, AD-22): an invalid Token bridge (every entry in error in `tokenBridgeErrors`).
    TOKEN_BRIDGE_INVALID = ("TOKEN_BRIDGE_INVALID", _RUN, _E, EXIT_INVALID)
    # Story 7.4 (FR-52; AD-12, AD-22): a Baseline file failing its schema (every entry in `baselineErrors`).
    BASELINE_INVALID = ("BASELINE_INVALID", _RUN, _E, EXIT_INVALID)
    # The seven conformance gaps (AD-5): run `NO_NEW_ISSUES`, exit 0 (1 with --release; 0 when
    # `EXCEPTIONS_ACTIVE` is the only gap, Rule EXC-003). Declaration order IS the `reasonCode` priority:
    # keep these seven together, in this order. Emitted by Stories 3.4b, 3.5 and R2 (5.4, 5.5, 5.7, 6.2, 7.1a, 7.5a).
    EXTERNAL_CONFIG = ("EXTERNAL_CONFIG", _RUN, _NNI, EXIT_OK)
    CHECKS_DISABLED = ("CHECKS_DISABLED", _RUN, _NNI, EXIT_OK)
    SCOPE_EXCLUDED = ("SCOPE_EXCLUDED", _RUN, _NNI, EXIT_OK)
    TOKEN_BRIDGE_UNAPPROVED = ("TOKEN_BRIDGE_UNAPPROVED", _RUN, _NNI, EXIT_OK)
    TOKEN_BRIDGE_ACTIVE = ("TOKEN_BRIDGE_ACTIVE", _RUN, _NNI, EXIT_OK)
    BASELINE_NOT_EMPTY = ("BASELINE_NOT_EMPTY", _RUN, _NNI, EXIT_OK)
    EXCEPTIONS_ACTIVE = ("EXCEPTIONS_ACTIVE", _RUN, _NNI, EXIT_OK)

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def level(self) -> Level:
        return self.value[1]

    @property
    def status(self) -> Status | FileStatus | None:
        return self.value[2]

    @property
    def exit_code(self) -> int | None:
        return self.value[3]


_BY_CODE: dict[str, ReasonCode] = {m.code: m for m in ReasonCode}


def reason(code: str | ReasonCode) -> ReasonCode:
    """Look up a Reason code by its string; unknown codes raise ValueError."""
    if isinstance(code, ReasonCode):
        return code
    try:
        return _BY_CODE[code]
    except KeyError:
        raise ValueError(f"Unknown reason code: {code!r}") from None


def is_reason_code(code: str) -> bool:
    return code in _BY_CODE


# Story 3.4a: the conformance gap codes, in `reasonCode` priority order (read from the enum, AD-5).
CONFORMANCE_GAP_CODES: tuple[str, ...] = tuple(m.code for m in ReasonCode if m.status is Status.NO_NEW_ISSUES)
