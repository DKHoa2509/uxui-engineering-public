"""File UI of a project chosen per App scope (Story 5.1; FR-53; AD-9, AD-1, AD-10; PRD §3).

`select_ui_files` is the one definition of the File UI selection: the `verify` engine applies it in a run, `context`
(`doctor`, `uxui context`) calls it to count, without importing `verify`. Input: every project-relative POSIX path of
the project (the caller lists them: tracked files always, untracked ones unless a tracked `.gitignore` ignores them)
and a loaded config. File UI are the paths whose suffix (case-insensitive) is in `UI_FILE_SUFFIXES`; the config never
changes that list. Pure: no file is read. A template that writes HTML (`.php`, `.erb`, ...) is File UI too, but only its text
tells: the caller reads and passes the ones that are (`templates`, from `template_files.template_ui_files`); no Source adapter
reads them, so they are `unsupported`, or `uncovered` like any other File UI the declarations leave out.

Every File UI the repo's own declarations leave unchecked is listed in `uncovered` by detail code: outside every
`sourceRoots` of an App scope, in an App scope with `inScope: false`, matched by a repo `excludeGlobs` glob, under
`generatedRoots`; and `vendor/rulebook/` unless the caller says the project has a trusted Lock. These are the gap
`SCOPE_EXCLUDED` (AD-5). Files matched by the Framework test/story globs are not a gap (`framework_excluded`).

Story 5.4: `placement` is the one per-path rule (App scope holding a path, and the detail code when the repo's
declarations leave it out); `select_ui_files` and the `verify` engine (which also places `.ts`/`.js` files) both use it.

Story 6.2 (FR-21, FR-22): a git submodule not checked out or a nested git repository not tracked (`nested_repos`, one
directory each) is one `uncovered` entry with the detail code `submodule`; a file matching the Framework test/story
globs that product code imports (`imports`, `import_reach`) is File UI like any other. `unknown_imports` (the
engine could not build the graph: parser not loaded): every such file may be imported, so each is taken as File UI.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, Collection, Iterable, Mapping

from ..frameworkdata import in_project_runtime_dir
from .defaults import CONFIG_KEY_DEFAULTS, SOURCE_ADAPTER_SUFFIXES, SVG_ASSET_SUFFIX, UI_FILE_SUFFIXES
from .globs import any_glob_matches
from .import_reach import ImportGraph, imported_framework_files, in_framework_globs
from .scopes import AppScope, app_scopes, assign_app_scope, normalize_root

# `SCOPE_EXCLUDED` detail codes (AD-5) of the File UI a repo's declarations leave unchecked.
RUNTIME_DIR_WITHOUT_LOCK = "runtime-dir-without-lock"
GENERATED_ROOT = "generated-root"
OUTSIDE_SOURCE_ROOTS = "outside-source-roots"
OUT_OF_SCOPE_APP = "out-of-scope-app"  # spine AD-5 name
EXCLUDE_GLOB = "exclude-glob"
SUBMODULE = "submodule"  # Story 6.2: a directory, not a file: never File UI itself
# Files the declarations keep but a run cannot read or place (`verify.unread_files` adds them to `uncovered`): left out
# of the work tree by a sparse checkout; a test/story file an import seems to name through an alias nothing resolves.
SPARSE_CHECKOUT = "sparse-checkout"
UNRESOLVED_IMPORT = "unresolved-import"


def is_ui_file(rel: str) -> bool:
    return PurePosixPath(rel).suffix.lower() in UI_FILE_SUFFIXES


def svg_asset_count(project_paths: Iterable[str], *, trusted_lock: bool) -> int:
    """Story 6.2 follow-up (PRD §3): standalone `.svg` files (assets, not File UI, never swept) among the paths listed
    like File UI (the whole project, whatever the scope keys say); `vendor/rulebook/` only with a trusted Lock is left
    out, as for File UI. Pure."""
    return sum(1 for rel in {normalize_root(p) for p in project_paths}
               if PurePosixPath(rel).suffix.lower() == SVG_ASSET_SUFFIX and not (trusted_lock and in_project_runtime_dir(rel)))


@dataclass
class ScopeUiFiles:
    """File UI of one App scope: the ones its Checks read, by enabled Source adapter, those without one
    (`UNSUPPORTED`), and how many File UI under its roots `excludeGlobs` or `generatedRoots` left out."""

    scope: AppScope
    files: list[str] = field(default_factory=list)
    by_adapter: dict[str, list[str]] = field(default_factory=dict)
    unsupported: list[str] = field(default_factory=list)
    excluded_count: int = 0


@dataclass
class UiSelection:
    scopes: list[ScopeUiFiles]
    uncovered: dict[str, list[str]]  # detail code -> File UI not checked because of the repo's declarations
    framework_excluded: list[str]  # File UI matched by the Framework test/story globs (not a gap)

    @property
    def uncovered_files(self) -> list[str]:
        """File UI the repo leaves unchecked (a `submodule` entry is a directory, not a File UI)."""
        return sorted({p for code, paths in self.uncovered.items() if code != SUBMODULE for p in paths})


def _adapter_of(rel: str, adapters: tuple[str, ...]) -> str | None:
    suffix = PurePosixPath(rel).suffix.lower()
    return next((a for a in adapters if suffix in SOURCE_ADAPTER_SUFFIXES.get(a, ())), None)


def _under(rel: str, roots: tuple[str, ...]) -> bool:
    return any(r == "." or rel == r or rel.startswith(r + "/") for r in roots)


@dataclass(frozen=True)
class Placement:
    """Where one project path stands. `runtime`: under `vendor/rulebook/` with a trusted Lock (not a project file);
    `scope`: the App scope holding it (longest `sourceRoots` element); `excluded`: the `SCOPE_EXCLUDED` detail code when
    the repo's declarations leave it out (`runtime-dir-without-lock` included)."""

    scope: AppScope | None
    excluded: str | None
    runtime: bool = False

    @property
    def checked(self) -> bool:
        """The Checks of `scope` read this path (Framework test/story globs are applied by the caller)."""
        return not self.runtime and self.excluded is None and self.scope is not None


def generated_roots(cfg: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(normalize_root(r) for r in cfg.get("generatedRoots", CONFIG_KEY_DEFAULTS["generatedRoots"]))


def placement(rel: str, scopes: tuple[AppScope, ...], generated: tuple[str, ...], *, trusted_lock: bool) -> Placement:
    """Placement of the project-relative POSIX `rel` (pure; see `Placement`)."""
    if in_project_runtime_dir(rel):
        return Placement(None, None, True) if trusted_lock else Placement(None, RUNTIME_DIR_WITHOUT_LOCK)
    scope = assign_app_scope(rel, scopes)
    if scope is None:
        return Placement(None, GENERATED_ROOT if _under(rel, generated) else OUTSIDE_SOURCE_ROOTS)
    code = (GENERATED_ROOT if _under(rel, generated) else OUT_OF_SCOPE_APP if not scope.in_scope
            else EXCLUDE_GLOB if any_glob_matches(rel, scope.exclude_globs) else None)
    return Placement(scope, code)


class Placer:
    """`placement` for one App scope list, `generatedRoots` and Lock trust, remembered per path for the life of the
    object (one verify run asks for each project path several times). Same answers as `placement`."""

    def __init__(self, scopes: tuple[AppScope, ...], generated: tuple[str, ...], *, trusted_lock: bool) -> None:
        self.scopes, self.generated, self.trusted_lock = scopes, generated, trusted_lock
        self._memo: dict[str, Placement] = {}

    def __call__(self, rel: str) -> Placement:
        found = self._memo.get(rel)
        if found is None:
            found = self._memo[rel] = placement(rel, self.scopes, self.generated, trusted_lock=self.trusted_lock)
        return found


def select_ui_files(project_paths: Iterable[str], cfg: Mapping[str, Any], *, trusted_lock: bool,
                    nested_repos: Iterable[str] = (), imports: ImportGraph | None = None,
                    unknown_imports: bool = False, placer: Placer | None = None,
                    reached: frozenset[str] | None = None, templates: Collection[str] = ()) -> UiSelection:
    """File UI per App scope of a schema-valid `cfg` (see the module text). Output lists are sorted. `placer` and
    `reached` (`imported_framework_files` of `imports`): the caller's own, for the same config, Lock trust and
    graph. `templates`: the paths of template files known to write HTML (module text)."""
    reached = imported_framework_files(imports or {}) if reached is None else reached
    scopes = app_scopes(cfg)
    per_scope = {s.name: ScopeUiFiles(s) for s in scopes}
    generated = generated_roots(cfg)
    place_of = placer or Placer(scopes, generated, trusted_lock=trusted_lock)
    uncovered: dict[str, list[str]] = {}
    framework_excluded: list[str] = []
    for rel in sorted({normalize_root(p) for p in project_paths if is_ui_file(p) or p in templates}):
        place = place_of(rel)
        if place.runtime:
            continue
        if place.excluded == RUNTIME_DIR_WITHOUT_LOCK:
            uncovered.setdefault(RUNTIME_DIR_WITHOUT_LOCK, []).append(rel)
            continue
        if in_framework_globs(rel) and rel not in reached and not unknown_imports:
            framework_excluded.append(rel)
            continue
        if place.excluded is not None:
            uncovered.setdefault(place.excluded, []).append(rel)
            if place.scope is not None:  # counts excludeGlobs / generatedRoots under the App scope's roots only
                per_scope[place.scope.name].excluded_count += int(place.excluded != OUT_OF_SCOPE_APP)
            continue
        assert place.scope is not None  # `placement`: no exclusion code means an App scope holds the path
        target = per_scope[place.scope.name]
        target.files.append(rel)
        adapter = _adapter_of(rel, place.scope.adapters)
        if adapter is None:
            target.unsupported.append(rel)
        else:
            target.by_adapter.setdefault(adapter, []).append(rel)
    repos = sorted({normalize_root(d.rstrip("/")) for d in nested_repos})
    if repos:
        uncovered[SUBMODULE] = repos
    return UiSelection(list(per_scope.values()), uncovered, framework_excluded)
