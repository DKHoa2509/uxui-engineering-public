"""Workspaces of a monorepo (Story 5.2; FR-24; AD-9, AD-1): `{name, path}` read from `pnpm-workspace.yaml` or the root
`package.json#workspaces`.

Pure: the caller reads the files (`context` stack detection; `verify`, Story 6.7, calls the same function without
importing `context`). `pnpm-workspace.yaml` wins over `package.json#workspaces` when it declares `packages`. A pattern
is a project-relative glob over directories (`apps/*`, `packages/**`); `!pattern` takes matched directories out. A
workspace is a directory matched by the patterns that holds a `package.json`; its name is that manifest's `name`, else
its path.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import yaml

from ..kernel import InvalidError
from .defaults import PNPM_WORKSPACE_FILE
from .globs import path_matches
from .scopes import normalize_root

PNPM_PACKAGES_KEY = "packages"
NPM_WORKSPACES_KEY = "workspaces"
NEGATION = "!"
ROOT_DIR = "."


@dataclass(frozen=True)
class Workspace:
    name: str
    path: str  # project-relative POSIX directory

    def as_json(self) -> dict[str, str]:
        return {"name": self.name, "path": self.path}


def pnpm_workspace_patterns(text: str) -> tuple[str, ...] | None:
    """`packages` of a `pnpm-workspace.yaml` text; None when the file declares none. Not YAML -> `InvalidError`."""
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise InvalidError(f"{PNPM_WORKSPACE_FILE} is not valid YAML: {e}", paths=[PNPM_WORKSPACE_FILE]) from e
    value = doc.get(PNPM_PACKAGES_KEY) if isinstance(doc, Mapping) else None
    if not isinstance(value, list):
        return None
    return tuple(str(v) for v in value if isinstance(v, str))


def npm_workspace_patterns(root_manifest: Mapping[str, Any] | None) -> tuple[str, ...] | None:
    """`workspaces` of the root `package.json`: a list, or `{packages: [...]}` (Yarn form); None when absent."""
    value = (root_manifest or {}).get(NPM_WORKSPACES_KEY)
    if isinstance(value, Mapping):
        value = value.get(PNPM_PACKAGES_KEY)
    if not isinstance(value, list):
        return None
    return tuple(str(v) for v in value if isinstance(v, str))


def workspace_patterns(root_manifest: Mapping[str, Any] | None, pnpm_workspace_text: str | None) -> tuple[str, ...]:
    """The workspace globs of a project: `pnpm-workspace.yaml` first, then `package.json#workspaces`; `()` if none."""
    if pnpm_workspace_text is not None:
        pnpm = pnpm_workspace_patterns(pnpm_workspace_text)
        if pnpm is not None:
            return pnpm
    return npm_workspace_patterns(root_manifest) or ()


def _pattern(text: str) -> str:
    return normalize_root(text.strip().rstrip("/"))


def list_workspaces(patterns: Sequence[str], manifests: Mapping[str, Mapping[str, Any]]) -> tuple[Workspace, ...]:
    """Workspaces among the directories holding a `package.json` (`manifests`: project-relative directory -> parsed
    manifest; the root is `.` and never a workspace), sorted by path."""
    include = [_pattern(p) for p in patterns if not p.strip().startswith(NEGATION)]
    exclude = [_pattern(p.strip()[len(NEGATION):]) for p in patterns if p.strip().startswith(NEGATION)]
    out: list[Workspace] = []
    for directory in sorted(manifests):
        rel = normalize_root(directory)
        if rel == ROOT_DIR:
            continue
        if any(path_matches(rel, p) for p in include) and not any(path_matches(rel, p) for p in exclude):
            name = manifests[directory].get("name")
            out.append(Workspace(name if isinstance(name, str) and name else rel, rel))
    return tuple(out)
