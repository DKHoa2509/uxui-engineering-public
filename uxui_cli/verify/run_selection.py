"""Files a verify run reads, per App scope (Story 5.4; FR-53; AD-9, AD-10, AD-5).

The engine is the one place that applies the selection in a run; its definition is `config`'s: `config.placement`
places each project path (App scope holding it, or the `SCOPE_EXCLUDED` detail code the repo's declarations give it),
and `config.select_ui_files` lists the File UI the repo leaves unchecked (`uncovered`, counted on the whole project in
every run, `--app-scope` included). The Checks of an App scope read only the files `placement` gives it, and only
App scopes in scope that the run selected (every one, or the one `--app-scope` names).

Story 6.2 (FR-21): each file of a checked App scope goes to the Source adapter of that App scope that reads its suffix
(`config.SOURCE_ADAPTER_SUFFIXES`, App scope `adapters`); a File UI none reads is `UNSUPPORTED` (listed, the run goes
on), a non-File-UI file none reads (`.ts` where the JSX/TSX adapter is not enabled; Story 6.4) is not selected. `.js`/`.mjs`/`.cjs` (not File UI) are read by the
JSX/TSX adapter whatever `adapters` says, as alpha.1 checked `app.js`: `adapters` decides which File UI are `UNSUPPORTED`. A git submodule not checked
out or an untracked nested repository is one `submodule` entry of `uncovered` (`project_files.ProjectListing`).
Files matching the Framework test/story globs (`config.in_framework_globs`) are read only when a file outside the
globs imports them statically (`imports`, built by `import_graph`; `config.imported_framework_files`): then they are
File UI like any other; else they are left out (counted in `excludedFileCount`, not a gap). When the graph is not
known (`graph_complete` False: parser not loaded), such a file in a checked App scope is kept unchecked
(`not_run`, `NOT_RUN` / `ADAPTER_DEPENDENCY_MISSING`), never read as "not imported". A symlink among the project `paths` under
the `sourceRoots` of a selected App scope, in the folders of such a path, or in a source root's own path stops the run
(`SYMLINK_FORBIDDEN`). Links git ignores (`node_modules` of pnpm, `.bin`) are not project paths: nothing reads them, so
they stop nothing (audit 2026-12-22 item 13). A template file that writes HTML (`templates`, `template_scan`) is File UI no
Source adapter reads. Scan order is the alpha.1 walk order: App scope,
then the first `sourceRoots` element holding the file, then path components.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Mapping, Sequence

from ..config import (EXCLUDE_GLOB, GENERATED_ROOT, JSX_SOURCE_ADAPTER, SOURCE_ADAPTER_SUFFIXES, UI_FILE_SUFFIXES,
                      AppScope, ImportGraph, Placement, Placer, app_scopes, generated_roots, imported_framework_files,
                      in_framework_globs, is_ui_file, normalize_root, select_ui_files)
from ..kernel import ConflictError, source_inside
from .file_kinds import ADAPTER_EXT, JS_EXT, TS_EXT
from .unread_files import Unread, add_unread

# Suffixes a run looks at in a checked App scope (lower-case): every File UI and every suffix a Source adapter reads.
SCANNED_EXT = frozenset(UI_FILE_SUFFIXES | ADAPTER_EXT | set(TS_EXT))
SYMLINK_FORBIDDEN = "SYMLINK_FORBIDDEN"


@dataclass
class RunSelection:
    scopes: tuple[AppScope, ...]
    selected_scopes: tuple[str, ...]  # App scopes in scope whose Checks this run runs, config order
    out_of_scope: tuple[str, ...]  # App scopes declared `inScope: false` (`outOfScopeAppScopes`)
    selected: list[tuple[Path, str]] = field(default_factory=list)  # CSS/HTML/JS files to scan, scan order
    unsupported: list[str] = field(default_factory=list)  # files of the selected App scopes no Source adapter reads
    owner: dict[str, str] = field(default_factory=dict)  # file of `selected`/`unsupported` -> its App scope
    uncovered: dict[str, list[str]] = field(default_factory=dict)  # detail code -> File UI the repo leaves unchecked
    ui_files: list[str] = field(default_factory=list)  # every File UI of the project (`platform: no-ui` check)
    generated: tuple[str, ...] = ()
    trusted_lock: bool = False
    # Story 6.2 (AD-9): File UI left out by `excludeGlobs`/`generatedRoots`, plus Framework test/story files no App
    # scope in scope reads (`excludedFileCount`): the project total, and per App scope (under its own roots).
    excluded_total: int = 0
    excluded_by_scope: dict[str, int] = field(default_factory=dict)
    # Framework test/story files a file outside the globs imports (File UI), and whether the import graph is known.
    reached: frozenset[str] = frozenset()
    graph_complete: bool = True
    not_run: list[str] = field(default_factory=list)  # test/story files kept unchecked: graph not known
    # `placement` of this run's App scopes, remembered per path, and `checking_scope` per path (both pure here).
    placer: Placer | None = None
    _checking: dict[str, str | None] = field(default_factory=dict)
    disk_name: Callable[[str], str] = str
    templates: frozenset[str] = frozenset()  # template files (`.php`, `.erb`, ...) that write HTML

    def is_ui(self, rel: str) -> bool:
        """`rel` is File UI: by suffix, or a template that writes HTML."""
        return is_ui_file(rel) or rel in self.templates

    def place(self, rel: str) -> Placement:
        if self.placer is None:
            self.placer = Placer(self.scopes, self.generated, trusted_lock=self.trusted_lock)
        return self.placer(rel)

    def framework_hidden(self, rel: str) -> bool:
        """`rel` is in the Framework test/story globs and no file outside them imports it (the graph is known)."""
        return self.graph_complete and in_framework_globs(rel) and normalize_root(rel) not in self.reached

    def suspect(self, rel: str) -> bool:
        """`rel` is in the Framework test/story globs and the import graph is not known (parser not loaded)."""
        return not self.graph_complete and in_framework_globs(rel) and normalize_root(rel) not in self.reached

    def checking_scope(self, rel: str) -> str | None:
        """The App scope in scope whose Checks read `rel` (selected by this run or not); None when no App scope does."""
        if rel in self._checking:
            return self._checking[rel]
        if self.framework_hidden(rel):
            name = None
        else:
            place = self.place(normalize_root(rel))
            name = place.scope.name if place.checked and place.scope is not None else None
        self._checking[rel] = name
        return name

    def reads(self, rel: str) -> bool:
        """Whether the Checks of this run read `rel` (an App scope it selected holds it and nothing excludes it)."""
        return self.checking_scope(rel) in self.selected_scopes

    def unsupported_suffix(self, rel: str) -> bool:
        """No Source adapter of the App scope reading `rel` reads its suffix (call only when `reads(rel)`)."""
        name = self.checking_scope(rel)
        scope = next(s for s in self.scopes if s.name == name)
        return _adapter_reads(scope, PurePosixPath(rel).suffix.lower()) is None

    def scope_files(self) -> dict[str, list[str]]:
        """Selected App scope -> its files of `selected` and `unsupported` (every selected App scope present)."""
        out: dict[str, list[str]] = {name: [] for name in self.selected_scopes}
        for rel, name in self.owner.items():
            out[name].append(rel)
        return out


def _holds(source_root: str, rel: str) -> bool:
    return source_root == "." or rel == source_root or rel.startswith(source_root + "/")


def _order(scope: AppScope, rel: str) -> tuple[int, tuple[str, ...]]:
    holding = [i for i, r in enumerate(scope.source_roots) if _holds(r, rel)]
    return (min(holding) if holding else len(scope.source_roots), PurePosixPath(rel).parts)


def _adapter_reads(scope: AppScope, suffix: str) -> str | None:
    """The Source adapter of the App scope that reads `suffix`, None when none does (AD-9: removing an adapter from
    `adapters` leaves its File UI `UNSUPPORTED`); `.js`/`.mjs`/`.cjs` always go to the JSX/TSX adapter (module text);
    Story 6.4: `.ts`/`.mts`/`.cts` go to it (class strings) only when the App scope enables it."""
    found = next((a for a in scope.adapters if suffix in SOURCE_ADAPTER_SUFFIXES.get(a, ())), None)
    if suffix in TS_EXT:
        return JSX_SOURCE_ADAPTER if JSX_SOURCE_ADAPTER in scope.adapters else None
    return found or (JSX_SOURCE_ADAPTER if suffix in JS_EXT else None)


def _refuse_symlinks(root: Path, scopes: Sequence[AppScope], paths: Sequence[str], disk_name: Callable[[str], str]) -> None:
    """Refuse a source root, a listed file under one, or a folder of such a file that is a symlink (module text)."""
    for scope in scopes:
        for folder in scope.source_roots:
            source_inside(root, folder)  # raises on a symlink in the root's own path
    real: set[Path] = set()  # folders and files already seen not to be a symlink: siblings share their parents
    for rel in paths:
        if not any(_holds(r, rel) for s in scopes for r in s.source_roots):
            continue
        current = root
        for part in PurePosixPath(disk_name(rel)).parts:
            current = current / part
            if current in real:
                continue
            if current.is_symlink():
                raise ConflictError("Symlink in authored source " + str(current), reason_code=SYMLINK_FORBIDDEN)
            real.add(current)


def select_run_files(root: Path, cfg: Mapping[str, Any], paths: Sequence[str], *, trusted_lock: bool,
                     app_scope: str | None, nested_repos: Sequence[str] = (), imports: ImportGraph | None = None,
                     graph_complete: bool = True, disk_name: Callable[[str], str] = str,
                     unread: Unread = Unread(), templates: frozenset[str] = frozenset()) -> RunSelection:
    """Selection of one run on the project `paths` (`project_files.project_paths`); see the module text. `unread`:
    files known but not readable or placed (`unread_files`), counted in `uncovered`."""
    scopes = app_scopes(cfg)
    chosen = tuple(s for s in scopes if s.in_scope and (app_scope is None or s.name == app_scope))
    run = RunSelection(scopes, tuple(s.name for s in chosen), tuple(s.name for s in scopes if not s.in_scope),
                       generated=generated_roots(cfg), trusted_lock=trusted_lock, disk_name=disk_name,
                       reached=imported_framework_files(imports or {}), graph_complete=graph_complete,
                       templates=templates)
    run.placer = Placer(scopes, run.generated, trusted_lock=trusted_lock)
    ui = select_ui_files(paths, cfg, trusted_lock=trusted_lock, nested_repos=nested_repos, imports=imports,
                         unknown_imports=not graph_complete, placer=run.placer, reached=run.reached, templates=templates)
    run.uncovered = ui.uncovered
    run.excluded_by_scope = {s.scope.name: s.excluded_count for s in ui.scopes if s.scope.name in run.selected_scopes}
    for rel in ui.framework_excluded:  # Story 6.2: Framework test/story files not read count under their App scope
        place = run.place(rel)
        if place.checked and place.scope is not None and place.scope.name in run.excluded_by_scope:
            run.excluded_by_scope[place.scope.name] += 1
    run.excluded_total = (len(ui.uncovered.get(EXCLUDE_GLOB, [])) + len(ui.uncovered.get(GENERATED_ROOT, []))
                          + sum(1 for rel in ui.framework_excluded if run.checking_scope(rel) is None))
    run.ui_files = sorted(set(ui.uncovered_files) | {p for s in ui.scopes for p in s.files})
    _refuse_symlinks(root, chosen, paths, disk_name)
    picked: dict[str, list[str]] = {s.name: [] for s in chosen}
    for rel in paths:
        if PurePosixPath(rel).suffix.lower() not in SCANNED_EXT and rel not in templates:
            continue
        name = run.checking_scope(rel)
        if name in picked and (root / disk_name(rel)).is_file():  # skip files deleted from the work tree
            picked[name].append(rel)
    for scope in chosen:
        for rel in sorted(picked[scope.name], key=lambda p: _order(scope, p)):
            suffix = PurePosixPath(rel).suffix.lower()
            if run.suspect(rel):
                run.not_run.append(rel)  # import graph not known: kept unchecked, never read as "not imported"
            elif _adapter_reads(scope, suffix) is not None:
                run.selected.append((root / disk_name(rel), rel))
            elif run.is_ui(rel):
                run.unsupported.append(rel)
            else:
                continue  # not File UI and no enabled Source adapter reads it: not part of the run
            run.owner[rel] = scope.name
    add_unread(run, unread)
    return run


UNKNOWN_APP_SCOPE = "UNKNOWN_APP_SCOPE"
APP_SCOPE_OUT_OF_SCOPE = "APP_SCOPE_OUT_OF_SCOPE"


def app_scope_refusal(cfg: Mapping[str, Any], app_scope: str) -> tuple[str, str] | None:
    """(Reason code, message) when `--app-scope` cannot be run on the loaded config, else None (AD-9). Pure: decided
    from the config alone, before any project file is opened (none of an out-of-scope App scope's files is read)."""
    scope = next((s for s in app_scopes(cfg) if s.name == app_scope), None)
    if scope is None:
        names = ", ".join(s.name for s in app_scopes(cfg))
        return UNKNOWN_APP_SCOPE, f"Unknown App scope {app_scope!r}; the config declares: {names}"
    if not scope.in_scope:
        return APP_SCOPE_OUT_OF_SCOPE, f"App scope {app_scope!r} is declared inScope: false; its files are not checked"
    return None
