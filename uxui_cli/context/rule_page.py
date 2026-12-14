"""One page of a Rule lookup and its opaque cursor (FR-14; AD-17, AD-23; Story 4.4, audit MV-08).

alpha.1 returned every matched Rule in one result, and MCP cut the text at 120 000 characters, so `uxui_rules`
without filters was broken JSON. The service now returns at most `RulesRequest.page_size` Rules; when more
remain the result carries `nextCursor`, which the next call passes back as `cursor` (MCP argument `cursor`, CLI
`--cursor`) to get the following page. The last page has no `nextCursor`. `matchedCount` stays the number of
all matched Rules, so pages joined in order equal the full list.

The cursor is opaque to callers (MCP pagination convention): URL-safe base64 of the next offset and a digest of
the query's filters. A cursor that does not decode, or that belongs to another query, is `INVALID_ARGUMENTS`.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
from typing import Any

from ..kernel import InvalidError

NEXT_CURSOR = "nextCursor"  # result field of the following page's cursor; absent on the last page
INVALID_ARGUMENTS = "INVALID_ARGUMENTS"
CURSOR_OFFSET, CURSOR_QUERY = "offset", "query"
# Hex digits of the filter digest kept in a cursor: enough to tell queries apart, short enough to paste.
QUERY_DIGEST_CHARS = 16


def _query_digest(filters: dict[str, Any]) -> str:
    raw = json.dumps(filters, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:QUERY_DIGEST_CHARS]


def encode_cursor(offset: int, filters: dict[str, Any]) -> str:
    body = json.dumps({CURSOR_OFFSET: offset, CURSOR_QUERY: _query_digest(filters)}, sort_keys=True)
    return base64.urlsafe_b64encode(body.encode("utf-8")).decode("ascii")


def _bad_cursor(cursor: str, why: str) -> InvalidError:
    return InvalidError(f"Invalid cursor {cursor!r}: {why}; pass the nextCursor of the previous page of the same query",
                        reason_code=INVALID_ARGUMENTS)


def decode_cursor(cursor: str, filters: dict[str, Any]) -> int:
    """Offset a cursor of this query points at; raises `INVALID_ARGUMENTS` for any other cursor."""
    try:
        body = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8"))
    except (UnicodeError, binascii.Error, ValueError):
        raise _bad_cursor(cursor, "not a cursor of uxui rules") from None
    offset = body.get(CURSOR_OFFSET) if isinstance(body, dict) else None
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 1:
        raise _bad_cursor(cursor, "not a cursor of uxui rules")
    if body.get(CURSOR_QUERY) != _query_digest(filters):
        raise _bad_cursor(cursor, "it belongs to another query")
    return offset


def paginate_rules(result: dict[str, Any], *, cursor: str | None, page_size: int) -> dict[str, Any]:
    """`result` of `query_rules` with `rules` cut to the page `cursor` names (first page without cursor)."""
    if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size < 1:
        raise InvalidError(f"page size must be a positive whole number, got {page_size!r}", reason_code=INVALID_ARGUMENTS)
    filters = result["filters"]
    offset = 0 if cursor is None else decode_cursor(cursor, filters)
    matched = result["rules"]
    if cursor is not None and offset >= len(matched):
        raise _bad_cursor(cursor, "it points past the last Rule (the Runtime changed since the previous page)")
    page = {**result, "rules": matched[offset:offset + page_size]}
    if offset + page_size < len(matched):
        page[NEXT_CURSOR] = encode_cursor(offset + page_size, filters)
    return page
