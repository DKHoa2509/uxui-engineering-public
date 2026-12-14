"""The verify cache directory (Story 6.10a; AD-21, AD-24): private, outside the Consumer repo, atomic, never trusted
blindly.

`open_cache` gives the per-user directory under the system temp directory (`tempfile.gettempdir()`), created with
mode `0700`. It is used only when it is a real directory (not a symlink) owned by the current user with no group or
other permission bit. On a platform where that cannot be checked (no `os.getuid`, e.g. Windows ACLs) the cache is
off. Whenever the cache is off, `CacheDir.warning` says why: the caller writes it to stderr (stdout stays the
Envelope, AD-24) and the run goes on uncached with the same result.

Entries: one JSON file per key (`<sha256>.json`), written to a temporary file in the same directory then renamed
(`os.replace`); an entry over `MAX_ENTRY_BYTES`, unreadable or not JSON is a miss.
"""
from __future__ import annotations

import json
import os
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CACHE_DIR_PREFIX = "uxui-verify-cache-"
PRIVATE_MODE = 0o700
# Group/other permission bits: any of them set means another user may read or plant entries.
_SHARED_BITS = 0o077
# Largest entry read or written (facts of one very large source file stay well under it).
MAX_ENTRY_BYTES = 16 * 1024 * 1024
ENTRY_SUFFIX = ".json"
WARN_PREFIX = "uxui verify: cache off: "
NO_OWNER_CHECK = "file ownership cannot be checked on this platform"
NOT_PRIVATE = "cache directory is not a private directory of this user: "
CANNOT_CREATE = "cache directory cannot be created: "


@dataclass(frozen=True)
class CacheDir:
    path: Path | None
    warning: str | None = None

    @property
    def on(self) -> bool:
        return self.path is not None

    def get(self, key: str) -> Any | None:
        data = self.get_bytes(key, MAX_ENTRY_BYTES)
        try:
            return None if data is None else json.loads(data)
        except ValueError:
            return None  # not JSON: a miss

    def get_bytes(self, key: str, limit: int) -> bytes | None:
        """The bytes of entry `key`, None when missing, unreadable or over `limit` bytes."""
        if self.path is None:
            return None
        entry = self.path / (key + ENTRY_SUFFIX)
        try:
            fd = os.open(entry, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "rb") as handle:
                data = handle.read(limit + 1)
        except OSError:
            return None  # missing or unreadable: a miss
        return None if len(data) > limit else data

    def put(self, key: str, value: Any) -> None:
        data = json.dumps(value, separators=(",", ":")).encode("utf-8")
        if len(data) <= MAX_ENTRY_BYTES:
            self.put_bytes(key, data)

    def put_bytes(self, key: str, data: bytes) -> None:
        """Write entry `key` atomically (temp file in the same directory, then `os.replace`)."""
        if self.path is None:
            return
        try:
            fd, tmp = tempfile.mkstemp(dir=self.path, suffix=".tmp")
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp, self.path / (key + ENTRY_SUFFIX))
        except OSError:
            return  # a cache that cannot be written is only slower


def _private(path: Path, uid: int) -> bool:
    info = os.lstat(path)
    return stat.S_ISDIR(info.st_mode) and info.st_uid == uid and not info.st_mode & _SHARED_BITS


def open_cache(base: Path | None = None) -> CacheDir:
    getuid = getattr(os, "getuid", None)
    if getuid is None:
        return CacheDir(None, WARN_PREFIX + NO_OWNER_CHECK)
    uid = getuid()
    path = Path(base or tempfile.gettempdir()) / f"{CACHE_DIR_PREFIX}{uid}"
    try:
        path.mkdir(mode=PRIVATE_MODE, exist_ok=True)
        ok = _private(path, uid)
    except OSError as e:
        return CacheDir(None, WARN_PREFIX + CANNOT_CREATE + str(e))
    return CacheDir(path) if ok else CacheDir(None, WARN_PREFIX + NOT_PRIVATE + str(path))
