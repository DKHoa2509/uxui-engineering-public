"""Tailwind config candidates and themes of one App scope (Story 6.7; FR-23; AD-9, AD-11).

The Framework finds every candidate in the project's listed files (`adapterOptions.tailwind.configPath` only adds one,
schema direction `superset`): each `tailwind.config.*` in the folder of a `sourceRoots` element and each folder above
it up to the project root; each path a `postcss.config.*` in those folders names (`postcss.postcss_config_refs`); each
`@config` target of the App scope's CSS. Every candidate is read (`modules.ModuleReader`, never run) and gives one
theme (defaults of the major overlaid with the config, `theme_build`). The App scope's CSS with `@import "tailwindcss"`
or `@theme` makes it Tailwind v4: one more theme from its `@theme` custom properties, its CSS files listed as
candidates. Without any candidate the App scope reads the v3 defaults (a default value is raw, AD-11).
"""
from __future__ import annotations

import posixpath
from collections.abc import Sequence
from dataclasses import dataclass, field

from ..adapters.tailwind_defaults import V3, V4
from ..adapters.tailwind_theme import TailwindTheme, default_theme
from ..source_limits import SourceRefused
from .budget import BudgetExceeded
from .css_sources import CONFIG_KEY_PATH, NOT_STATIC_REASON, CssTailwind, css_tailwind
from .js_values import Unread
from .modules import MODULE_SUFFIXES, ModuleReader
from .postcss import KEY_PATH as POSTCSS_KEY_PATH, postcss_config_refs
from .theme_build import UnresolvedPart, build_theme, config_layers, css_theme

TAILWIND_CONFIG_NAMES = tuple(f"tailwind.config{s}" for s in MODULE_SUFFIXES)
POSTCSS_CONFIG_NAMES = tuple(f"postcss.config{s}" for s in MODULE_SUFFIXES)
CONFIG_PATH_KEY_PATH = "adapterOptions.tailwind.configPath"
MISSING_REASON = "config file not found"
_ROOT = "."


@dataclass
class ScopeTailwind:
    themes: tuple[TailwindTheme, ...]
    config_paths: tuple[str, ...]
    unresolved: tuple[UnresolvedPart, ...] = ()
    kinds: frozenset[str] = field(default_factory=frozenset)  # theme sections some candidate could not read


def folders_up(roots: Sequence[str]) -> list[str]:
    """Each `sourceRoots` folder and every folder above it up to the project root (`.`), nearest first, unique."""
    out: list[str] = []
    for root in roots:
        folder = root
        while True:
            if folder not in out:
                out.append(folder)
            if folder == _ROOT:
                break
            parent = posixpath.dirname(folder)
            folder = parent if parent else _ROOT
    return out


def _join(folder: str, name: str) -> str:
    return name if folder == _ROOT else f"{folder}/{name}"


class _Found:
    def __init__(self, files: frozenset[str], reader: ModuleReader) -> None:
        self.files, self.reader = files, reader
        self.candidates: list[str] = []
        self.unresolved: list[UnresolvedPart] = []

    def add(self, rel: str, referrer: str, key_path: str, trusted: bool = False) -> None:
        """A candidate: a listed file, or (`trusted`: a `configPath` checked inside the root) any readable one."""
        if rel in self.files or (trusted and self.reader.read(rel) is not None):
            if rel not in self.candidates:
                self.candidates.append(rel)
        elif rel in self.reader.refused:  # refused (symlink, outside the root, too large): listed, never ignored
            self.unresolved.append(UnresolvedPart(rel, key_path, self.reader.refused[rel]))
        else:
            self.unresolved.append(UnresolvedPart(referrer, key_path, f"{MISSING_REASON}: {rel}"))


def _config_theme(rel: str, major: int, reader: ModuleReader, out: list[UnresolvedPart]) -> TailwindTheme | None:
    """The theme of candidate `rel`; None (one unresolved part for both sections: `NOT_RUN`) past the run's budget."""
    try:
        return build_theme(config_layers(reader.export(rel), rel, out, reader.budget), major, rel, reader.budget)
    except BudgetExceeded as exc:
        out.append(UnresolvedPart(rel, "", str(exc)))
        return None


def scope_tailwind(source_roots: Sequence[str], scope_css: Sequence[str], files: frozenset[str],
                   reader: ModuleReader, extra: Sequence[str] = ()) -> ScopeTailwind:
    """Candidates, themes and unread parts of one App scope (`scope_css`: its CSS files, project-relative)."""
    found = _Found(files, reader)
    folders = folders_up(source_roots)
    for folder in folders:
        for rel in (_join(folder, n) for n in TAILWIND_CONFIG_NAMES):
            if rel in files:
                found.add(rel, rel, "")
    for folder in folders:
        for rel in (_join(folder, n) for n in POSTCSS_CONFIG_NAMES if _join(folder, n) in files):
            module = reader.module(rel)
            refs = [module] if isinstance(module, Unread) else postcss_config_refs(module)
            for ref in refs:
                if isinstance(ref, Unread):
                    found.unresolved.append(UnresolvedPart(ref.file, POSTCSS_KEY_PATH, ref.reason))
                else:
                    found.add(ref, rel, POSTCSS_KEY_PATH)
    css: list[CssTailwind] = []
    for rel in scope_css:
        text = reader.read(rel)
        try:
            info = css_tailwind(text, rel) if text is not None else CssTailwind(rel)
        except SourceRefused as exc:  # what it declares for Tailwind is not known: an unread part, never ignored
            info = CssTailwind(rel)
            found.unresolved.append(UnresolvedPart(rel, "", str(exc)))
        if text is None and rel in reader.refused:
            found.unresolved.append(UnresolvedPart(rel, "", reader.refused[rel]))
        css.append(info)
        for ref in info.config_refs:
            found.add(ref, rel, CONFIG_KEY_PATH)
        found.unresolved.extend(UnresolvedPart(rel, CONFIG_KEY_PATH, NOT_STATIC_REASON) for _ in range(info.unread_configs))
    for rel in extra:
        found.add(rel, rel, CONFIG_PATH_KEY_PATH, trusted=True)
    v4_css = [c for c in css if c.is_v4]
    major = V4 if v4_css else V3
    themes = [theme for theme in (_config_theme(rel, major, reader, found.unresolved) for rel in found.candidates)
              if theme is not None]
    paths = list(found.candidates)
    if v4_css:
        prefix = next((c.prefix for c in v4_css if c.prefix), "")
        themes.append(css_theme([d for c in v4_css for d in c.theme], prefix, v4_css[0].file))
        paths.extend(c.file for c in v4_css if c.file not in paths)
    if not themes:
        themes.append(default_theme(V3))
    parts = tuple(dict.fromkeys(found.unresolved))
    return ScopeTailwind(tuple(themes), tuple(paths), parts, frozenset(k for p in parts for k in p.kinds))
