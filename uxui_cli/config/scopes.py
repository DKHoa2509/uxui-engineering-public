"""App scopes of `design.config.json` (Story 5.1; FR-53; AD-9): the `scopes` list, or one implicit App scope built from
the alpha.1 keys, and the pure assignment of a file to the App scope with the longest `sourceRoots` element holding it.

A key declared in `scopes[i]` wins over the root key of the same name; an undeclared key takes the root value, then the
default of `defaults.CONFIG_KEY_DEFAULTS`. Built in memory only: `design.config.json` is never written (AD-9).
"""
from __future__ import annotations

import functools
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, Mapping, Sequence

from .defaults import CONFIG_KEY_DEFAULTS, IMPLICIT_APP_SCOPE_NAME

SCOPES_KEY = "scopes"
_ROOT = "."
# Paths remembered by the pure per-path functions below: a verify run asks for each project path several times; this
# covers a project of ~130k files, a larger one only computes again (same answer).
PATH_MEMO_SIZE = 1 << 17


@dataclass(frozen=True)
class AppScope:
    name: str
    source_roots: tuple[str, ...]  # normalized project-relative POSIX roots (`.` is the project root)
    profiles: tuple[str, ...]
    adapters: tuple[str, ...]
    in_scope: bool
    exclude_globs: tuple[str, ...]
    index: int | None  # position in `scopes`; None for the implicit App scope of a config without `scopes`
    modes: Mapping[str, Any] = field(default_factory=dict)  # effective modes (root merged with `scopes[i].modes`)


@functools.lru_cache(maxsize=PATH_MEMO_SIZE)
def normalize_root(root: str) -> str:
    """Project-relative POSIX form of a config root: `./src/` -> `src`, `` or `./` -> `.`."""
    text = str(PurePosixPath(root.replace("\\", "/")))
    return _ROOT if text in ("", _ROOT) else text


def _inherited(decl: Mapping[str, Any], cfg: Mapping[str, Any], key: str) -> tuple[str, ...]:
    if key in decl:
        return tuple(decl[key])
    return tuple(cfg.get(key, CONFIG_KEY_DEFAULTS[key]))


def declared_scopes(cfg: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    value = cfg.get(SCOPES_KEY) or []
    return [s for s in value if isinstance(s, Mapping)]


def _effective_modes(decl: Mapping[str, Any], cfg: Mapping[str, Any]) -> dict[str, Any]:
    root = cfg.get("modes")
    base = dict(root) if isinstance(root, Mapping) else dict(CONFIG_KEY_DEFAULTS["modes"])
    override = decl.get("modes")
    if isinstance(override, Mapping):
        base.update(override)
    return base


def app_scopes(cfg: Mapping[str, Any]) -> tuple[AppScope, ...]:
    """App scopes of a schema-valid config: `scopes`, or one implicit scope from `sourceRoots`, `profiles`, `adapters`."""
    declared = declared_scopes(cfg)
    if not declared:
        roots = cfg.get("sourceRoots", CONFIG_KEY_DEFAULTS["sourceRoots"])
        return (AppScope(IMPLICIT_APP_SCOPE_NAME, tuple(normalize_root(r) for r in roots),
                         _inherited({}, cfg, "profiles"), _inherited({}, cfg, "adapters"), True,
                         _inherited({}, cfg, "excludeGlobs"), None, _effective_modes({}, cfg)),)
    return tuple(
        AppScope(str(decl["name"]), tuple(normalize_root(r) for r in decl["sourceRoots"]),
                 _inherited(decl, cfg, "profiles"), _inherited(decl, cfg, "adapters"),
                 bool(decl.get("inScope", CONFIG_KEY_DEFAULTS["scopes[].inScope"])),
                 _inherited(decl, cfg, "excludeGlobs"), i, _effective_modes(decl, cfg))
        for i, decl in enumerate(declared))


@functools.lru_cache(maxsize=PATH_MEMO_SIZE)
def _depth(root: str) -> int:
    return 0 if root == _ROOT else len(PurePosixPath(root).parts)


def _holds(root: str, path: str) -> bool:
    return root == _ROOT or path == root or path.startswith(root + "/")


def assign_app_scope(path: str, scopes: Sequence[AppScope]) -> AppScope | None:
    """The App scope whose longest `sourceRoots` element holds the project-relative `path`; None if no scope holds it.

    Pure. Each file belongs to at most one App scope: two App scopes with the same root are a config error
    (`load.scope_errors`), so the longest root is unique.
    """
    rel = normalize_root(path)
    best: tuple[int, AppScope] | None = None
    for scope in scopes:
        for root in scope.source_roots:
            if _holds(root, rel) and (best is None or _depth(root) > best[0]):
                best = (_depth(root), scope)
    return best[1] if best else None
