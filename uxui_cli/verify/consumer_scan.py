"""Consumer verify service: select authored files, run the CSS and HTML checks, report (Story 3.1).

Moved from alpha.1 `tools/lint_consumer.py:scan` and the consumer branch of `tools/verify.py`. One
behavior change (AD-2): `.js`/`.mjs` files are still selected but no longer handed to Node for a syntax check.
Story 6.3 (AD-11): the JSX/TSX Source adapter reads `.tsx`, `.jsx`, `.js`, `.mjs`, `.cjs` (`JS_SYNTAX_NOT_CHECKED`
is no longer cited); a file it reads only in part is listed in `partialFiles`, one whose parser cannot be loaded in
`notRunFiles` (`file_results`).
Story 6.2 (FR-21): each file goes to the Source adapter its App scope enables for its suffix; a File UI none reads is
listed in `unsupportedFiles` (file status `UNSUPPORTED`) and the other files are still checked (no alpha.1 `NOT RUN`
for the whole run), and a `--scope full` run no longer needs both a CSS and an HTML file.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..kernel import FileStatus, InvalidError, UnavailableError, UxuiError, load_json
from ..config import (DEFAULT_STRUCTURAL_VALUES, DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, PROJECT_CONFIG_FILE,
                      class_merge_functions, structural_values, svg_asset_count, verify_workers)
from ..frameworkdata import RULE_INDEX_FILE
from ..tokens import css_name, get_base

from .adapters import FACT_KINDS_BY_SUFFIX, SourceAdapter, css_facts, html_facts, jsx_facts
from .checks import CSS_CHECK_ID, DESIGN_RULE_ID, runnable_checks, runtime_rule_ids
from .class_results import (TS_FILES_PREFILTERED, TS_FILES_SCANNED, UNRESOLVED_TAILWIND_CLASSES, configured_adapters,
                            ts_files_scanned)
from .config_source import external_config_detail
from .consumer_config import CONFIG_INVALID, exception_file_ok, validate_consumer_config
from .css_literals import structural_keys
from .exceptions import (Register, apply_exceptions, check_rules,
                         exception_report, expired_issues, run_register)
from .disabled_checks import CHECKS_RAN, DISABLED_CHECKS, ran_in_registry_order, selected_disabled
from .file_kinds import CSS_EXT, HTM_EXT, HTML_EXT, JSX_EXT, TS_EXT, UNSUPPORTED_EXT  # noqa: F401  (re-exported by the barrel)
from .file_results import file_result_fields, not_run_entry, refused_entries
from .fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD, fingerprint_issues
from .index_view import IndexView
from .media_query import breakpoint_px
from .profile_report import profile_fields
from .import_graph import project_import_graph
from .project_files import has_trusted_lock, project_listing
from .run_selection import SCANNED_EXT, RunSelection, select_run_files
from .scope import STAGED_SCOPE, ScopeSelection
from .scope_select import NARROW_FIELDS, NarrowScan, narrow_to_scope, scoped_issues
from .tailwind_config import TailwindSetup, tailwind_setup
from .sweep import (Candidates, SweepInputs, TokenFile, disabled_scopes, holds_jsx, merge_partial, plan_sweep,
                    sweep_candidates)
from .scan_work import gathered_issues, scan_job, work_items
from .workers import run_items
from .baseline import filter_report, scope_of_file
from .cache import CacheTally, open_cache
from .run_measures import run_measures
from .baseline_read import read_baseline
from .token_bridge_run import BridgeScan, bridge_scan
from .token_contrast import token_contrast_report

# Story 3.1 warning code; no longer cited since Story 6.3 (the JSX/TSX adapter reads JS files). Kept: released.
JS_SYNTAX_NOT_CHECKED = "JS_SYNTAX_NOT_CHECKED"
SCAN_SCOPE = ("CSS AST + HTML reference/attribute checks; JSX/TSX static class strings, style objects, "
              "fill/stroke/color, CSS-in-JS templates and class-merge calls (Tailwind classes resolved under the "
              "repo's Tailwind config, read statically); "
              "no backend, AT or production claim")
SUPPORT = {
    "css-html": "supported",
    # Story 6.3: the alpha.1 key keeps its place (AD-5: fields are only added); its value says what changed.
    "jsx-tsx-vue-css-in-js": "jsx/tsx/js and CSS-in-JS templates supported; vue UNSUPPORTED",
    "jsx-tsx": "supported",
    "stylelint-eslint": "optional templates; external job required if adopted",
}
# Report statuses of the alpha.1 consumer report (`tools/verify.py --mode consumer`).
REPORT_NOT_RUN = "NOT RUN"
REPORT_FAIL = "FAIL"
# Reason codes of a repo or Runtime file that cannot be read (Story 3.4a).
MISSING_PATH = "MISSING_PATH"
INVALID_INPUT = "INVALID_INPUT"
# Story 3.4a Reason codes of the scan (AD-5): the code, not the message, decides status and exit code. Story 6.2
# no longer emits `REQUIRED_ADAPTER_EMPTY` (kept: released enum code).
UNSUPPORTED_SOURCE_FILE = "UNSUPPORTED_SOURCE_FILE"
NO_SUPPORTED_FILES = "NO_SUPPORTED_FILES"
REQUIRED_ADAPTER_EMPTY = "REQUIRED_ADAPTER_EMPTY"
NO_CHANGED_FILES = "NO_CHANGED_FILES"
FILE_STATUS_UNSUPPORTED = FileStatus.UNSUPPORTED.value
_ADAPTER_EMPTY_MESSAGE = "No Source adapter selected any file; cannot PASS"
_STRICT_TIER_MESSAGE = "Strict tier has accepted design exceptions; requires explicit review outside static PASS"
# Story 3.7 (AD-12): the run-level Issue of the strict tier has no file; its fact is the config declaration.
STRICT_TIER_SNIPPET = "tier: strict"
# Story 5.4 (AD-9): App scope report keys (the last two are Envelope fields of the same name).
SELECTED_APP_SCOPES = "selectedAppScopes"
APP_SCOPE_FILES = "appScopeFiles"
OUT_OF_SCOPE_APP_SCOPES = "outOfScopeAppScopes"
UI_FILES_FOUND = "uiFilesFound"
# Story 6.2 (AD-9): File UI left out by `excludeGlobs`/`generatedRoots` and Framework test/story files not read; the
# root total and the count per selected App scope (Envelope `excludedFileCount`, root and `appScopes[i]`).
EXCLUDED_FILE_COUNT = "excludedFileCount"
EXCLUDED_FILE_COUNTS = "excludedFileCounts"
SVG_ASSET_COUNT = "svgAssetCount"  # Story 6.2 follow-up: standalone `.svg` assets of the project (`config.svg_asset_count`)
# Review H-3 (AD-5): File UI the repo's own declarations leave out (detail code -> count), and a config other than
# `<project root>/design.config.json`: the gaps `SCOPE_EXCLUDED` and `EXTERNAL_CONFIG`, in every scope (Story 5.7: the
# value of `EXTERNAL_CONFIG` is the resolved path of the config used, the gap's `detail`; None for the project config).
EXCLUDED_UI = "excludedUiFiles"
EXTERNAL_CONFIG = "externalConfig"
NO_UI_WITH_FILE_UI_MESSAGE = "no-ui must not have File UI: "
# Story 6.1 (AD-10): Checks that did not run in this scan (`{checkId, reasonCode}`, `RULE_NOT_IN_RUNTIME`).
CHECKS_NOT_RUN = "checksNotRun"

# Story 3.4a / 6.1: the Source adapter of each selected suffix, a pure function (file text, project-relative path)
# -> facts (AD-10). A seam tests replace to inject a slow or failing adapter.
SOURCE_ADAPTERS: dict[str, SourceAdapter] = {CSS_EXT: css_facts, HTML_EXT: html_facts, HTM_EXT: html_facts,
                                              **{ext: jsx_facts for ext in (*JSX_EXT, *TS_EXT)}}


def scan_consumer(root: Path | str, config_path: str = PROJECT_CONFIG_FILE, release: bool = False, *,
                  framework_root: Path, selection: ScopeSelection | None = None,
                  git_timeout: float = DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, view: IndexView | None = None,
                  app_scope: str | None = None, token_file: TokenFile | None = None,
                  runtime_digest: str = "", baseline_filter: bool = True) -> dict[str, Any]:
    """Check a consumer repo against the Runtime at `framework_root`; raise `UxuiError` when it cannot run.

    `selection`: the Scope file of a `changed`/`staged` run (Story 3.5; empty: `N/A` / `NO_CHANGED_FILES`), None for `full`.
    Story 5.4: files are selected per App scope (`run_selection`); `app_scope` names the one App scope `--app-scope`
    selected (`run_verify` refused unknown and out-of-scope names before), None for every App scope in scope. An error
    raised after the selection carries the App scope report fields (`UxuiError.fields`).
    Story 6.2: a File UI no enabled Source adapter reads is listed with file status `UNSUPPORTED`; the engine makes
    the run at most `PARTIAL` (`NOT_RUN` / `NO_SUPPORTED_FILES` when no file was checked).
    Story 6.9b: `raw-literal-sweep` reads every candidate (`sweep`); `token_file` tells Framework token files apart.
    Story 6.10a: `runtime_digest` (the Runtime's digest) is part of every verify cache key (AD-21).
    Story 7.5a (AD-10): the report goes through the Baseline last (`baseline.filter_report`); `baseline_filter` False
    (`uxui baseline` only) reads none.
    """
    root = Path(root).resolve()
    fw = Path(framework_root)
    cfg, exceptions = validate_consumer_config(root, config_path, release, framework_root=fw, view=view)
    listing = project_listing(root, git_timeout, staged=selection is not None and selection.scope == STAGED_SCOPE,
                              index_file=view.index_file if view is not None else None)
    paths = listing.paths
    # Stories 6.2/6.3: the static import graph decides which Framework test/story files are File UI.
    graph = project_import_graph(root, paths, view, lambda rel: Path(rel).suffix.lower() in SCANNED_EXT, open_cache(),
                                 verify_workers(cfg), disk_name=listing.disk_name)
    run = select_run_files(root, cfg, paths, trusted_lock=has_trusted_lock(root), app_scope=app_scope,
                           nested_repos=listing.nested_repos, imports=graph.graph, graph_complete=graph.complete,
                           disk_name=listing.disk_name)
    candidates = sweep_candidates(paths, run)  # Story 6.9b (AD-10): whatever the scope keys say
    if cfg["platform"] == "no-ui":
        # Review H-3 (PRD §3): `no-ui` is valid only for a project without File UI (Story 5.4: counted by `config`).
        # Story 6.9b (AD-9): a `.js`/`.mjs`/`.cjs` file holding JSX is UI code too.
        found = run.ui_files or [rel for rel in candidates.owner if holds_jsx(root, listing.disk_name(rel))][:1]
        if found:
            raise InvalidError(NO_UI_WITH_FILE_UI_MESSAGE + found[0], reason_code=CONFIG_INVALID,
                               fields={UI_FILES_FOUND: found})
        return {"status": "N/A", "reason": "No UI declared; not an application compliance claim", "files": [], "issues": [],
                "acceptedRisks": [], "warnings": []}
    declared = {EXCLUDED_UI: {code: len(files) for code, files in run.uncovered.items()},
                EXTERNAL_CONFIG: external_config_detail(root, config_path),  # Story 5.7: path used, or None
                SELECTED_APP_SCOPES: list(run.selected_scopes), OUT_OF_SCOPE_APP_SCOPES: list(run.out_of_scope),
                APP_SCOPE_FILES: run.scope_files(), EXCLUDED_FILE_COUNT: run.excluded_total,
                EXCLUDED_FILE_COUNTS: dict(run.excluded_by_scope), **profile_fields(root, cfg, paths),
                SVG_ASSET_COUNT: svg_asset_count(paths, trusted_lock=run.trusted_lock),  # Story 6.2 follow-up
                DISABLED_CHECKS: selected_disabled(cfg, run.selected_scopes)}  # Story 5.5
    try:
        # Story 6.7 (AD-11): the Tailwind themes of each selected App scope, read statically before any file.
        # Story 6.9 (FR-25): the exception register, checked against the Runtime's Rule index and the File UI of each
        # App scope before any Check runs (`EXCEPTION_INVALID`).
        rule_index = load_json(fw / RULE_INDEX_FILE)
        register = run_register(exceptions, rule_index, run, exception_file_ok(root, cfg, view), candidates.groups())
        tailwind = tailwind_setup(root, cfg, paths, [s for s in run.scopes if s.name in run.selected_scopes],
                                  run.checking_scope, run.owner, view)
        bridge = bridge_scan(root, cfg, config_path, view, fw / "tokens", paths, listing.disk_name)  # Story 7.1a
        # Story 7.4: BASELINE_INVALID before any Check runs; Story 7.5a: then the report goes through it.
        baseline = read_baseline(root, config_path, cfg, view, graph.cache) if baseline_filter else None
        report = _scan_selected(root, fw, cfg, (register, rule_index), run, declared, selection, view, tailwind,
                                (candidates, token_file), runtime_digest, bridge, graph.cache)
        return filter_report(report, baseline, scope_of_file(cfg, trusted_lock=has_trusted_lock(root)))
    except UxuiError as e:
        e.fields = {**declared, **e.fields}
        raise


def _scan_selected(root: Path, fw: Path, cfg: dict[str, Any], rules: tuple[Register, Any], run: RunSelection,
                   declared: dict[str, Any], selection: ScopeSelection | None, view: IndexView | None,
                   tailwind: TailwindSetup, swept: tuple[Candidates, TokenFile | None],
                   runtime_digest: str, bridge: BridgeScan, cache: CacheTally) -> dict[str, Any]:
    selected, unsupported = run.selected, run.unsupported
    targets = swept[0].for_run(run.selected_scopes)  # Story 6.9b: files `raw-literal-sweep` reads in this run
    narrow: NarrowScan | None = None
    if selection is not None:
        narrow = narrow_to_scope(selection, root, run, selected, unsupported, targets)
        if narrow.empty:
            return {"status": "N/A", "reasonCode": NO_CHANGED_FILES, "files": [], "issues": [], "acceptedRisks": [],
                    "warnings": [], NARROW_FIELDS: narrow.fields, **declared}
        selected, unsupported = narrow.selected, narrow.unsupported
    scoped = {**declared, **({NARROW_FIELDS: narrow.fields} if narrow is not None else {})}
    base = get_base(fw / "tokens")[1]
    known = frozenset(css_name(k) for k in base)
    breakpoints = breakpoint_px(base)  # Story 6.6: media query widths are compared with these
    # Story 6.1 (AD-10): a Check runs only when every Rule ID it declares is in the Runtime's Rule index.
    register, rule_index = rules
    runnable, not_run = runnable_checks(runtime_rule_ids(rule_index))
    structural = {n: structural_keys(v) for n, v in structural_values(cfg).items()}  # Story 6.9 (CT-20)
    default_structural = structural_keys(DEFAULT_STRUCTURAL_VALUES)
    issues: list[dict[str, Any]] = []
    accepted: list[dict[str, Any]] = []
    count = {CSS_EXT: 0, HTML_EXT: 0}
    partial: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []  # Story 6.4: files with Tailwind classes not resolved
    adapters = configured_adapters(SOURCE_ADAPTERS, class_merge_functions(cfg))
    # Framework test/story files kept unchecked because the import graph is not known (parser not loaded).
    files_not_run = [not_run_entry(rel) for rel in (narrow.not_run if narrow is not None else run.not_run)]
    checked: list[str] = []
    staged = narrow.texts if narrow is not None else None
    sweep = plan_sweep(SweepInputs(root, {r: o for r, o in targets.items() if narrow is None or r in narrow.swept},
                                   staged, swept[1], disabled_scopes(declared[DISABLED_CHECKS]),
                                   run.selected_scopes, disk_name=run.disk_name), runnable)
    # Story 6.10a (AD-24): every file is analysed once, in `verify.workers` processes; results come back in file order.
    items = work_items(selected, sweep, staged)
    job = scan_job(cfg, runtime_digest, staged is not None, root=root, adapters=adapters, runnable=runnable,
                   disabled=declared[DISABLED_CHECKS], owner=run.owner, tailwind=tailwind, known=known,
                   modes=cfg["modes"], view=view, breakpoints=breakpoints, structural=structural,
                   default_structural=default_structural, merge_functions=tuple(class_merge_functions(cfg)),
                   **bridge.job_fields(items, run.owner, run.selected_scopes, known))  # Stories 7.1a, 7.3b
    works = {w.rel: w for w in run_items(job, items, verify_workers(cfg))}
    bridge.add_skips(w.contrast_skips for w in works.values())  # Story 7.3b: places the workers did not evaluate
    files_not_run.extend(refused_entries(sweep.refused, works.values()))  # Story 6.9b: never read as clean
    sweep.collect({rel: w.swept for rel, w in works.items()})
    gathering = tuple(c for c in runnable if c.gathers)
    ran: set[str] = set()  # Story 5.5: IDs of the Checks that ran on at least one file
    prefiltered = 0  # Story 6.10a: `.ts` files the class-string step skipped (no class-merge function name)
    for item in (i for i in items if i.adapter and not works[i.rel].refused):
        rel, w, suffix = item.rel, works[item.rel], item.path.suffix.lower()
        if w.adapter_missing:
            files_not_run.append(not_run_entry(rel))  # Story 6.3: the file is NOT_RUN, the other files are still checked
            continue
        checked.append(rel)
        ran.update(w.ran)
        prefiltered += w.ts_prefiltered
        kind = HTML_EXT if suffix == HTM_EXT else suffix  # `htmlFiles` counts `.htm` too (Story 6.2)
        count[kind] = count.get(kind, 0) + 1
        tailwind.not_run.extend(w.tailwind_not_run)
        partial.extend([w.partial] if w.partial is not None else [])  # Story 6.9b: plus the sweep's own
        unresolved.extend([w.unresolved] if w.unresolved is not None else [])
        bridge.add_uses(run.owner.get(rel), w.bridged_uses)  # Story 7.1a: counted where the file was analysed
        ctx = job.context(item.path, rel, run.owner.get(rel))
        # Story 3.7 (AD-12): fingerprints over every Issue of the file, before exceptions or the Scope filter them.
        # Story 6.9 (AD-10): raw Issues -> live exceptions -> (Baseline).
        raw = w.issues + gathered_issues(w, FACT_KINDS_BY_SUFFIX[suffix], gathering, ctx)
        kept, took = apply_exceptions(fingerprint_issues(raw), register.live, rel, suffix)
        issues.extend(kept)
        accepted.extend(took)
    swept_only: list[str] = []  # Story 6.9b: in a narrow run, a Scope file only the sweep read is a checked file
    for rel, swept_file, raw in sweep.rest(checked):  # Story 6.9b: files only `raw-literal-sweep` reads
        if swept_file.not_run:
            files_not_run.extend([] if rel in run.not_run else [not_run_entry(rel)])
            continue
        swept_only.extend([rel] if narrow is not None else [])
        kept, took = apply_exceptions(fingerprint_issues(raw), register.live, rel, Path(rel).suffix.lower())
        issues.extend(kept)
        accepted.extend(took)
        entry = merge_partial(rel, swept_file, None)
        if entry is not None and rel not in unsupported:
            partial.append(entry)
    if not selected and not unsupported and not files_not_run and not (issues or accepted or partial or swept_only):
        raise UnavailableError(_ADAPTER_EMPTY_MESSAGE, reason_code=NO_SUPPORTED_FILES)
    contrast, contrast_report = token_contrast_report(bridge, run.selected_scopes, fw, cfg, declared[DISABLED_CHECKS])
    issues.extend(contrast)  # Story 7.3a: `token-contrast`, once per App scope using the Token bridge
    # A low tier cannot disable mandatory checks. Strict adds a stronger no-accepted-risk gate.
    if cfg["tier"] == "strict" and accepted:
        issues.extend(fingerprint_issues([{"ruleId": DESIGN_RULE_ID, "message": _STRICT_TIER_MESSAGE,
                                           CHECK_ID_FIELD: CSS_CHECK_ID, SNIPPET_FIELD: STRICT_TIER_SNIPPET}]))
    issues.extend(fingerprint_issues(expired_issues(register, check_rules())))  # Story 6.9: EXCEPTION_EXPIRED
    if narrow is not None:
        issues, outside = scoped_issues(issues, narrow)
        scoped[NARROW_FIELDS] = {**narrow.fields, "issuesOutsideScope": outside}
    return {
        "status": "FAIL" if issues else "PASS",
        "scope": SCAN_SCOPE,
        "tier": cfg["tier"],
        "files": checked,
        "cssFiles": count[CSS_EXT],
        "htmlFiles": count[HTML_EXT],
        "issues": issues,
        "acceptedRisks": accepted,
        "unsupportedFiles": [{"file": rel, "status": FILE_STATUS_UNSUPPORTED, "reasonCode": UNSUPPORTED_SOURCE_FILE}
                             for rel in unsupported],
        **exception_report(register, accepted, sorted({*run.ui_files, *(r for _, r in run.selected), *swept[0].owner}),
                           run.checking_scope, full_scope=narrow is None),  # Story 6.9 + G-04e
        CHECKS_NOT_RUN: [{"checkId": c.check_id, "reasonCode": c.reason_code} for c in not_run],
        "support": dict(SUPPORT),
        "warnings": [],
        **file_result_fields(partial, files_not_run, swept_only),
        UNRESOLVED_TAILWIND_CLASSES: unresolved,
        TS_FILES_SCANNED: ts_files_scanned(checked) - prefiltered,  # Story 6.10a: parsed for class strings
        TS_FILES_PREFILTERED: prefiltered,
        **tailwind.fields(),  # Story 6.7
        CHECKS_RAN: ran_in_registry_order(ran | sweep.ran_ids()),  # Story 5.5; Story 6.9b: the sweep
        **sweep.fields(),  # Story 6.9b: `sweptFileCount`
        **bridge.report(run.selected_scopes),  # Story 7.1a
        **contrast_report,  # Story 7.3a
        **scoped,
        **run_measures(job.cache_dir is not None, cache, view, works, partial, files_not_run, unsupported,
                       owner=run.owner, cfg=cfg),  # 7.6a + G-01/G-05
    }
