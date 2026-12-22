"""The text of a Managed block whose marker lines someone removed (AD-8). Pure.

Without its markers the block looks like user text, so writing a new one leaves the instructions twice. Its text is
still provable: put between the markers again, it hashes to the recorded `blockSha256`. `find_unmarked_block` looks
from each block title downwards, one hash per line, so it reads the file a bounded number of times whatever it holds.
Text that hashes to nothing recorded is the user's: never replaced or removed, only reported (`has_stray_title`).
"""
from __future__ import annotations

import hashlib
from typing import Collection

from ..hosts import BODY_TITLE

# Bounds of the search. A body is about 50 lines (one per Skill and a few sections); a file holds one copy, two when an
# older CLI added a second one.
MAX_BLOCK_LINES = 400
MAX_TITLES = 8
_NEWLINES = ("\n", "\r\n")  # a block recorded in a checkout with the other line ending is the same block


def _lines(text: str) -> list[tuple[int, str]]:
    """(offset, line without its line ending) of `text`; only LF and CRLF end a line."""
    out: list[tuple[int, str]] = []
    at = 0
    for raw in text.split("\n"):
        out.append((at, raw.removesuffix("\r")))
        at += len(raw) + 1
    return out


def find_unmarked_block(text: str, markers: tuple[str, str], hashes: Collection[str]) -> tuple[int, int] | None:
    """(start, end) of the first title whose text, put between `markers`, hashes to one of `hashes`."""
    if not hashes or BODY_TITLE not in text:
        return None
    start, end = markers
    lines = _lines(text)
    titles = [i for i, (_, line) in enumerate(lines) if line == BODY_TITLE][:MAX_TITLES]
    for first in titles:
        running = {nl: hashlib.sha256((start + nl).encode("utf-8")) for nl in _NEWLINES}
        for offset, line in lines[first:first + MAX_BLOCK_LINES]:
            for nl, digest in running.items():
                digest.update(line.encode("utf-8"))
                closed = digest.copy()
                closed.update((nl + end).encode("utf-8"))
                if closed.hexdigest() in hashes:
                    return lines[first][0], offset + len(line)
                digest.update(nl.encode("utf-8"))
    return None


def has_stray_title(text: str, block: tuple[int, int] | None) -> bool:
    """Whether a block title stands on a line of its own outside `block` (the marked Managed block of `text`)."""
    outside = text if block is None else text[:block[0]] + "\n" + text[block[1]:]
    return any(line == BODY_TITLE for _, line in _lines(outside))
