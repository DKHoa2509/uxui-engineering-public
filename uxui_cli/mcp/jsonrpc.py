"""JSON-RPC 2.0 message frame: error codes, error replies, request vs notification (FR-13; AD-17; Story 4.2).

A message is checked before any method runs (audit MV-03, MV-04):
- not an object (a batch array included), `jsonrpc` other than `"2.0"`, a `method` that is missing or not a
  string, or an `id` that is neither a string nor a number (`null` included: MCP forbids a null id) is an
  Invalid Request (-32600). The reply carries the message's `id` when that `id` is valid, else `null`.
- a valid message without an `id` key is a notification: it is never answered, whatever its method.
- review H-4: a string `id` holding a lone surrogate (the JSON escape `\\ud800` decodes to one) is not Unicode text and cannot be
  echoed in a UTF-8 reply, so it is an invalid `id` (-32600 with `id` null).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

JSONRPC_VERSION = "2.0"
# JSON-RPC 2.0 error codes the server answers with.
PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32600, -32601, -32602
INTERNAL_ERROR, SERVER_ERROR = -32603, -32000  # SERVER_ERROR carries a Reason code: "[CODE] message"

RequestId = str | int | float


def error_response(req_id: RequestId | None, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": JSONRPC_VERSION, "id": req_id, "error": {"code": code, "message": message}}


def is_unicode_text(value: str) -> bool:
    """False when `value` holds a lone surrogate (no UTF-8 encoding exists for it)."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def is_valid_id(value: Any) -> bool:
    """A request id is a string of Unicode text or a number; `bool` is an `int` in Python but not a JSON number."""
    if isinstance(value, str):
        return is_unicode_text(value)
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class InvalidMessage(Exception):
    """The message frame is not a JSON-RPC 2.0 request or notification: answered with -32600."""

    def __init__(self, req_id: RequestId | None, message: str) -> None:
        super().__init__(message)
        self.req_id = req_id


@dataclass(frozen=True)
class Message:
    method: str
    params: Any  # alpha.1: `params` absent or falsy reads as `{}`; the method checks its shape
    req_id: RequestId | None  # None only for a notification
    is_notification: bool


def reply_id(raw: Any) -> RequestId | None:
    """The `id` an error reply to `raw` carries: the message's own `id` when valid, else `null`."""
    if isinstance(raw, dict) and is_valid_id(raw.get("id")):
        return raw["id"]
    return None


def parse_message(raw: Any) -> Message:
    """Check the frame of one decoded line; raise `InvalidMessage` for anything but a request or notification."""
    if isinstance(raw, list):
        raise InvalidMessage(None, "Invalid Request: JSON-RPC batches are not supported; send one object per line")
    if not isinstance(raw, dict):
        raise InvalidMessage(None, "Invalid Request: a JSON-RPC message must be a JSON object")
    rid = reply_id(raw)
    if raw.get("jsonrpc") != JSONRPC_VERSION:
        raise InvalidMessage(rid, 'Invalid Request: "jsonrpc" must be "2.0"')
    if "id" in raw and rid is None:
        raise InvalidMessage(None, 'Invalid Request: "id" must be a string or a number, never null')
    method = raw.get("method")
    if not isinstance(method, str):
        raise InvalidMessage(rid, 'Invalid Request: "method" must be a string')
    return Message(method=method, params=raw.get("params") or {}, req_id=rid, is_notification="id" not in raw)
