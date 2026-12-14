"""Hand-written stdio transport: one JSON-RPC message per line in, one per line out (AD-17; Stories 4.1b, 4.2).

Stdout carries only JSON-RPC messages; diagnostics go to stderr. A line is read in bounded chunks: a line longer
than the start-up limit (`uxui mcp serve --max-line-bytes`, default `MAX_LINE_BYTES`) is answered with -32600
and skipped without being held whole in memory (audit MV-18). No line, however bad, stops the loop (MV-03).
Tool text is never cut (Story 4.4, MV-08): alpha.1 cut it at 120 000 characters, which broke the JSON; long
Rule lists come page by page from the `rules` service instead.
Review H-4: a line nested too deeply for the decoder (`RecursionError`), with a number Python refuses (an integer over
the int/str digit limit) or with `NaN`/`Infinity` (not JSON) is a -32700 parse error; a reply that cannot be written
as UTF-8 (a lone surrogate echoed from the request) is written with `\\uXXXX` escapes, and one that cannot be serialized
at all becomes a -32603 error, so no line stops the server.
"""
from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterator
from typing import Any, BinaryIO, TextIO

from ..kernel import InvalidError, Status, exit_code
from .jsonrpc import INTERNAL_ERROR, INVALID_REQUEST, PARSE_ERROR, error_response, reply_id

# FR-13 [ASSUMPTION: 4 MiB]: longest accepted line in bytes, newline excluded. A start-up parameter, not a
# `design.config.json` key: the limit applies before the server knows which project a message is about.
MAX_LINE_BYTES = 4 * 1024 * 1024
NEWLINE = b"\n"

Handler = Callable[[Any], "dict[str, Any] | None"]


class OversizedLine:
    """A line longer than the limit; only its length is kept, never its bytes."""

    def __init__(self, length: int) -> None:
        self.length = length


def check_line_limit(max_line_bytes: int) -> int:
    if isinstance(max_line_bytes, bool) or not isinstance(max_line_bytes, int) or max_line_bytes < 1:
        raise InvalidError(f"--max-line-bytes must be a positive whole number of bytes, got {max_line_bytes!r}")
    return max_line_bytes


def tool_text(payload: dict[str, Any]) -> str:
    """Tool payload as the text content of a `tools/call` result (alpha.1 indent), whole: always valid JSON."""
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _skip_rest_of_line(stream: BinaryIO, chunk_bytes: int) -> int:
    """Read and drop the rest of an oversized line, one bounded chunk at a time; return the bytes dropped."""
    dropped = 0
    while True:
        chunk = stream.readline(chunk_bytes)
        dropped += len(chunk)
        if not chunk or chunk.endswith(NEWLINE):
            return dropped


def read_lines(stream: BinaryIO, max_line_bytes: int) -> Iterator[bytes | OversizedLine]:
    """Yield each line without its newline, or `OversizedLine`; never reads more than the limit + 1 at once."""
    while True:
        line = stream.readline(max_line_bytes + 1)
        if not line:
            return
        if line.endswith(NEWLINE):
            yield line[:-1]
        elif len(line) > max_line_bytes:
            yield OversizedLine(len(line) + _skip_rest_of_line(stream, max_line_bytes + 1))
        else:
            yield line  # last line without a newline


def _reject_constant(name: str) -> Any:
    raise ValueError(f"{name} is not a JSON value")


def decode_line(line: bytes) -> Any:
    """One line as JSON; raises `ValueError` (JSON or digit-limit errors, `NaN`/`Infinity`), `UnicodeDecodeError` or
    `RecursionError` (nesting deeper than the decoder's stack)."""
    return json.loads(line.decode("utf-8"), parse_constant=_reject_constant)


def encode_message(message: dict[str, Any]) -> str:
    """`message` as one JSON line body, always encodable as UTF-8."""
    try:
        text = json.dumps(message, ensure_ascii=False)
        text.encode("utf-8")
        return text
    except UnicodeEncodeError:  # a lone surrogate echoed from the request: keep it as a `\u` escape
        return json.dumps(message, ensure_ascii=True)
    except (RecursionError, ValueError) as e:  # too deep or a non-JSON value: never stop the loop
        return json.dumps(error_response(reply_id(message), INTERNAL_ERROR, f"Internal error: reply not serializable: "
                                         f"{type(e).__name__}"), ensure_ascii=True)


def _write(stdout: TextIO, message: dict[str, Any]) -> None:
    stdout.write(encode_message(message) + "\n")
    stdout.flush()


def _diagnose(stderr: TextIO, text: str) -> None:
    stderr.write(f"uxui mcp: {text}\n")
    stderr.flush()


def _answer(handle: Handler, line: bytes | OversizedLine, max_line_bytes: int, stderr: TextIO) -> dict[str, Any] | None:
    if isinstance(line, OversizedLine):
        _diagnose(stderr, f"line of {line.length} bytes exceeds the {max_line_bytes}-byte limit; skipped")
        return error_response(None, INVALID_REQUEST, f"Invalid Request: line exceeds {max_line_bytes} bytes")
    try:
        req = decode_line(line)
    except RecursionError:
        _diagnose(stderr, "parse error: JSON nested too deeply")
        return error_response(None, PARSE_ERROR, "Parse error: JSON nested too deeply")
    except (UnicodeDecodeError, ValueError) as e:  # `json.JSONDecodeError` is a `ValueError`
        _diagnose(stderr, f"parse error: {e}")
        return error_response(None, PARSE_ERROR, f"Parse error: {e}")
    try:
        return handle(req)
    except Exception as e:  # MV-03: one bad message never stops the server; reported on stderr and answered
        _diagnose(stderr, f"internal error: {type(e).__name__}: {e}")
        if isinstance(req, dict) and "id" not in req:
            return None  # MV-04: a notification is never answered, not even with an error
        return error_response(reply_id(req), INTERNAL_ERROR, f"Internal error: {type(e).__name__}: {e}")


def serve_lines(handle: Handler, stdin: BinaryIO, stdout: TextIO, *, max_line_bytes: int = MAX_LINE_BYTES,
                stderr: TextIO | None = None) -> int:
    limit = check_line_limit(max_line_bytes)
    err = stderr if stderr is not None else sys.stderr
    for line in read_lines(stdin, limit):
        if isinstance(line, bytes) and not line.strip():
            continue
        resp = _answer(handle, line, limit, err)
        if resp is not None:
            _write(stdout, resp)
    return exit_code(Status.PASS)
