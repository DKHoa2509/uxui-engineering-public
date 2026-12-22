"""The static import specifiers of each JS/TS file of the import graph, through the specifier store (perf).

`import_graph` asks for the specifiers of every JS/TS file of the project; these readers answer from the store
(`cache.specifiers`) when the content is known and parse it (`import_parse`) only when it is not, so a run gives the
same graph as one that parses every file:

- `disk_specs` (`changed`, `full`): a file whose `os.stat` signature is the stored one is not read; any other file is
  read whole (`OSError`: not readable, no import, as `import_graph.project_reader` does) and its bytes hashed.
- `index_specs` (`staged`, AD-13): the content key of an index entry is its blob id; only the blobs of unknown
  entries and the `tsconfig`/`jsconfig` files are read, with one `git` call.
Callers check first that the parser loads (`parser_loads`): with no parser, `import_graph` keeps its uncached path,
which reports the graph as not known.
"""
from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath

from ..kernel import UnavailableError, git_read_blobs
from .adapters import TSX_GRAMMAR, TYPESCRIPT_GRAMMAR, AdapterDependencyMissing, grammar_for, language
from .cache import SpecifierStore
from .import_parse import parse_specifiers
from .import_resolve import ALIAS_CONFIG_NAMES
from .index_view import IndexView
from .source_text import source_text

NO_GIT = "NO_GIT"
Specs = dict[str, "tuple[str, ...] | None"]  # source file -> its specifiers (None: no content, no import)
ReadText = Callable[[str], "str | None"]
StatSig = tuple[int, int, int, int, int]


def parser_loads() -> bool:
    """Whether `static_imports` can parse (both grammars load)."""
    try:
        language(TSX_GRAMMAR)
        language(TYPESCRIPT_GRAMMAR)
    except AdapterDependencyMissing:
        return False
    return True


def _stat(path: Path) -> StatSig | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def run_start_ns() -> int:
    """Clock read once per run: signatures written at or after it (less the racy window) are not kept."""
    return time.time_ns()


def disk_specs(root: Path, sources: Iterable[str], store: SpecifierStore, workers: int,
               disk_name: Callable[[str], str] = str) -> Specs:
    """Specifiers of the work tree files `sources` (see the module text)."""
    started_ns = run_start_ns()
    out: Specs = {}
    todo: list[tuple[str, str, StatSig | None, bytes]] = []
    for rel in sources:
        path = root / disk_name(rel)
        sig = _stat(path)
        known = None if sig is None else store.known(rel, sig)
        if known is not None:
            out[rel] = known
            store.tally.count(True)
            continue
        try:
            data = path.read_bytes()
        except OSError:
            out[rel] = None  # listed but gone from the work tree: no content, no import
            continue
        key = f"{grammar_for(rel)}:sha256-{hashlib.sha256(data).hexdigest()}"
        found = store.lookup(key)
        store.tally.count(found is not None)
        if found is None:
            out[rel] = None
            todo.append((rel, key, sig, data))
        else:
            out[rel] = found
            store.record(key, found, rel, sig, started_ns)
    parsed = parse_specifiers([(data, rel) for rel, _, _, data in todo], workers)
    for (rel, key, sig, _), found in zip(todo, parsed):
        out[rel] = found
        store.record(key, found, rel, sig, started_ns)
    return out


def index_specs(view: IndexView, files: frozenset[str], sources: Iterable[str], store: SpecifierStore,
                workers: int) -> tuple[ReadText, Specs]:
    """(text of a `tsconfig`/`jsconfig` file of the index, specifiers of the index entries) of a staged run."""
    listed = list(sources)
    keys = {rel: f"{grammar_for(rel)}:git-{view.entries[rel]}" for rel in listed if rel in view.entries}
    out: Specs = {rel: store.lookup(keys[rel]) if rel in keys else None for rel in listed}
    unknown = [rel for rel in keys if out[rel] is None]
    store.tally.count_all(out[rel] is not None for rel in keys)
    configs = sorted(f for f in files if PurePosixPath(f).name in ALIAS_CONFIG_NAMES and f in view.entries)
    wanted = [*unknown, *configs]
    blobs = git_read_blobs(view.top, [view.entries[rel] for rel in wanted], view.timeout) if wanted else {}
    if blobs is None:
        raise UnavailableError("git could not read the index content", reason_code=NO_GIT)
    for rel, found in zip(unknown, parse_specifiers([(blobs[view.entries[rel]], rel) for rel in unknown], workers)):
        out[rel] = found
    for rel, key in keys.items():
        found = out[rel]
        if found is not None:
            store.record(key, found)
    texts = {rel: source_text(blobs[view.entries[rel]], "replace") for rel in configs}
    return (lambda rel: texts[rel] if rel in texts else view.entry_text(rel)), out  # `extends` targets: any index file
