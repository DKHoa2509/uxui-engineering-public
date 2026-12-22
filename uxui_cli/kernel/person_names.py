"""Whether two names written by hand mean the same person (EXC-002: a reviewer is not the owner)."""
from __future__ import annotations

import unicodedata


def _folded(name: str) -> str:
    return unicodedata.normalize("NFC", " ".join(unicodedata.normalize("NFC", name).split()).casefold())


def same_person(a: str, b: str) -> bool:
    """`a` and `b` compared without letter case, extra white space or Unicode form (accents still count)."""
    return _folded(a) == _folded(b)
