"""Files of the Framework test/story globs an import may name although nothing resolves it (FR-22; AD-9).

A file inside those globs is left out of a run only because no product file imports it. That is not known when an
import written through an alias resolves to no project file (an alias declared in a bundler config, a shared package,
a form `alias_config` does not read) and its last segment is the name of such a file. The run then counts the file as
not checked (`unread_files`): a guess never makes it checked, and never lets it go unsaid.

An import counts only in alias form: it starts with `#`, `@/` or `~`, matches a declared pattern, or ends with a name
holding a dot (`…/Button.stories`), which a package name does not.
"""
from __future__ import annotations

import posixpath
from collections.abc import Iterable, Mapping

from ..config import imported_framework_files, in_framework_globs
from .import_resolve import RESOLVE_SUFFIXES, TS_FOR_JS, Aliases

_ALIAS_STARTS = ("#", "@/", "~")
_INDEX = "index"
Graph = dict[str, tuple[str, ...]]


def _without_suffix(name: str, suffixes: Iterable[str]) -> str:
    stem, suffix = posixpath.splitext(name)
    return stem if suffix in suffixes else name


def _names(files: frozenset[str]) -> dict[str, list[str]]:
    """Name an import may end with -> the files of the globs it may mean (an `index` file: its folder's name)."""
    out: dict[str, list[str]] = {}
    for rel in sorted(f for f in files if in_framework_globs(f)):
        name = posixpath.basename(rel)
        stem = _without_suffix(name, RESOLVE_SUFFIXES)
        for key in {posixpath.basename(posixpath.dirname(rel))} if stem == _INDEX else {name, stem}:
            out.setdefault(key, []).append(rel)
    return out


def _last_segment(spec: str) -> str:
    folder, _, name = spec.split("?", 1)[0].rpartition("/")
    name = _without_suffix(name, TS_FOR_JS)
    return posixpath.basename(folder) if name == _INDEX else name


def _may_name(files: frozenset[str], specs: Mapping[str, tuple[str, ...] | None], aliases: Aliases) -> Graph:
    names = _names(files)
    if not names:
        return {}
    out: Graph = {}
    for rel, found in specs.items():
        targets: list[str] = []
        for spec in found or ():
            last = _last_segment(spec)
            if last not in names or spec.startswith((".", "/")) or "://" in spec:
                continue
            alias = spec.startswith(_ALIAS_STARTS) or "." in last or aliases.declares(spec, rel)
            if alias and aliases.resolve(spec, rel, files) is None:
                targets += names[last]
        if targets:
            out[rel] = tuple(dict.fromkeys(targets))
    return out


def unresolved_framework_files(files: frozenset[str], specs: Mapping[str, tuple[str, ...] | None], aliases: Aliases,
                               graph: Graph) -> frozenset[str]:
    """Files of the globs product code reaches only when some unresolved imports mean them (see the module text)."""
    maybe = _may_name(files, specs, aliases)
    if not maybe:
        return frozenset()
    joined = {rel: (*graph.get(rel, ()), *maybe.get(rel, ())) for rel in {*graph, *maybe}}
    return imported_framework_files(joined) - imported_framework_files(graph)
