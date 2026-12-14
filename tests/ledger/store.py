"""Read the ledger file and check its byte format. Standard library only (proof job reuses it)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class LedgerFormatError(ValueError):
    """The ledger file is not valid JSON or has duplicate keys."""


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise LedgerFormatError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def canonical_text(data: Any) -> str:
    """The only accepted serialization: sorted keys, indent 2, LF, trailing newline."""
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def parse_ledger_bytes(raw: bytes) -> dict[str, Any]:
    try:
        text = raw.decode("utf-8")
        data = json.loads(text, object_pairs_hook=_no_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LedgerFormatError(f"ledger is not valid UTF-8 JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise LedgerFormatError("ledger root must be a JSON object")
    return data


def read_ledger(path: Path) -> dict[str, Any]:
    return parse_ledger_bytes(Path(path).read_bytes())


def format_errors(raw: bytes, data: dict[str, Any]) -> list[str]:
    """Errors when the bytes differ from canonical_text(data) (CRLF, unsorted keys, indent)."""
    errors: list[str] = []
    if b"\r" in raw:
        errors.append("ledger format: contains CR characters; line endings must be LF")
    if raw.decode("utf-8") != canonical_text(data):
        errors.append("ledger format: not canonical JSON (sorted keys, indent 2, trailing newline)")
    return errors


def entries(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = data.get("entries")
    if not isinstance(raw, dict):
        return {}
    return {k: v for k, v in raw.items() if isinstance(v, dict)}
