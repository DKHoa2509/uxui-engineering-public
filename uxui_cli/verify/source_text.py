"""The text of a source file `verify` parses: UTF-8 without its byte order mark. Pure.

Editors on Windows write U+FEFF first: it is no character of the file (no JSON or CSS parser of ours skips it), and a
position counts from the character after it. Files the CLI writes back are not read here: they keep their mark.
"""
from __future__ import annotations

BOM = "\ufeff"


def without_bom(text: str) -> str:
    return text.removeprefix(BOM)


def source_text(data: bytes, errors: str = "strict") -> str:
    return without_bom(data.decode("utf-8", errors))
