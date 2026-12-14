"""Git blob contents kept between `--scope staged` runs (perf; AD-13).

A staged run reads config and token files from the index one blob at a time (`index_view.IndexView.blob`), one
`git` process each. A blob id names its content: an entry is used only when the git object hash of the stored bytes
(`blob <size>\\0<bytes>`, SHA-1 or SHA-256 by the id's length) is the id, so a corrupted, truncated or planted entry
is a miss and git is asked again. Blobs over `BLOB_MAX_BYTES` are not kept: the cap is the largest index file a
staged run reads (the Baseline, `baseline_read.BASELINE_MAX_BYTES`), so a repeat staged run of a target repo with a
large Baseline (Story 7.6: ~43 MB) reuses it instead of reading it from git again.
"""
from __future__ import annotations

import hashlib

from .store import CacheDir

BLOB_PREFIX = "git-blob-"
# Hex length of a SHA-1 object id; a SHA-256 repository (`extensions.objectFormat`) has 64.
SHA1_HEX_LEN, SHA256_HEX_LEN = 40, 64
# Largest blob kept: equal to the largest Baseline read (`baseline_read.BASELINE_MAX_BYTES`, test-checked).
BLOB_MAX_BYTES = 64 * 1024 * 1024
_HASHES = {SHA1_HEX_LEN: "sha1", SHA256_HEX_LEN: "sha256"}


def blob_id(data: bytes, length: int) -> str | None:
    """Git object id of `data` as a blob, in the format whose ids have `length` hex digits (None: unknown)."""
    name = _HASHES.get(length)
    if name is None:
        return None
    return hashlib.new(name, b"blob %d\0" % len(data) + data).hexdigest()


def cached_blob(cache: CacheDir, oid: str) -> bytes | None:
    if not cache.on or _HASHES.get(len(oid)) is None:
        return None
    data = cache.get_bytes(BLOB_PREFIX + oid, BLOB_MAX_BYTES)
    return data if data is not None and blob_id(data, len(oid)) == oid else None


def keep_blob(cache: CacheDir, oid: str, data: bytes) -> None:
    if cache.on and len(data) <= BLOB_MAX_BYTES and blob_id(data, len(oid)) == oid:
        cache.put_bytes(BLOB_PREFIX + oid, data)
