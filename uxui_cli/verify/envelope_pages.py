"""One part of a verify Envelope: the summary, a page of one list, or the whole (alpha.13; AD-5, AD-17). Pure.

The Envelope of a large project is hundreds of KB to some MB, more than an agent can read. `--format summary` and MCP
`uxui_verify` give `summary.envelope_summary`; `--part` / `part` with `--page` / `page` one list of the Envelope, `PAGE_ITEMS`
entries at a time and nothing cut from an entry; `full` the Envelope. Every page is a run of its own: `listDigest` is the digest
of the whole list, so a reader sees when the project changed between two pages.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import Any

from ..kernel import InvalidError, dump_json
from .consistency_signals import CONSISTENCY_SIGNALS_FIELD
from .summary import envelope_summary

SUMMARY_PART = "summary"
FULL_PART = "full"
LIST_PARTS = ("issues", "partialFiles", "unsupportedFiles", "notRunFiles", "checkedFiles", "conformanceGaps", "warnings",
              "acceptedRisks", CONSISTENCY_SIGNALS_FIELD)
VERIFY_PARTS: tuple[str, ...] = (SUMMARY_PART, FULL_PART, *LIST_PARTS)
FIRST_PAGE = 1
# An Issue is about 350 bytes: 50 of them are near 20 KB, which an agent reads in one tool result.
PAGE_ITEMS = 50
# On every page: an empty page must not read as a clean run (at most one gap per code, so they stay short).
_CONTEXT_KEYS = ("status", "reasonCode", "reasonCodes", "conformanceGaps", "exitCode", "scope", "error")


def check_page(page: int) -> None:
    if page < FIRST_PAGE:
        raise InvalidError(f"page starts at {FIRST_PAGE}, got {page}")


def _items(envelope: Mapping[str, Any], part: str) -> list[Any]:
    value = envelope.get(part) or []
    if part == CONSISTENCY_SIGNALS_FIELD and value:  # signal name -> its places
        return [{"signal": name, **place} for name, places in value.items() for place in places]
    return list(value)


def _page(envelope: Mapping[str, Any], part: str, page: int) -> dict[str, Any]:
    items = _items(envelope, part)
    start = (page - FIRST_PAGE) * PAGE_ITEMS
    return {**{k: envelope[k] for k in _CONTEXT_KEYS if k in envelope}, "part": part, "page": page,
            "pageCount": max(1, -(-len(items) // PAGE_ITEMS)), "total": len(items),
            "listDigest": hashlib.sha256(dump_json(items).encode()).hexdigest(), "items": items[start:start + PAGE_ITEMS]}


def envelope_part(envelope: dict[str, Any], part: str, page: int = FIRST_PAGE) -> dict[str, Any]:
    if part == FULL_PART:
        return envelope
    return envelope_summary(envelope) if part == SUMMARY_PART else _page(envelope, part, page)
