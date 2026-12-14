"""Profile detection per App scope (Story 5.2; FR-24; AD-9).

`detect_profiles` reads the signal table `defaults.PROFILE_SIGNALS`: a dependency of the App scope's `package.json`,
of the workspace root `package.json`, a route glob on the App scope's file paths relative to the `sourceRoots` element
holding them (`app/**/checkout/**` is a Next.js route under `src/`, not any directory named `app`), or a directory on
their project-relative paths (`pos` matches `apps/pos/src/...` and `src/pos/...`).
The App scope's `package.json` is the one of the workspace holding its `sourceRoots` element, else the nearest one
above it (a one-package repo: the root one). An App scope matching signals of several Profiles gets all of them; no
match gives `profileDetection: "none"`.

`context`, `doctor` and the report-only part of the verify Envelope (Story 5.4) call this one function. Its result
never changes which Checks `verify` runs, nor a status (AD-9); a wrong detection is fixed in the table or here, not
by a repo's config. Pure: the caller reads the files.
"""
from __future__ import annotations

from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
from typing import Any, Iterable, Mapping, Sequence

from .defaults import (FRAMEWORK_PROFILES, PROFILE_SIGNALS, SIGNAL_DEPENDENCY, SIGNAL_DIRECTORY,
                       SIGNAL_ROOT_DEPENDENCY, SIGNAL_ROUTE, ProfileSignal)
from .globs import ANY_DIRS, path_matches
from .scopes import app_scopes, assign_app_scope, normalize_root
from .workspaces import ROOT_DIR, Workspace

DETECTION_SIGNALS = "signals"
DETECTION_NONE = "none"
# `package.json` fields whose keys are dependency names.
DEPENDENCY_FIELDS: tuple[str, ...] = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")


@dataclass(frozen=True)
class MatchedSignal:
    signal: ProfileSignal
    evidence: str  # the dependency name or the first project-relative path that matched

    def as_json(self) -> dict[str, str]:
        return {"kind": self.signal.kind, "value": self.signal.value, "profile": self.signal.profile,
                "match": self.evidence}


@dataclass(frozen=True)
class ProfileDetection:
    profiles: tuple[str, ...]
    signals: tuple[MatchedSignal, ...]

    @property
    def detection(self) -> str:
        return DETECTION_SIGNALS if self.signals else DETECTION_NONE

    def as_json(self) -> dict[str, Any]:
        return {"detectedProfiles": list(self.profiles), "profileDetection": self.detection,
                "profileSignals": [m.as_json() for m in self.signals]}


def dependency_names(manifest: Mapping[str, Any] | None) -> tuple[str, ...]:
    """Every dependency name a parsed `package.json` declares, sorted."""
    names: set[str] = set()
    for field in DEPENDENCY_FIELDS:
        value = (manifest or {}).get(field)
        if isinstance(value, Mapping):
            names.update(str(k) for k in value)
    return tuple(sorted(names))


def _holds(directory: str, path: str) -> bool:
    return directory == ROOT_DIR or path == directory or path.startswith(directory + "/")


def scope_manifest_dirs(source_roots: Sequence[str], workspaces: Sequence[Workspace],
                        manifests: Mapping[str, Mapping[str, Any]]) -> tuple[str, ...]:
    """Directory of the `package.json` of each `sourceRoots` element: the workspace holding it (longest path), else the
    nearest directory with a `package.json` at or above it."""
    out: list[str] = []
    for raw in source_roots:
        root = normalize_root(raw)
        holding = [w.path for w in workspaces if _holds(w.path, root) and w.path in manifests]
        if holding:
            found: str | None = max(holding, key=len)
        else:
            chain = [root, *(p.as_posix() for p in PurePosixPath(root).parents)] if root != ROOT_DIR else [ROOT_DIR]
            found = next((normalize_root(d) for d in chain if normalize_root(d) in manifests), None)
        if found is not None and found not in out:
            out.append(found)
    return tuple(out)


def _first_path(paths: Iterable[str], pattern: str) -> str | None:
    return next((p for p in paths if path_matches(p, pattern)), None)


def _route_paths(source_roots: Sequence[str], paths: Sequence[str]) -> dict[str, str]:
    """Path relative to the longest `sourceRoots` element holding it -> the project-relative path."""
    roots = sorted((normalize_root(r) for r in source_roots), key=len, reverse=True)
    out: dict[str, str] = {}
    for p in paths:
        root = next((r for r in roots if _holds(r, p)), None)
        if root is not None:
            out.setdefault(p if root == ROOT_DIR else p[len(root) + 1:], p)
    return out


def _match(signal: ProfileSignal, deps: Sequence[str], root_deps: Sequence[str], paths: Sequence[str],
           routes: Mapping[str, str]) -> str | None:
    if signal.kind in (SIGNAL_DEPENDENCY, SIGNAL_ROOT_DEPENDENCY):
        names = deps if signal.kind == SIGNAL_DEPENDENCY else root_deps
        return next((n for n in names if fnmatchcase(n, signal.value)), None)
    if signal.kind == SIGNAL_ROUTE:
        hit = _first_path(sorted(routes), signal.value)
        return routes[hit] if hit is not None else None
    if signal.kind == SIGNAL_DIRECTORY:
        return _first_path(paths, f"{ANY_DIRS}/{signal.value.strip('/')}/{ANY_DIRS}")
    raise ValueError(f"unknown Profile signal kind {signal.kind!r}")


def detect_profiles(source_roots: Sequence[str], scope_paths: Iterable[str], *, workspaces: Sequence[Workspace],
                    manifests: Mapping[str, Mapping[str, Any]],
                    signals: Sequence[ProfileSignal] = PROFILE_SIGNALS) -> ProfileDetection:
    """Profiles of one App scope (see the module text). `scope_paths`: its project-relative file paths; `manifests`:
    project-relative directory -> parsed `package.json` (root `.`)."""
    paths = sorted(scope_paths)
    deps = sorted({n for d in scope_manifest_dirs(source_roots, workspaces, manifests)
                   for n in dependency_names(manifests.get(d))})
    root_deps = dependency_names(manifests.get(ROOT_DIR))
    routes = _route_paths(source_roots, paths)
    matched: list[MatchedSignal] = []
    for signal in signals:
        evidence = _match(signal, deps, root_deps, paths, routes)
        if evidence is not None:
            matched.append(MatchedSignal(signal, evidence))
    found = {m.signal.profile for m in matched}
    return ProfileDetection(tuple(p for p in FRAMEWORK_PROFILES if p in found), tuple(matched))


def profiles_by_app_scope(cfg: Mapping[str, Any], project_paths: Iterable[str], *, workspaces: Sequence[Workspace],
                          manifests: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """`[{name, sourceRoots, detectedProfiles, profileDetection, profileSignals}]` per App scope of a loaded config
    (Story 5.4): each App scope reads the project paths `assign_app_scope` gives it. `context`, `doctor` and the verify
    Envelope report it; it never changes a Check, a status or an exit code (AD-9)."""
    scopes = app_scopes(cfg)
    files: dict[str, list[str]] = {s.name: [] for s in scopes}
    for path in project_paths:
        owner = assign_app_scope(path, scopes)
        if owner is not None:
            files[owner.name].append(path)
    return [{"name": s.name, "sourceRoots": list(s.source_roots),
             **detect_profiles(s.source_roots, files[s.name], workspaces=workspaces, manifests=manifests).as_json()}
            for s in scopes]
