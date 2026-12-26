"""`uxui verify` run: SPEC §7 exit codes and full/changed/staged scoping (FR-05; Story 3.5: FR-11, AD-13).

Moved from `uxui_cli/verifier.py` (Story 3.1). Story 3.2 (AD-2, audit MV-01): the check runs in this
process with this package's engine (`verify_consumer`); the Runtime is read as data only, nothing in it is
executed or imported, and no process is started except `git` through `kernel`. The report is wrapped in the
Envelope; its `warnings` are added after every alpha.1 field (Story 6.3: `JS_SYNTAX_NOT_CHECKED` no longer cited). Story 3.3 (AD-4, AD-21): the
Runtime is `frameworkdata.open_runtime`'s verified bytes (`runtime_gate`), checked from a private snapshot.
Story 3.8 (AD-21): the run reads the Lock only through `open_runtime` (loaded once, re-read once after the bytes are
checked); `lockManifestSha256` comes from that Lock, and no Check opens a file under `vendor/rulebook/`.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from ..config import DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, PROJECT_CONFIG_FILE, convert_config, ensure_config_object, verify_git_timeout_seconds, verify_timeout_seconds
from ..frameworkdata import OpenedRuntime, TrustCatalog, open_runtime
from ..tokens import is_framework_token_file  # Story 6.9b: token files are not swept
from ..kernel import (CONFORMANCE_GAPS_FIELD, UnavailableError, UxuiError, attach_envelope_fields, env_info,
                      find_repo_root, load_json, parse_json, new_run_id, now_utc, safe_inside)

from .config_source import place_config_fields, resolve_config_source
from .consumer_scan import CHECKS_NOT_RUN, EXCLUDED_FILE_COUNT, SVG_ASSET_COUNT
from .consumer_report import ERROR_DETAIL_FIELDS, verify_consumer
from .sweep import SWEPT_FILE_COUNT  # Story 6.9b
from .deadline import run_with_deadline
from .class_results import TS_FILES_PREFILTERED, class_result_fields, place_class_fields
from .file_results import envelope_file_fields, put_file_fields_last
from .index_view import IndexView, index_view
from .describe import description_fields, measurement_fields, runtime_rule_count
from .outcome import PACKAGE_ENVELOPE_MODE, result_fields, run_error_envelope, run_outcome, scope_error_envelope
from .runtime_gate import RUNTIME_TRUST_FIELD, apply_runtime_fields, release_lock_refusal
from .release_scope import FULL_SCOPE, INVALID_SCOPE, release_scope_refusal
from .scope import NARROW_SCOPES, STAGED_SCOPE, ScopeSelection, project_root_field, resolve_scope
from .scope_select import NARROW_FIELDS
from .app_results import app_scope_fields, place_app_scope_fields, place_excluded_file_count
from .exceptions import EXCEPTIONS_APPLIED, INVALID_EXCEPTION_FIELD  # Story 6.9
from .run_selection import app_scope_refusal

# Verify gói runs in `release`, which `verify` may not import (AD-1): the composition root (`cli`)
# passes it in as a callable returning (Envelope, exit code). Story 1.2c.
PackageVerify = Callable[[], tuple[dict[str, Any], int]]

# Story 3.4a: alpha.1 text of the MISSING_CONFIG error; status, exit code and `reasonCode` never depend on it.
MISSING_CONFIG_MESSAGE = "Missing {config}; run `uxui init` first"
TIMEOUT_MESSAGE = "Verify did not finish within {seconds} s (verify.timeoutSeconds)"
# Story 3.5: `--base` names the base of a `changed`/`staged` Scope; a `full` run has none.
BASE_NEEDS_NARROW_MESSAGE = "--base applies to --scope changed or --scope staged only"
UNKNOWN_SCOPE_MESSAGE = "Unknown scope {scope!r}; use full, changed or staged"
# Story 3.5 (AD-5): every verify Envelope says which project root its status is about, relative to the git root.
PROJECT_ROOT_FIELD = "projectRoot"
# Envelope fields of a `changed`/`staged` run (the Scope file it checked), added after the Story 3.4b fields.
NARROW_COUNT_FIELDS = ("scopeFileCount", "changedFiles", "changedFilesOutsideAppScope", "issuesOutsideScope")


def run_verify(
    project_root: Path,
    *,
    scope: str = "full",
    release: bool = False,
    package_mode: bool = False,
    config_rel: str = "design.config.json",
    package_verify: PackageVerify | None = None,
    base: str | None = None,
    trust_catalog: TrustCatalog | None = None,
    app_scope: str | None = None,
    baseline_filter: bool = True,
) -> tuple[dict[str, Any], int]:
    """(Envelope, exit code) of one verify run. Story 3.4b: every Envelope has `conformanceGaps`, including the
    CLI error Envelope of an error that escapes the run (added to the error, which is re-raised unchanged).
    Story 3.5: every consumer Envelope (errors included) has `projectRoot`; before the config is read, its git call
    takes the default `verify.gitTimeoutSeconds`. The Envelope of Verify gói (`mode: package`) has none.
    Story 3.6: every consumer Envelope (errors included) describes the run (`describe.description_fields`).
    Story 3.3: every Envelope has `runtimeTrust` (`runtime_gate`; null for `--package`, which reads no project Runtime).
    `trust_catalog` is wiring from the console entry point (AD-4); None trusts no catalog entry.
    Story 5.4 (AD-9): `app_scope` (`--app-scope`) runs the Checks of that App scope only; every consumer Envelope
    (errors included) carries the App scope fields (`app_scope_fields`). Story 7.5a: `baseline_filter` False only
    for `uxui baseline`, which needs every current Issue (no verify command or MCP tool turns it off)."""
    rules_unchecked: list[int] = []  # `rulesNotStaticallyChecked`, once the Runtime's Rule index was read
    opened: list[OpenedRuntime] = []  # the Runtime the run read, once `open_runtime` trusted it
    try:
        envelope, code = _run_verify(project_root, scope=scope, release=release, package_mode=package_mode,
                                     config_rel=config_rel, package_verify=package_verify, base=base,
                                     rules_unchecked=rules_unchecked, opened=opened,
                                     catalog=trust_catalog or TrustCatalog(()), app_scope=app_scope,
                                     baseline_filter=baseline_filter)
    except Exception as e:
        attach_envelope_fields(e, {CONFORMANCE_GAPS_FIELD: [], PROJECT_ROOT_FIELD: _project_root(project_root),
                                   RUNTIME_TRUST_FIELD: None})
        raise
    envelope.setdefault(CONFORMANCE_GAPS_FIELD, [])  # Verify gói (`--package`) has no gap model
    if PROJECT_ROOT_FIELD not in envelope and envelope.get("mode") != PACKAGE_ENVELOPE_MODE:
        # Verify gói checks the Framework checkout, not a project: its own Envelope has no `projectRoot`.
        envelope[PROJECT_ROOT_FIELD] = _project_root(project_root)
    if envelope.get("mode") != PACKAGE_ENVELOPE_MODE:
        for key, value in description_fields(None, rules_unchecked[0] if rules_unchecked else None).items():
            envelope.setdefault(key, value)
        apply_runtime_fields(envelope, opened[0] if opened else None)
        place_app_scope_fields(envelope, app_scope)
        put_file_fields_last(envelope)  # Story 6.3: after the Story 5.4 fields
        place_excluded_file_count(envelope)  # Story 6.2
        place_class_fields(envelope)  # Story 6.4: last
        for key, empty in ((EXCEPTIONS_APPLIED, []), (INVALID_EXCEPTION_FIELD, None)):  # Story 6.9, after them
            envelope[key] = envelope.pop(key, empty)
        envelope[SWEPT_FILE_COUNT] = envelope.pop(SWEPT_FILE_COUNT, {})  # Story 6.9b, after them
        envelope[TS_FILES_PREFILTERED] = envelope.pop(TS_FILES_PREFILTERED, 0)  # Story 6.10a, after it
        envelope[SVG_ASSET_COUNT] = envelope.pop(SVG_ASSET_COUNT, None)  # Story 6.2 follow-up, after it
        for key, value in measurement_fields().items():  # Story 7.6a, after it
            envelope[key] = envelope.pop(key, value)
        place_config_fields(envelope, find_repo_root(project_root), config_rel)  # Story 5.7, after every other field
    else:
        envelope.setdefault(RUNTIME_TRUST_FIELD, None)  # Verify gói reads no project Runtime
    return envelope, code


def _project_root(project_root: Path, timeout: float = DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS) -> str | None:
    return project_root_field(find_repo_root(project_root), timeout)


def _run_verify(
    project_root: Path,
    *,
    scope: str,
    release: bool,
    package_mode: bool,
    config_rel: str,
    package_verify: PackageVerify | None,
    base: str | None,
    rules_unchecked: list[int],
    opened: list[OpenedRuntime],
    catalog: TrustCatalog,
    app_scope: str | None,
    baseline_filter: bool,
) -> tuple[dict[str, Any], int]:
    root = find_repo_root(project_root)

    if release:
        # Story 3.4a (AD-5): `--release` only with `--scope full` at the git root, before any project file is opened.
        # Story 5.4 (AD-5, AD-9): never with `--app-scope` either (`INVALID_SCOPE`).
        refusal = release_scope_refusal(root, scope, app_scope=app_scope)
        if refusal is not None:
            return scope_error_envelope(*refusal, scope=scope, release=release)

    if scope != FULL_SCOPE and scope not in NARROW_SCOPES:
        return scope_error_envelope(INVALID_SCOPE, UNKNOWN_SCOPE_MESSAGE.format(scope=scope), scope=scope, release=release)
    if base is not None and scope == FULL_SCOPE:
        return scope_error_envelope(INVALID_SCOPE, BASE_NEEDS_NARROW_MESSAGE, scope=scope, release=release)

    if package_mode:
        if package_verify is None:
            raise UnavailableError("Package verification is not wired into this entry point; run `uxui verify --package`")
        return package_verify()

    # Review H-5 (AD-13): a `staged` run reads the project from the index (config, governance files, link targets);
    # its git calls take the default `verify.gitTimeoutSeconds` until the staged config is read.
    view: IndexView | None = None
    if scope == STAGED_SCOPE:
        try:
            view = index_view(root, DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS)
        except UxuiError as e:  # NO_GIT, TIMEOUT
            return run_error_envelope(e.reason_code, str(e), scope=scope, release=release)
    # Story 5.7 (AD-9, AD-13): an external `--config` is read from disk as given (also in a staged run); the project
    # config through its fixed name, from the index in a staged run (an absolute or symlinked spelling is not external).
    source = resolve_config_source(root, config_rel)
    cfg_path = source.path if source.external else safe_inside(root, PROJECT_CONFIG_FILE)
    from_index = view is not None and not source.external
    if not (view.is_file(PROJECT_CONFIG_FILE) if view is not None and from_index else cfg_path.is_file()):
        # Story 3.4a: status ERROR (alpha.1 printed FAIL), exit 2 unchanged.
        return run_error_envelope("MISSING_CONFIG", MISSING_CONFIG_MESSAGE.format(config=config_rel), scope=scope, release=release)

    cfg = parse_json(view.read_text(PROJECT_CONFIG_FILE)) if view is not None and from_index else load_json(cfg_path)
    try:
        timeout = verify_timeout_seconds(ensure_config_object(cfg))  # Story 2.12 (LC-14): not an object -> exit 2
        git_timeout = verify_git_timeout_seconds(cfg)
        # Story 5.1 (AD-9): the load checks of every command (schema, App scopes, `paths`), in memory only;
        # `CONFIG_INVALID` names the keys in error (`configPaths`).
        converted = convert_config(cfg)[0]
    except UxuiError as e:
        return run_error_envelope(e.reason_code, str(e), scope=scope, release=release, fields=e.fields)
    if app_scope is not None:
        # Story 5.4 (AD-9): an unknown or `inScope: false` App scope is refused from the config alone, before any
        # project file (and any file of that App scope) is opened.
        refused = app_scope_refusal(converted, app_scope)
        if refused is not None:
            return run_error_envelope(*refused, scope=scope, release=release)
    if view is not None:
        view = replace(view, timeout=git_timeout)
    if release:
        # Story 3.3: `--release` certifies a pinned Runtime; config checks that need none come first.
        refusal = release_lock_refusal(root, cfg)
        if refusal is not None:
            return run_error_envelope(refusal.reason_code, str(refusal), scope=scope, release=release, fields=refusal.fields)

    # Story 3.3 (AD-4): the one gate to Runtime data. No Lock: the CLI's own payload, `packagePath` ignored.
    try:
        runtime = open_runtime(root, catalog)
    except UxuiError as e:  # PIN_MISMATCH, UNTRUSTED_RUNTIME, INCOMPLETE_TRANSACTION, RUNTIME_UNSUPPORTED, ...
        return run_error_envelope(e.reason_code, str(e), scope=scope, release=release)

    # Story 3.6: Rules of this Runtime that no `static` Check of `verify` declares (read once the Runtime is trusted).
    try:
        rules_unchecked.append(runtime_rule_count(runtime))
    except UxuiError as e:  # MISSING_RULE_INDEX
        return run_error_envelope(e.reason_code, str(e), scope=scope, release=release)
    opened.append(runtime)
    # Story 3.8 (AD-21): the Lock the Runtime bytes were checked against, from the same read; never read again here.
    lock = runtime.lock

    # Story 3.5 (AD-13): the Scope file of a `changed`/`staged` run, after the input and trust checks.
    selection: ScopeSelection | None = None
    if scope in NARROW_SCOPES:
        try:
            selection = resolve_scope(root, scope, base=base, timeout=git_timeout,
                                      index_file=view.index_file if view is not None else None)
        except UxuiError as e:  # NO_GIT, GIT_VERSION_UNSUPPORTED, TIMEOUT, BASE_NOT_FOUND
            return run_error_envelope(e.reason_code, str(e), scope=scope, release=release)

    run_id = new_run_id()
    # Story 3.2 (MV-01): the engine of this package, never a script found in the Runtime or the repo.
    # Story 3.4a: bounded by `verify.timeoutSeconds`; the CSS+HTML condition applies to `--scope full` only.
    with runtime.materialized() as snapshot:  # the verified bytes; never the project's own tree (AD-4)
        finished, report = run_with_deadline(
            lambda: verify_consumer(root, config_rel, release, framework_root=snapshot, selection=selection,
                                   git_timeout=git_timeout, view=view, app_scope=app_scope,
                                   token_file=lambda rel, data: is_framework_token_file(  # git may check out CRLF
                                       rel, data.replace(b"\r\n", b"\n"), runtime),
                                   runtime_digest=runtime.digest, baseline_filter=baseline_filter),
            timeout)
    if not finished or report is None:
        return run_error_envelope("TIMEOUT", TIMEOUT_MESSAGE.format(seconds=timeout), scope=scope, release=release)
    raw = report

    # Story 3.4a (MV-15): a `run` error code decides the status from the enum; Story 3.4b: every other report goes
    # through the engine (files, Issues, conformance gaps); Story 3.5: a narrow run adds `SCOPE_EXCLUDED`.
    # The exit code comes from that status only.
    outcome = run_outcome(raw, len(raw.get("issues", [])))
    reason_code = outcome.reason_code
    code = outcome.exit_code(release)
    raw_status = outcome.status.value
    narrow = raw.get(NARROW_FIELDS) or {}

    envelope = {
        "runId": run_id,
        "mode": "consumer",
        "scope": scope,
        "release": release,
        "certifiesFullRepo": scope == "full" and release and raw_status == "PASS",
        # Story 3.5 (AD-5): relative to the git root (`.` at the git root, null without git); was the absolute path.
        PROJECT_ROOT_FIELD: project_root_field(root, git_timeout),
        "runtimeRoot": str(runtime.source),
        "runtimeVersion": runtime.version,  # Story 3.6: the Runtime used (alpha.1: the CLI version)
        # Story 2.12 (AD-9): from the Lock only; a repo without one has no Pin (its `packageManifestSha256` is ignored).
        "lockManifestSha256": lock.get("manifestSha256") if lock else None,
        "status": raw_status,
        "exitCode": code,
        "checkedFiles": raw.get("files", []),
        "issues": raw.get("issues", []),
        "acceptedRisks": raw.get("acceptedRisks", []),
        "error": raw.get("error"),
        "support": raw.get("support", {}),
        "environment": env_info(),
        "timestamp": now_utc(),
        # Story 3.1: added after every alpha.1 field (AD-5: the Envelope only adds fields).
        "warnings": raw.get("warnings", []),
        # Story 3.4a: the run Reason code (null for a run decided by its Issues alone) and the files no adapter checks.
        "reasonCode": reason_code,
        "unsupportedFiles": raw.get("unsupportedFiles", []),
        # Story 3.4b: every cited code and the conformance gaps (empty when none; a run with a gap is never PASS).
        **result_fields(outcome),
        # Story 6.3 (AD-11): files checked only in part or not run because of their Source adapter (moved last by
        # `put_file_fields_last`).
        **envelope_file_fields(raw),
        **class_result_fields(raw),  # Story 6.4 (moved last by `place_class_fields`)
        # Stories 7.1a, 7.4: every entry of an invalid Token bridge / Baseline (`*_INVALID`).
        **{k: raw[k] for k in ERROR_DETAIL_FIELDS if k in raw},
    }
    if selection is not None:
        # Story 3.5: the Scope file this run checked; its status says nothing about files outside it.
        # Counts are null when the scan stopped before the Scope file was applied (e.g. CONFIG_INVALID).
        envelope.update({"base": selection.base, "baseRef": selection.base_ref,
                         **{k: narrow.get(k) for k in NARROW_COUNT_FIELDS}})
    # Story 3.6: what this run checked, by Source adapter and Check, after every earlier field.
    envelope.update(description_fields(raw.get("files", []), rules_unchecked[0], raw,
                                       [c["checkId"] for c in raw.get(CHECKS_NOT_RUN, [])]))
    # Story 5.4 (AD-5, AD-9): the App scope fields, after every earlier field.
    envelope.update(app_scope_fields(app_scope, raw, outcome))
    envelope[EXCLUDED_FILE_COUNT] = raw.get(EXCLUDED_FILE_COUNT)  # Story 6.2 (moved last by `run_verify`)
    # Story 6.9 (FR-25): places each live register entry accepted (`[{id, count}]`), the entry of `EXCEPTION_INVALID`.
    envelope[EXCEPTIONS_APPLIED] = raw.get(EXCEPTIONS_APPLIED, [])
    envelope[INVALID_EXCEPTION_FIELD] = raw.get(INVALID_EXCEPTION_FIELD)
    envelope[SWEPT_FILE_COUNT] = dict(raw.get(SWEPT_FILE_COUNT, {}))  # Story 6.9b: swept files by suffix
    envelope[TS_FILES_PREFILTERED] = raw.get(TS_FILES_PREFILTERED, 0)  # Story 6.10a: `.ts` pre-filter count
    envelope[SVG_ASSET_COUNT] = raw.get(SVG_ASSET_COUNT)  # Story 6.2 follow-up: standalone `.svg` assets
    envelope.update(measurement_fields(raw))  # Story 7.6a: cache state, per-theme pairs, file code sources
    return envelope, code
