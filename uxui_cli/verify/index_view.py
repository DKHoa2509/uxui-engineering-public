"""The project as the git index holds it, for `--scope staged` (review H-5; AD-13).

A `staged` run checks what the commit will contain: the Scope files (`scope.resolve_scope`), and also the project
config, the governance files it names (exception register, performance budget, support matrix) and the targets of
HTML links come from the index, never from the work tree. Only regular index entries (modes 100644, 100755) are
files; a symlink or gitlink entry is not. Directories are not content: `sourceRoots`/`generatedRoots` are still
checked on disk. Paths are project-relative POSIX NFC.
Inside a commit hook the index is the one git built for that commit (`index_file`, `kernel.git_hook_index_file`): it is
found once per run, here, and every other index read of the run (`scope`, `project_files`) is given the same one.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from ..kernel import (InvalidError, UnavailableError, git_hook_index_file, git_index, git_read_blobs, git_work_tree_root,
                      source_inside)
from .cache import CacheDir, CacheTally, cached_blob, keep_blob, open_cache
from .scope import nfc, register_path
from .source_text import source_text

# Index modes read as file content (regular, executable), as `scope` reads Scope files.
_REGULAR_MODES = frozenset({"100644", "100755"})
NO_GIT = "NO_GIT"
# Blobs asked of one `git cat-file --batch`: its whole output is held in memory and must fit the git timeout.
BLOBS_PER_CALL = 500
MISSING_PATH = "MISSING_PATH"
# Text of `kernel.source_inside` for a path that does not exist (alpha.1 wording), so messages do not depend on scope.
MISSING_PATH_MESSAGE = "Missing path: {path}"


@dataclass(frozen=True)
class IndexView:
    """Regular files of the index under the project root: project-relative path -> blob id."""

    root: Path
    top: Path
    entries: Mapping[str, str]
    timeout: float
    index_file: Path | None = None  # the index of the commit being made, None: the usual index of the work tree
    # Blobs read in this run, and the private verify cache (`cache.blobs`) they are also kept in (perf).
    _read: dict[str, bytes] = field(default_factory=dict, compare=False, repr=False)
    _cache: list[CacheDir] = field(default_factory=list, compare=False, repr=False)
    # Story 7.6a: blobs found in the verify cache (hit) or read from git and kept (miss), while the cache is on.
    cache_tally: CacheTally = field(default_factory=CacheTally, compare=False, repr=False)

    def read_blob(self, oid: str) -> bytes | None:
        """Content of the blob `oid`; None when git cannot read it."""
        if oid in self._read:
            return self._read[oid]
        if not self._cache:
            self._cache.append(open_cache())
        data = cached_blob(self._cache[0], oid)
        self.cache_tally.count(data is not None if self._cache[0].on else None)
        if data is None:
            blobs = git_read_blobs(self.top, [oid], self.timeout)
            if blobs is None:
                return None
            data = blobs[oid]
            keep_blob(self._cache[0], oid, data)
        self._read[oid] = data
        return data

    def prefetch(self, rels: Iterable[str]) -> None:
        """Read the listed files `rels` ahead, those the verify cache does not hold in few `git` calls: one process a
        file is most of a run on a large project. A batch git cannot read is left to `read_blob`, which reports it."""
        if not self._cache:
            self._cache.append(open_cache())
        cache, missing = self._cache[0], []
        for oid in dict.fromkeys(self.entries[rel] for rel in rels if rel in self.entries):
            if oid in self._read:
                continue
            data = cached_blob(cache, oid)
            if data is None:
                missing.append(oid)
                continue
            self.cache_tally.count(True if cache.on else None)
            self._read[oid] = data
        for start in range(0, len(missing), BLOBS_PER_CALL):
            blobs = git_read_blobs(self.top, missing[start:start + BLOBS_PER_CALL], self.timeout)
            for oid, data in (blobs or {}).items():
                self.cache_tally.count(False if cache.on else None)
                keep_blob(cache, oid, data)
                self._read[oid] = data

    def rel(self, path: str | Path) -> str:
        """Project-relative POSIX NFC form of `path` (checked like every source path: no traversal, no symlink)."""
        return nfc(source_inside(self.root, path, exists=False).relative_to(self.root).as_posix())

    def is_file(self, path: str | Path) -> bool:
        return self.rel(path) in self.entries

    def exists(self, path: str | Path) -> bool:
        """A file of the index, or a directory holding one."""
        rel = self.rel(path)
        return rel == "." or rel in self.entries or any(PurePosixPath(p).is_relative_to(rel) for p in self.entries)

    def read_bytes(self, path: str | Path) -> bytes:
        rel = self.rel(path)
        if rel not in self.entries:
            raise InvalidError(MISSING_PATH_MESSAGE.format(path=path), reason_code=MISSING_PATH)
        data = self.read_blob(self.entries[rel])
        if data is None:
            raise UnavailableError("git could not read the index content", reason_code=NO_GIT)
        return data

    def read_text(self, path: str | Path) -> str:
        return self.read_bytes(path).decode("utf-8")

    def entry_text(self, rel: str) -> str | None:
        """Text of the index entry `rel` (project-relative POSIX), bytes not UTF-8 replaced; None when the index holds
        no such file, as the work-tree reader of the import graph gives for a missing one. The graph's readers fall
        back to it for a file they did not read ahead (a relative `tsconfig` `extends` target, AD-13)."""
        if rel not in self.entries:
            return None
        data = self.read_blob(self.entries[rel])
        if data is None:
            raise UnavailableError("git could not read the index content", reason_code=NO_GIT)
        return source_text(data, "replace")


def index_view(project_root: Path, timeout: float) -> IndexView:
    """The index of the work tree holding `project_root`, limited to the project (`NO_GIT` when there is none)."""
    root = Path(project_root).resolve()
    top = git_work_tree_root(root, timeout)
    index_file = git_hook_index_file(top, timeout) if top is not None else None
    index = git_index(top, timeout, index_file) if top is not None else None
    if top is None or index is None or not root.is_relative_to(top.resolve()):
        raise UnavailableError(f"git could not list the index of {root}", reason_code=NO_GIT)
    top = top.resolve()
    prefix = root.relative_to(top).as_posix()
    entries: dict[str, str] = {}
    names: dict[str, str] = {}
    for path, (mode, oid) in index.items():
        if mode not in _REGULAR_MODES:
            continue
        rel = path if prefix == "." else (path[len(prefix) + 1:] if path.startswith(prefix + "/") else None)
        if rel is not None:
            entries[register_path(names, rel)] = oid
    return IndexView(root, top, entries, timeout, index_file)
