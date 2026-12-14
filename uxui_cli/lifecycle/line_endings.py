"""Line-ending-insensitive comparison of managed text for drift (Story 8.7; owner decision 2026-12-13; AD-8).

A managed text file or Managed block whose bytes differ from the recorded hash only in line endings (LF vs CRLF, as
git `core.autocrlf` checks files out on Windows) is not a modification. Only drift decisions use this: `managed_drift`
(`doctor`, `status`, the write-command guards), the Managed block merge and removal, and `uninstall`'s ownership
check (`ownership_class.classify` with `data`). Recovery keeps exact hashes: it restores only what it proves byte for
byte.
Binary data (not UTF-8, or holding a NUL byte) is compared exactly.
"""
from __future__ import annotations

from ..kernel import sha256_bytes

_CRLF, _LF, _NUL = b"\r\n", b"\n", b"\x00"


def _is_text(data: bytes) -> bool:
    if _NUL in data:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def line_ending_variants(data: bytes) -> tuple[bytes, ...]:
    """`data`, then (text only) its all-LF and all-CRLF forms."""
    if not _is_text(data):
        return (data,)
    lf = data.replace(_CRLF, _LF)
    return tuple(dict.fromkeys((data, lf, lf.replace(_LF, _CRLF))))


def same_text(data: bytes, expected_sha256: str | None) -> bool:
    """Whether `data` equals the content hashed as `expected_sha256` up to line endings."""
    return expected_sha256 is not None and any(sha256_bytes(v) == expected_sha256 for v in line_ending_variants(data))

