"""Sealed cache documents (perf; AD-21): `<sha256 of the body>\\n<JSON body>`.

A document whose body does not match its hash (truncated, corrupted, half-written by another tool) or is not JSON
reads as missing: the caller computes again. The caller still checks the shape of what it gets back.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

HASH_LEN = 64  # hex SHA-256
_SEPARATOR = b"\n"


def seal(doc: Any) -> bytes:
    body = json.dumps(doc, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(body).hexdigest().encode("ascii") + _SEPARATOR + body


def unseal(data: bytes | None) -> Any | None:
    if data is None or len(data) <= HASH_LEN or data[HASH_LEN:HASH_LEN + 1] != _SEPARATOR:
        return None
    body = data[HASH_LEN + 1:]
    if hashlib.sha256(body).hexdigest().encode("ascii") != data[:HASH_LEN]:
        return None
    try:
        return json.loads(body)
    except ValueError:
        return None
