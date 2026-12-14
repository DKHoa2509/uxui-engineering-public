"""The import specifiers of every JS/TS file of one project, kept between verify runs (perf of `changed`/`staged`).

The import graph (`verify.import_graph`) parses every JS/TS file of the project in every run, whatever the scope: a
narrow run still needs the whole graph (AD-9: which Framework test/story files are File UI changes the counts it
reports). Parsing is the costly part, and its result, the specifiers written in one file, is a pure function of the
file's bytes and grammar. This store keeps it:

- `specs`: content key -> specifiers. The content key names the bytes exactly: `<grammar>:sha256-<hex>` of the bytes
  read from disk, or `<grammar>:git-<blob id>` of an index entry (a staged run). A different tree, branch or copy
  gives a different key for any changed byte, so no entry is ever used for other content.
- `stats` (disk only): project file -> its `os.stat` signature (device, inode, size, mtime, ctime in ns) and the
  content key read at that signature, so a file not touched since is not read again (any write moves `ctime`). As
  git does, a file whose mtime or ctime is within `RACY_WINDOW_NS` of the run's start is stored without a signature
  (a later write in the same clock tick could keep it): it is read again next run.

One bundle file per project root and source (`disk`/`index`) in the private verify cache directory (`store.CacheDir`:
private, owner-checked, `O_NOFOLLOW`); the bundle name also holds the CLI version, `SPECIFIERS_SCHEMA_VERSION` and the
parser versions. The file is `<sha256 of the body>\\n<body>`: a body that does not match its hash, is not JSON or does
not have exactly the expected shape is ignored whole (every file parsed again). Never anything but strings and ints.
Only entries this run used are written back, so the bundle follows the current tree.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path
from typing import Any

from ...kernel import VERSION
from .sealed import seal, unseal
from .store import CacheDir
from .tally import CacheTally

SPECIFIERS_SCHEMA_VERSION = "1"
BUNDLE_PREFIX = "import-specifiers-"
# Largest bundle read or written: about 300 bytes per JS/TS file, so room for ~400k files; a larger one is not kept.
MAX_BUNDLE_BYTES = 128 * 1024 * 1024
# Coarsest file time granularity in common use (FAT: 2 s): a file written this close to the save keeps no signature.
RACY_WINDOW_NS = 2_000_000_000
# Packages whose parse results the bundle holds (`adapters.jsx_parse`); their versions are part of the bundle name.
PARSER_PACKAGES = ("tree-sitter", "tree-sitter-typescript")
StatSig = tuple[int, int, int, int, int]  # st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns


def _parser_versions() -> list[str] | None:
    try:
        return [metadata.version(p) for p in PARSER_PACKAGES]
    except metadata.PackageNotFoundError:
        return None  # versions unknown: the store is not kept on disk (a parser upgrade must never reuse entries)


def bundle_name(root: Path, source: str) -> str | None:
    versions = _parser_versions()
    if versions is None:
        return None
    parts = [VERSION, SPECIFIERS_SCHEMA_VERSION, versions, source, str(root)]
    return BUNDLE_PREFIX + hashlib.sha256(json.dumps(parts).encode("utf-8")).hexdigest()


def _is_specs(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(s, str) for s in value)


def _is_stat(value: Any) -> bool:
    return (isinstance(value, list) and len(value) == 6 and all(type(v) is int for v in value[:5])
            and isinstance(value[5], str))


def _decode(data: bytes | None) -> tuple[dict[str, list[Any]], dict[str, list[str]]]:
    """(stats, specs) of a bundle; empty when it is missing or anything about it is wrong."""
    doc = unseal(data)
    if not isinstance(doc, dict) or set(doc) != {"stats", "specs"}:
        return {}, {}
    stats, specs = doc["stats"], doc["specs"]
    if not (isinstance(stats, dict) and isinstance(specs, dict) and all(map(_is_stat, stats.values()))
            and all(map(_is_specs, specs.values())) and all(s[5] in specs for s in stats.values())):
        return {}, {}
    return stats, specs


@dataclass
class SpecifierStore:
    """Specifiers by content key and content keys by file signature, loaded from and saved to one bundle."""

    cache: CacheDir
    name: str | None
    stats: dict[str, list[Any]] = field(default_factory=dict)
    specs: dict[str, list[str]] = field(default_factory=dict)
    used_stats: dict[str, list[Any]] = field(default_factory=dict)
    used_specs: dict[str, list[str]] = field(default_factory=dict)
    tally: CacheTally = field(default_factory=CacheTally)  # Story 7.6a: files known (hit) or parsed again (miss)

    def known(self, rel: str, sig: StatSig) -> tuple[str, ...] | None:
        """The specifiers of `rel` when its signature is the stored one (the file was not read again)."""
        entry = self.stats.get(rel)
        if entry is None or tuple(entry[:5]) != sig or entry[5] not in self.specs:
            return None
        self.used_stats[rel] = entry
        self.used_specs[entry[5]] = self.specs[entry[5]]
        return tuple(self.specs[entry[5]])

    def lookup(self, key: str) -> tuple[str, ...] | None:
        found = self.specs.get(key)
        if found is None:
            return None
        self.used_specs[key] = found
        return tuple(found)

    def record(self, key: str, specifiers: tuple[str, ...], rel: str | None = None, sig: StatSig | None = None,
               now_ns: int = 0) -> None:
        """Keep `specifiers` under `key`, and the signature of `rel` unless it is racy (see the module text)."""
        self.used_specs[key] = list(specifiers)
        if rel is not None and sig is not None and max(sig[3], sig[4]) < now_ns - RACY_WINDOW_NS:
            self.used_stats[rel] = [*sig, key]

    def save(self) -> None:
        """Write the entries this run used, when they differ from the loaded bundle."""
        if self.name is None or (self.used_stats == self.stats and self.used_specs == self.specs):
            return
        data = seal({"stats": self.used_stats, "specs": self.used_specs})
        if len(data) <= MAX_BUNDLE_BYTES:
            self.cache.put_bytes(self.name, data)


def open_specifiers(cache: CacheDir, root: Path, source: str) -> SpecifierStore:
    """The store of the project at `root` for `source` (`disk` or `index`); in memory only when the cache is off."""
    name = bundle_name(root, source) if cache.on else None
    if name is None:
        return SpecifierStore(cache, None)
    stats, specs = _decode(cache.get_bytes(name, MAX_BUNDLE_BYTES))
    return SpecifierStore(cache, name, stats, specs)
