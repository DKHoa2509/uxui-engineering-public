"""The static import graph of a project, built by the engine for the File UI selection (Stories 6.2/6.3; FR-22; AD-9).

`config.imported_framework_files` decides which files of the Framework test/story globs are File UI (a file outside
the globs imports them, directly or through other files inside the globs); this module builds the graph it walks:
every JS/TS file of the project (`IMPORT_SOURCE_SUFFIXES`, outside `vendor/rulebook/`) is parsed with the JSX/TSX
adapter's parser (`adapters.static_imports`: `import`, `export … from`, `import()` / `require()` with a static
string) and each specifier is resolved to a project file (`import_resolve`: relative paths, the aliases of `tsconfig` /
`jsconfig` and of `package.json` `imports`); `import_unresolved` finds the files an unresolved alias may name. No code of the Consumer repo is run (AD-2).

The graph is built only when the project has a file inside the globs a run could read; otherwise nothing is parsed.
When the parser cannot be loaded the graph is not known (`complete` False): the caller must not infer "no import",
so it keeps every file inside the globs unchecked (`NOT_RUN` / `ADAPTER_DEPENDENCY_MISSING`) and the run is never
`PASS`. A file with a recovered syntax error gives the imports of the parts the parser read.

A verify run (`project_import_graph`) takes each file's specifiers from the private specifier store when its content
is known (`import_specs`, `cache.specifiers`): the same graph as parsing every file, without parsing unchanged files
again (a `changed`/`staged` run still needs the whole graph, AD-9). The resolved graph is kept too
(`cache.graph_memo`), keyed by everything resolution reads: the project paths, the aliases (`alias_config`) and each
file's specifiers; a run whose inputs differ in any way resolves again.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from ..config import in_framework_globs
from ..frameworkdata import in_project_runtime_dir
from ..kernel import UnavailableError, git_read_blobs
from .adapters import AdapterDependencyMissing, static_imports
from .alias_config import ALIAS_CONFIG_NAMES, alias_configs, manifest_files, package_imports
from .cache import CacheDir, CacheTally, graph_key, open_graph_memo, open_specifiers
from .import_resolve import PACKAGE_IMPORT, Aliases
from .import_specs import Specs, disk_specs, index_specs, parser_loads
from .import_unresolved import unresolved_framework_files
from .index_view import IndexView
from .source_text import source_text

# Files whose imports are read: every suffix of the JSX/TSX adapter's two grammars (AD-11).
IMPORT_SOURCE_SUFFIXES = frozenset({".ts", ".mts", ".cts", ".tsx", ".jsx", ".js", ".mjs", ".cjs"})
NO_GIT = "NO_GIT"
DISK_SOURCE, INDEX_SOURCE = "disk", "index"  # specifier store of the work tree / of the index (staged)
ReadText = Callable[[str], "str | None"]
# Names an alias config, or a config it extends or references, usually has (others are read one by one).
_CONFIG_FILE = re.compile(r"(?:ts|js)config[^/]*\.json")


@dataclass(frozen=True)
class GraphBuild:
    """`graph`: project file -> project files it imports statically; `complete` False: the parser could not be
    loaded, so the graph is unknown (never read as "no import"); `unresolved`: `import_unresolved`."""

    graph: dict[str, tuple[str, ...]] = field(default_factory=dict)
    complete: bool = True
    unresolved: frozenset[str] = frozenset()
    cache: CacheTally = field(default_factory=CacheTally, compare=False)  # Story 7.6a: specifiers and graph memo


def needs_graph(paths: Iterable[str], readable: Callable[[str], bool]) -> bool:
    """Whether some project file inside the Framework test/story globs could be read by a run (`readable`)."""
    return any(in_framework_globs(p) and readable(p) for p in paths)


def _sources(files: frozenset[str]) -> list[str]:
    return sorted(p for p in files if PurePosixPath(p).suffix.lower() in IMPORT_SOURCE_SUFFIXES
                  and not in_project_runtime_dir(p))


def project_reader(root: Path, files: Iterable[str], view: IndexView | None,
                   disk_name: Callable[[str], str] = str) -> ReadText:
    """Text of the graph's input files: from the work tree, or (`--scope staged`, AD-13) from the index, read with
    one `git` call. Not UTF-8 bytes are replaced: only import specifiers are looked for."""
    if view is None:
        def read_disk(rel: str) -> str | None:
            try:
                return source_text((root / disk_name(rel)).read_bytes(), "replace")
            except OSError:
                return None  # listed but gone from the work tree: no content, no import
        return read_disk
    known = frozenset(files)
    wanted = [rel for rel in _sources(known) + sorted(f for f in known if PurePosixPath(f).name in ALIAS_CONFIG_NAMES)
              if rel in view.entries]
    blobs = git_read_blobs(view.top, [view.entries[rel] for rel in wanted], view.timeout) if wanted else {}
    if blobs is None:
        raise UnavailableError("git could not read the index content", reason_code=NO_GIT)
    texts = {rel: source_text(blobs[view.entries[rel]], "replace") for rel in wanted}
    return lambda rel: texts[rel] if rel in texts else view.entry_text(rel)  # `extends` targets: any index file


def _aliases(files: frozenset[str], specs: Specs, read: ReadText, view: IndexView | None = None) -> Aliases:
    """The aliases of the project; `package.json` files are read only when some import may need them (`#x`)."""
    if view is not None:  # one git call for the configs any of them may extend or reference
        view.prefetch(f for f in files if _CONFIG_FILE.fullmatch(PurePosixPath(f).name))
    configs = alias_configs(files, read)
    if not any(spec.startswith(PACKAGE_IMPORT) for found in specs.values() for spec in found or ()):
        return Aliases(configs)
    if view is not None:
        view.prefetch(manifest_files(files))
    return Aliases(configs, package_imports(files, read))


def _graph(files: frozenset[str], aliases: Aliases, specs: Specs) -> dict[str, tuple[str, ...]]:
    graph: dict[str, tuple[str, ...]] = {}
    for rel, found in specs.items():
        targets = (aliases.resolve(spec, rel, files) for spec in found or ())
        resolved = tuple(dict.fromkeys(t for t in targets if t is not None and t != rel))
        if resolved:
            graph[rel] = resolved
    return graph


def _memo_parts(files: frozenset[str], aliases: Aliases, specs: Specs) -> list[object]:
    """Every input of `_graph`'s resolution, JSON-ready (the key of `cache.graph_memo`)."""
    return [sorted(files), *([[d, c.as_json()] for d, c in sorted(found.items())]
                             for found in (aliases.configs, aliases.packages)),
            [[rel, None if found is None else list(found)] for rel, found in specs.items()]]


def build_import_graph(paths: Iterable[str], read: ReadText) -> GraphBuild:
    """The import graph of the project files `paths` (`read`: a project file's text, None when it cannot be read)."""
    files = frozenset(paths)
    specs: Specs = {}
    try:
        for rel in _sources(files):
            text = read(rel)
            specs[rel] = None if text is None else static_imports(text, rel).specifiers
    except AdapterDependencyMissing:
        return GraphBuild({}, complete=False)
    aliases = _aliases(files, specs, read)
    graph = _graph(files, aliases, specs)
    return GraphBuild(graph, unresolved=unresolved_framework_files(files, specs, aliases, graph))


def project_import_graph(root: Path, paths: Iterable[str], view: IndexView | None,
                         readable: Callable[[str], bool], cache: CacheDir, workers: int,
                         disk_name: Callable[[str], str] = str) -> GraphBuild:
    """The graph of a verify run: built only when some file inside the globs could be read (`readable`); each file's
    specifiers come from the specifier store of `cache` when its content is known (module text); unknown files are
    parsed in up to `workers` processes (`import_parse`)."""
    listed = list(paths)
    if not needs_graph(listed, readable):
        return GraphBuild()
    if not parser_loads():
        return build_import_graph(listed, project_reader(root, listed, view, disk_name))  # not known: `complete` False
    files = frozenset(listed)
    sources = _sources(files)
    store = open_specifiers(cache, root, DISK_SOURCE if view is None else INDEX_SOURCE)
    if view is None:
        read = project_reader(root, listed, None, disk_name)
        specs = disk_specs(root, sources, store, workers, disk_name)
    else:
        read, specs = index_specs(view, files, sources, store, workers)
    store.save()
    aliases = _aliases(files, specs, read, view)
    memo = open_graph_memo(cache, root, DISK_SOURCE if view is None else INDEX_SOURCE)
    key = graph_key(_memo_parts(files, aliases, specs))
    graph = memo.get(key)
    store.tally.count(graph is not None)
    if graph is None:
        graph = _graph(files, aliases, specs)
        memo.put(key, graph)
    return GraphBuild(graph, unresolved=unresolved_framework_files(files, specs, aliases, graph), cache=store.tally)
