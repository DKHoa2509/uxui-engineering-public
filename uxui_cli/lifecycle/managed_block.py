"""Managed block markers, parsing and merging in Host instruction files (AD-8; FR-01, FR-09, FR-11).

alpha.1 code moved unchanged from `uxui_cli/ownership.py` (Story 2.1c). The block body comes from `hosts`.
Story 2.4 (FR-1, FR-9; LC-06, LC-14): write commands read an instruction file only through
`decode_instruction_file` (not UTF-8 -> `NON_UTF8_FILE`) and `locate_managed_block` (marker pairs other
than 0 or 1 -> `AMBIGUOUS_MANAGED_BLOCK`); merging into a block the Ownership manifest does not track,
whose bytes differ from the block to write, is `UNMANAGED_COLLISION`.
Story 8.7 (owner decision 2026-12-13): a block that differs from the recorded or the new block only in line endings
(`line_endings.same_text`) is neither modified nor a collision.
A block whose marker lines are gone is found again by its recorded hash (`unmarked_block`): replaced in place, or
removed; text that no longer matches stays, and `stray_block_text` lets the plan warn about it.
"""
from __future__ import annotations

import re

from ..kernel import ConflictError, sha256_bytes
from .line_endings import same_text
from .unmarked_block import find_unmarked_block, has_stray_title

MARKER_ID_DEFAULT = "uxui-core"


def _marker_pair(marker_id: str) -> tuple[str, str]:
    return (
        f"<!-- uxui:managed:start id=\"{marker_id}\" -->",
        f"<!-- uxui:managed:end id=\"{marker_id}\" -->",
    )


def detect_newline(data: bytes) -> str:
    if b"\r\n" in data:
        return "\r\n"
    return "\n"


def render_managed_block(body: str, marker_id: str = MARKER_ID_DEFAULT, newline: str = "\n") -> str:
    start, end = _marker_pair(marker_id)
    normalized = body.replace("\r\n", "\n").strip("\n")
    return f"{start}\n{normalized}\n{end}".replace("\n", newline)


def extract_managed_block(text: str, marker_id: str = MARKER_ID_DEFAULT) -> tuple[int, int, str] | None:
    start, end = _marker_pair(marker_id)
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    m = pattern.search(text)
    if not m:
        return None
    return m.start(), m.end(), m.group(0)


def decode_instruction_file(data: bytes, rel: str) -> str:
    """Text of instruction file `rel`; bytes that are not UTF-8 stop the command (exit 4, not 5)."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ConflictError(
            f"{rel} is not UTF-8 (invalid byte at offset {e.start}); save it with UTF-8 encoding, "
            "then run the command again",
            reason_code="NON_UTF8_FILE",
            paths=[rel],
        ) from e


def locate_managed_block(text: str, rel: str, marker_id: str = MARKER_ID_DEFAULT) -> tuple[int, int, str] | None:
    """The one Managed block `marker_id` of `text` (start, end, block text), or None when it has no marker.

    Anything but zero markers or exactly one start marker followed by one end marker is ambiguous: the
    Framework cannot tell which bytes it owns, so no write command touches the file.
    """
    start, end = _marker_pair(marker_id)
    starts, ends = text.count(start), text.count(end)
    if starts == 0 and ends == 0:
        return None
    if starts == 1 and ends == 1 and text.index(start) < text.index(end):
        return extract_managed_block(text, marker_id)
    raise ConflictError(
        f"{rel} has {starts} start and {ends} end markers of Managed block '{marker_id}' (expected one pair, "
        "start before end); keep one pair, or remove every marker together with the text between them, then run the "
        "command again",
        reason_code="AMBIGUOUS_MANAGED_BLOCK",
        paths=[rel],
    )


def merge_managed_block(
    existing_bytes: bytes | None,
    body: str,
    *,
    rel: str,
    marker_id: str = MARKER_ID_DEFAULT,
    expected_prev_block_sha: str | None = None,
) -> tuple[bytes, str]:
    """Insert or update a managed block while preserving ALL unmanaged bytes & original line endings.

    `expected_prev_block_sha`: the block hash the Ownership manifest tracks for `rel`, None when untracked.
    Refuses overwrite if an existing managed block was modified by the user relative to expected_prev_block_sha,
    or if an untracked block differs from the new one (Story 2.4, LC-06).
    Returns (new_file_bytes, new_block_sha256).
    """
    if existing_bytes is None:
        nl = "\n"
        block = render_managed_block(body, marker_id, nl)
        out = (block + nl).encode("utf-8")
        return out, sha256_bytes(block.encode("utf-8"))

    nl = detect_newline(existing_bytes)
    text = decode_instruction_file(existing_bytes, rel)
    new_block = render_managed_block(body, marker_id, nl)
    new_sha = sha256_bytes(new_block.encode("utf-8"))

    found = locate_managed_block(text, rel, marker_id)
    if found is None:
        unmarked = find_unmarked_block(text, _marker_pair(marker_id), {new_sha, expected_prev_block_sha or new_sha})
        if unmarked is not None:
            return (text[:unmarked[0]] + new_block + text[unmarked[1]:]).encode("utf-8"), new_sha
        sep = "" if (not text or text.endswith(nl + nl)) else (nl if text.endswith(nl) else nl + nl)
        updated = text + sep + new_block + nl
        return updated.encode("utf-8"), new_sha

    s, e, old_block = found
    old_bytes = old_block.encode("utf-8")
    # Story 8.7: a block that differs from a hash only in line endings is the same block.
    if expected_prev_block_sha is None and not same_text(old_bytes, new_sha):
        raise ConflictError(
            f"Refusing to overwrite Managed block '{marker_id}' in {rel}: the Ownership manifest does not track it "
            "and its content differs; move that text out of the markers or remove them, then run the command again",
            reason_code="UNMANAGED_COLLISION",
            paths=[rel],
        )
    if expected_prev_block_sha and not same_text(old_bytes, expected_prev_block_sha) and not same_text(old_bytes, new_sha):
        raise ConflictError(
            f"Managed block '{marker_id}' was modified locally; refusing overwrite",
            reason_code="MODIFIED_MANAGED_BLOCK",
        )
    updated = text[:s] + new_block + text[e:]
    return updated.encode("utf-8"), new_sha


def stray_block_text(data: bytes, rel: str, marker_id: str = MARKER_ID_DEFAULT) -> bool:
    """Whether instruction file `rel` holds the title of a Managed block outside the marked one."""
    text = decode_instruction_file(data, rel)
    found = locate_managed_block(text, rel, marker_id)
    return has_stray_title(text, None if found is None else found[:2])


def remove_managed_block(
    existing_bytes: bytes,
    *,
    rel: str,
    marker_id: str = MARKER_ID_DEFAULT,
    expected_block_sha: str | None = None,
) -> tuple[bytes | None, bool]:
    """Remove an unchanged managed block.

    Returns (new_bytes_or_None_if_empty, removed_bool).
    If modified locally, returns (existing_bytes, False) without deleting customer edits.
    Not UTF-8 or ambiguous markers stop the command (Story 2.4): no part of any block is removed.
    """
    nl = detect_newline(existing_bytes)
    text = decode_instruction_file(existing_bytes, rel)
    found = locate_managed_block(text, rel, marker_id)
    if found is None:
        unmarked = find_unmarked_block(text, _marker_pair(marker_id), {expected_block_sha} if expected_block_sha else ())
        if unmarked is None:
            return existing_bytes, False
        s, e = unmarked
    else:
        s, e, old_block = found
        if expected_block_sha and not same_text(old_block.encode("utf-8"), expected_block_sha):  # Story 8.7
            return existing_bytes, False

    before = text[:s]
    after = text[e:]
    if after.startswith(nl):
        after = after[len(nl):]
    if before.endswith(nl + nl) and not after.strip():
        before = before[:-len(nl)]
    merged = before + after
    if not merged.strip():
        return None, True
    return merged.encode("utf-8"), True
