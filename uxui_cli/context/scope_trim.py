"""`config`, `detectedStack` and `appScopeProfiles` of `uxui context` cut to the App scope asked for (Story 9.4; FR-27; AD-5, AD-9).

alpha.1 put the whole `config` and `detectedStack` in every `uxui context` result (audit E2E-06): on a monorepo with
many App scopes their per App scope entries fill the agent's context. By default (no `--full`), when the config
declares `scopes` (Story 5.1), both fields and `appScopeProfiles` (Story 5.2) keep their place and every key; only the
values that list something per App scope are cut:

- with `--app-scope <name>`: only the entries of that App scope stay, whole: `config.scopes` (and `config.sourceRoots`
  cut to that App scope's roots), `detectedStack.appScopes`, `.unsupportedExtensions` (keyed by App scope),
  `.suggestedSourceRoots`, `.workspaces` (those holding a root of the App scope), `appScopeProfiles`;
- without it: one index of the App scopes, `config.scopes`: per App scope its name, Profiles (as loaded, inherited from
  the root when not declared) and `uiFileCount`. The other per App scope lists become names only
  (`detectedStack.appScopes`, `detectedStack.workspaces`, `appScopeProfiles`), and the lists of source roots, which
  hold one item per App scope, are emptied (`config.sourceRoots`, `detectedStack.suggestedSourceRoots`); with them the
  9-App-scope fixture's largest Envelope measured over the 8 KB budget. `--app-scope <name>` or `--full` gives them.

`appScopeDetail` (added field, only when values are cut) says which form the result carries: `summary` (no
`--app-scope`) or `app-scope`.

`uiFileCount` is `config.select_ui_files` (Story 5.1), the File UI selection the `verify` engine applies, run on the
paths of the context's project walk. `context` never imports `verify` (AD-1). A config without `scopes` (one implicit App scope, as alpha.1) and `--full` leave both
fields as they are. Pure: no file is read.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from ..config import app_scopes, declared_scopes, normalize_root, select_ui_files

CONFIG_FIELD = "config"
STACK_FIELD = "detectedStack"
CONFIG_SCOPES_KEY = "scopes"
STACK_SCOPES_KEY = "appScopes"
STACK_UNSUPPORTED_KEY = "unsupportedExtensions"  # Story 5.3: App scope name -> suffixes no Source adapter reads
UI_FILE_COUNT_FIELD = "uiFileCount"
NAME_KEY = "name"
CONFIG_PROFILES_KEY = "profiles"
STACK_PROFILES_KEY = "detectedProfiles"
SOURCE_ROOTS_KEY = "sourceRoots"
STACK_WORKSPACES_KEY = "workspaces"  # `{name, path}` per workspace (`config.Workspace.as_json`)
STACK_ROOTS_KEY = "suggestedSourceRoots"
APP_SCOPE_PROFILES_KEY = "appScopeProfiles"  # `scope_profiles.APP_SCOPE_PROFILES_FIELD`
APP_SCOPE_DETAIL_FIELD = "appScopeDetail"
DETAIL_SUMMARY, DETAIL_APP_SCOPE = "summary", "app-scope"


def ui_file_counts(cfg: Mapping[str, Any], paths: Iterable[str], *, trusted_lock: bool,
                   templates: frozenset[str] = frozenset()) -> dict[str, int]:
    """App scope name -> number of File UI its Checks read (`config.select_ui_files`)."""
    selection = select_ui_files(paths, cfg, trusted_lock=trusted_lock, templates=templates)
    return {s.scope.name: len(s.files) for s in selection.scopes}


def _workspace_holds(directory: str, root: str) -> bool:
    return directory in ("", ".") or root == directory or root.startswith(directory + "/")


def _scope_roots(loaded: Mapping[str, Any], app_scope: str) -> tuple[str, ...]:
    return next((s.source_roots for s in app_scopes(loaded) if s.name == app_scope), ())


def _trim_config(raw: dict[str, Any], loaded: Mapping[str, Any], counts: dict[str, int],
                 app_scope: str | None) -> dict[str, Any]:
    if app_scope is not None:
        kept = [d for d in raw.get(CONFIG_SCOPES_KEY) or [] if isinstance(d, Mapping) and d.get(NAME_KEY) == app_scope]
        out = {**raw, CONFIG_SCOPES_KEY: kept}
        if isinstance(raw.get(SOURCE_ROOTS_KEY), list):
            roots = set(_scope_roots(loaded, app_scope))
            out[SOURCE_ROOTS_KEY] = [r for r in raw[SOURCE_ROOTS_KEY] if normalize_root(str(r)) in roots]
        return out
    brief = [{NAME_KEY: s.name, CONFIG_PROFILES_KEY: list(s.profiles), UI_FILE_COUNT_FIELD: counts.get(s.name, 0)}
             for s in app_scopes(loaded)]
    out = {**raw, CONFIG_SCOPES_KEY: brief}
    if isinstance(raw.get(SOURCE_ROOTS_KEY), list):
        out[SOURCE_ROOTS_KEY] = []
    return out


def _trim_stack(stack: dict[str, Any], loaded: Mapping[str, Any], app_scope: str | None) -> dict[str, Any]:
    proposals: list[dict[str, Any]] = stack[STACK_SCOPES_KEY]
    if app_scope is not None:
        unsupported = {k: v for k, v in stack[STACK_UNSUPPORTED_KEY].items() if k == app_scope}
        kept = [p for p in proposals if p[NAME_KEY] == app_scope]
        roots = {*_scope_roots(loaded, app_scope), *(r for p in kept for r in p[SOURCE_ROOTS_KEY])}
        workspaces = [w for w in stack[STACK_WORKSPACES_KEY] if any(_workspace_holds(w["path"], r) for r in roots)]
        return {**stack, STACK_SCOPES_KEY: kept, STACK_UNSUPPORTED_KEY: unsupported, STACK_WORKSPACES_KEY: workspaces,
                STACK_ROOTS_KEY: [r for p in kept for r in p[SOURCE_ROOTS_KEY]]}
    return {**stack, STACK_SCOPES_KEY: [p[NAME_KEY] for p in proposals],
            STACK_WORKSPACES_KEY: [w[NAME_KEY] for w in stack[STACK_WORKSPACES_KEY]], STACK_ROOTS_KEY: []}


def _trim_profiles(report: list[dict[str, Any]], app_scope: str | None) -> list[Any]:
    if app_scope is not None:
        return [r for r in report if r[NAME_KEY] == app_scope]
    return [r[NAME_KEY] for r in report]


def trim_app_scopes(result: dict[str, Any], *, loaded: Mapping[str, Any] | None, paths: list[str], trusted_lock: bool,
                    app_scope: str | None, templates: frozenset[str] = frozenset()) -> dict[str, Any]:
    """`result` of `resolve_context` with `config` / `detectedStack` / `appScopeProfiles` cut as the module text says (`loaded`: the
    config as converted in memory, None when absent or invalid; `paths`: project-relative POSIX paths)."""
    raw = result.get(CONFIG_FIELD)
    if loaded is None or not isinstance(raw, dict) or not declared_scopes(loaded):
        return result
    counts = ui_file_counts(loaded, paths, trusted_lock=trusted_lock, templates=templates) if app_scope is None else {}
    return {**result, CONFIG_FIELD: _trim_config(raw, loaded, counts, app_scope),
            STACK_FIELD: _trim_stack(result[STACK_FIELD], loaded, app_scope),
            APP_SCOPE_PROFILES_KEY: _trim_profiles(result[APP_SCOPE_PROFILES_KEY], app_scope),
            APP_SCOPE_DETAIL_FIELD: DETAIL_SUMMARY if app_scope is None else DETAIL_APP_SCOPE}
