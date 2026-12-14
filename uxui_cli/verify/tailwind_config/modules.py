"""Module resolution of a statically read Tailwind config (Story 6.7; FR-23; AD-1, AD-2, AD-9).

A specifier is resolved on the project's listed files only, never in `node_modules` and never by running code:
- relative (`./colors`, `../../packages/ui/tailwind.preset.js`): the path, then with each of `MODULE_SUFFIXES`, then
  `index.*` inside it;
- a workspace package (`@repo/ui/tailwind.preset`): the workspace whose `package.json` `name` is the specifier or its
  leading part (`config.list_workspaces`, Story 5.2; `verify` does not import `context`), then as relative to it;
- `tailwindcss/colors`: the default palette the CLI ships (`adapters.tailwind_palette`), data, not the package;
- anything else is `Unread` with the reason (`specifier '…' matches no workspace`), never guessed.
"""
from __future__ import annotations

import posixpath
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ...config import Workspace
from ..adapters import AdapterDependencyMissing
from ..adapters.tailwind_palette import TAILWIND_PALETTE, TAILWIND_SINGLE_COLORS
from .budget import Budget
from .js_values import DEFAULT_EXPORT, JsModule, Unread

# Suffixes tried after a specifier without one (Tailwind's own config names: `tailwind.config.{js,cjs,mjs,ts}`).
MODULE_SUFFIXES = (".js", ".cjs", ".mjs", ".ts", ".cts", ".mts")
TAILWIND_COLORS_MODULE = "tailwindcss/colors"
_INDEX = "index"
_RELATIVE = ("./", "../")
ReadText = Callable[[str], "str | None"]
NOT_READABLE_REASON = "file not readable"


def tailwind_colors() -> dict[str, Any]:
    """`require('tailwindcss/colors')`: the default palette (nested like the package exports it)."""
    return {**TAILWIND_SINGLE_COLORS, **{name: dict(shades) for name, shades in TAILWIND_PALETTE.items()}}


def _first(base: str, files: frozenset[str]) -> str | None:
    for candidate in (base, *(base + s for s in MODULE_SUFFIXES),
                      *(posixpath.join(base, _INDEX + s) for s in MODULE_SUFFIXES)):
        if candidate in files:
            return candidate
    return None


def resolve_path(importer: str, spec: str, files: frozenset[str], workspaces: Sequence[Workspace]) -> str | None:
    """The project file a specifier names (see the module text), None when none does."""
    if spec.startswith(_RELATIVE):
        base = posixpath.normpath(posixpath.join(posixpath.dirname(importer), spec))
        return None if base.startswith("..") else _first(base, files)
    for ws in sorted(workspaces, key=lambda w: -len(w.name)):
        if spec == ws.name or spec.startswith(ws.name + "/"):
            rest = spec[len(ws.name):].lstrip("/")
            return _first(posixpath.normpath(posixpath.join(ws.path, rest or _INDEX)), files)
    return None


class ModuleReader:
    """Reads modules of the project once each; values of imports come from the module they name."""

    def __init__(self, files: frozenset[str], read: ReadText, workspaces: Sequence[Workspace],
                 refused: Mapping[str, str] | None = None) -> None:
        """`refused`: why `read` gave no text for a path (symlink, outside the root, too large), filled as it reads."""
        self.files, self.read, self.workspaces = files, read, workspaces
        self.refused: Mapping[str, str] = refused if refused is not None else {}
        self.budget = Budget()  # one evaluation budget for the run's modules
        self._modules: dict[str, JsModule | Unread] = {}
        self._exports: dict[tuple[str, str], object] = {}
        self._reading: set[tuple[str, str]] = set()

    def why_unread(self, rel: str) -> str:
        return self.refused.get(rel, NOT_READABLE_REASON)

    def module(self, rel: str) -> JsModule | Unread:
        if rel not in self._modules:
            text = self.read(rel)
            if text is None:
                self._modules[rel] = Unread(rel, self.why_unread(rel))
            else:
                try:
                    self._modules[rel] = JsModule(text, rel, self.resolve, self.budget)
                except AdapterDependencyMissing:
                    self._modules[rel] = Unread(rel, "JS/TS parser not loaded")
        return self._modules[rel]

    def export(self, rel: str, name: str = DEFAULT_EXPORT) -> Any:
        module = self.module(rel)
        if isinstance(module, Unread):
            return module
        if (rel, name) in self._exports:
            return self._exports[(rel, name)]
        if (rel, name) in self._reading:
            return Unread(rel, "import cycle")
        self._reading.add((rel, name))
        try:
            self._exports[(rel, name)] = module.export(name)
        finally:
            self._reading.discard((rel, name))
        return self._exports[(rel, name)]

    def resolve(self, importer: str, spec: str, name: str) -> Any:
        if spec == TAILWIND_COLORS_MODULE:
            colors = tailwind_colors()
            return colors if name == DEFAULT_EXPORT else colors.get(name, Unread(importer, f"no color {name!r}"))
        rel = resolve_path(importer, spec, self.files, self.workspaces)
        if rel is None:
            why = "file not found" if spec.startswith(_RELATIVE) else "matches no workspace"
            return Unread(importer, f"specifier {spec!r} {why}")
        return self.export(rel, name)


def as_mapping(value: Any) -> Mapping[str, Any] | None:
    return value if isinstance(value, Mapping) else None
