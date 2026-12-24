"""Tailwind themes of a verify run, per App scope (Story 6.7; FR-23; AD-2, AD-5, AD-9, AD-11).

`tailwind_setup` reads, before any file is checked, the candidates and themes of each selected App scope
(`scope_setup.scope_tailwind`) from the project's listed files: the work tree, or the index of a `--scope staged`
run (`git cat-file`, the only process). `adapterOptions.tailwind.configPath` (root: every App scope; `scopes[i]`: that
one) adds a candidate; resolved (symlinks too) outside the project root it is `CONFIG_INVALID` (exit 2).

`TailwindSetup.apply` gives a checked file's facts resolved under its App scope's themes (`apply.apply_themes`) and,
when the file used a theme section some candidate of its App scope could not read, records every Check consuming
`class_token` as `NOT_RUN` for that file (`TAILWIND_CONFIG_UNRESOLVED`, check level: the run is at most `PARTIAL`).
"""
from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from ...config import (CONFIG_PATHS_FIELD, PACKAGE_MANIFEST_FILE, PNPM_WORKSPACE_FILE, AppScope, Workspace,
                       list_workspaces, workspace_patterns)
from ...kernel import InvalidError, ReasonCode
from ..checks import CheckDecl
from ..consumer_config import CONFIG_INVALID
from ..facts import CLASS_TOKEN, SourceFacts
from ..index_view import IndexView
from ..safe_read import NOT_REGULAR_REASON, OUTSIDE_REASON, SYMLINK_REASON, read_project_file, too_large_reason
from ..source_text import source_text
from .apply import apply_themes
from .modules import ModuleReader, ReadText
from .scope_setup import CONFIG_PATH_KEY_PATH, ScopeTailwind, scope_tailwind

TAILWIND_CONFIG_UNRESOLVED = ReasonCode.TAILWIND_CONFIG_UNRESOLVED.code
TAILWIND_CONFIG_PATHS = "tailwindConfigPaths"
TAILWIND_UNRESOLVED = "tailwindUnresolved"
# Internal report key (not an Envelope field): files whose Checks did not run, `{file, checkIds, reasonCode}`.
TAILWIND_CONFIG_NOT_RUN = "tailwindConfigNotRun"
OUTSIDE_ROOT_MESSAGE = "adapterOptions.tailwind.configPath resolves outside the project root: "
CSS_SUFFIX = ".css"
# Largest Tailwind config, PostCSS config, preset or CSS file read for the theme (real ones are a few KiB).
MAX_CONFIG_BYTES = 1024 * 1024
TOO_LARGE_REASON = too_large_reason(MAX_CONFIG_BYTES)
ADAPTER_OPTIONS, TAILWIND, CONFIG_PATH = "adapterOptions", "tailwind", "configPath"
SCOPES_KEY = "scopes"
_ROOT_DIR = "."


def _reader(root: Path, view: IndexView | None, refused: dict[str, str]) -> ReadText:
    cache: dict[str, str | None] = {}

    def read(rel: str) -> str | None:
        if rel not in cache:
            cache[rel] = read_candidate(root, view, rel, refused)
        return cache[rel]
    return read


def read_candidate(root: Path, view: IndexView | None, rel: str, refused: dict[str, str]) -> str | None:
    """Text of a project file; None (and the reason in `refused`, when it exists but is refused) otherwise.

    Work tree: only a regular file reached without a symlink, inside `root`, at most `MAX_CONFIG_BYTES` (a config
    candidate is never followed out of the project, as `run_selection` refuses symlinks in authored source).
    Index (`--scope staged`): its regular-file entries only (`IndexView`), capped the same way."""
    if rel.startswith("..") or PurePosixPath(rel).is_absolute():
        refused[rel] = OUTSIDE_REASON
        return None
    data: bytes | None
    if view is None:
        got = read_project_file(root, rel, MAX_CONFIG_BYTES)
        if got.refused is not None and got.refused != NOT_REGULAR_REASON:  # a folder or a device: no content
            refused[rel] = got.refused
        data = got.data
    else:
        oid = view.entries.get(rel)
        data = view.read_blob(oid) if oid is not None else None
    if data is not None and len(data) > MAX_CONFIG_BYTES:
        refused[rel] = TOO_LARGE_REASON
        return None
    return source_text(data, "replace") if data is not None else None


def _config_path(root: Path, value: Any, pointer: str) -> str | None:
    if not isinstance(value, str):
        return None
    target = (root / value).resolve()
    if not target.is_relative_to(root):
        raise InvalidError(OUTSIDE_ROOT_MESSAGE + value, reason_code=CONFIG_INVALID,
                           fields={CONFIG_PATHS_FIELD: [pointer]})
    return target.relative_to(root).as_posix()


def _workspaces(paths: Sequence[str], read: ReadText) -> tuple[Workspace, ...]:
    """Workspaces of the project (Story 5.2's pure listing; `verify` does not import `context`)."""
    manifests: dict[str, dict[str, Any]] = {}
    for rel in paths:
        if PurePosixPath(rel).name == PACKAGE_MANIFEST_FILE:
            text = read(rel)
            try:
                doc = json.loads(text) if text is not None else None
            except ValueError:  # not JSON: no workspace
                doc = None
            if isinstance(doc, dict):
                parent = PurePosixPath(rel).parent.as_posix()
                manifests[_ROOT_DIR if parent in ("", _ROOT_DIR) else parent] = doc
    pnpm = read(PNPM_WORKSPACE_FILE) if PNPM_WORKSPACE_FILE in paths else None
    try:
        patterns = workspace_patterns(manifests.get(_ROOT_DIR), pnpm)
    except InvalidError:  # bad `pnpm-workspace.yaml` YAML: `package.json#workspaces`, as `profile_report` does
        patterns = workspace_patterns(manifests.get(_ROOT_DIR), None)
    return list_workspaces(patterns, manifests)


def _option(decl: Mapping[str, Any]) -> Any:
    options = decl.get(ADAPTER_OPTIONS)
    tailwind = options.get(TAILWIND) if isinstance(options, Mapping) else None
    return tailwind.get(CONFIG_PATH) if isinstance(tailwind, Mapping) else None


class TailwindSetup:
    def __init__(self, scopes: Mapping[str, ScopeTailwind], owner: Mapping[str, str]) -> None:
        self.scopes, self.owner = scopes, owner
        self.not_run: list[dict[str, Any]] = []

    def apply(self, rel: str, facts: SourceFacts, checks: Iterable[CheckDecl], adapter: str | None) -> SourceFacts:
        scope = self.scopes.get(self.owner.get(rel, ""))
        if scope is None:
            return facts
        themed = apply_themes(facts, scope.themes, scope.kinds)
        check_ids = [c.check_id for c in checks
                     if CLASS_TOKEN in c.fact_kinds and c.resolves_classes and c.applies_to(adapter)]
        if themed.kinds & scope.kinds and check_ids:
            self.not_run.append({"file": rel, "checkIds": check_ids, "reasonCode": TAILWIND_CONFIG_UNRESOLVED})
        return themed.facts

    def fields(self) -> dict[str, Any]:
        return {TAILWIND_CONFIG_PATHS: {name: list(s.config_paths) for name, s in self.scopes.items()},
                TAILWIND_UNRESOLVED: [{"appScope": name, **p.as_json()} for name, s in self.scopes.items()
                                      for p in s.unresolved],
                TAILWIND_CONFIG_NOT_RUN: list(self.not_run)}


def tailwind_setup(root: Path, cfg: Mapping[str, Any], paths: Sequence[str], selected_scopes: Sequence[AppScope],
                   checking_scope: Callable[[str], str | None], owner: Mapping[str, str],
                   view: IndexView | None) -> TailwindSetup:
    """The themes of each App scope of `selected_scopes`; see the module text."""
    files = frozenset(paths)
    refused: dict[str, str] = {}
    declared = cfg.get(SCOPES_KEY) or []
    css: dict[str, list[str]] = {}
    for rel in paths:
        if PurePosixPath(rel).suffix.lower() == CSS_SUFFIX:
            css.setdefault(checking_scope(rel) or "", []).append(rel)
    if view is not None:  # every file below is read: ask git for them together, not one process a file
        view.prefetch([*(rel for rel in paths if PurePosixPath(rel).name == PACKAGE_MANIFEST_FILE),
                       *(rel for scope in selected_scopes for rel in css.get(scope.name, []))])
    read = _reader(root, view, refused)
    reader = ModuleReader(files, read, _workspaces(paths, read), refused)
    shared = _config_path(root, _option(cfg), "/" + "/".join((ADAPTER_OPTIONS, TAILWIND, CONFIG_PATH)))
    out: dict[str, ScopeTailwind] = {}
    for scope in selected_scopes:
        extra = [shared] if shared else []
        if scope.index is not None and scope.index < len(declared):
            own = _config_path(root, _option(declared[scope.index]),
                               f"/{SCOPES_KEY}/{scope.index}/{CONFIG_PATH_KEY_PATH.replace('.', '/')}")
            extra += [own] if own else []
        out[scope.name] = scope_tailwind(scope.source_roots, css.get(scope.name, []), files, reader, extra)
    return TailwindSetup(out, owner)
