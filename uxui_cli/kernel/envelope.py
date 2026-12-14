"""Verify Envelope schema and its `conformanceGaps` items (Story 3.4b, AD-5: kernel owns the Envelope type).

`conformanceGaps` is in every verify Envelope at every status: an array of `{code, count, detail?}` with `code` one
of the seven conformance gap codes (`CONFORMANCE_GAP_CODES`), `count` an integer >= 1, `detail` an optional string;
empty when the run has no gap. The JSON Schema ships in this package (`verify-envelope.schema.json`).
"""
from __future__ import annotations

from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator

from .errors import UxuiError
from .jsonio import parse_json
from .reason_codes import CONFORMANCE_GAP_CODES

VERIFY_ENVELOPE_SCHEMA_NAME = "verify-envelope.schema.json"
# Envelope field names of the result model (AD-5).
CONFORMANCE_GAPS_FIELD = "conformanceGaps"
REASON_CODES_FIELD = "reasonCodes"
# A gap count is a number of items (files, entries, exempted places): a gap with nothing in it is not a gap.
MIN_GAP_COUNT = 1
# Attribute that carries added Envelope fields on an exception that is not a `UxuiError` (those use `fields`),
# so the CLI error Envelope of an `INTERNAL_ERROR` raised during verify still has `conformanceGaps`.
ENVELOPE_FIELDS_ATTR = "uxui_envelope_fields"


def verify_envelope_schema() -> dict[str, Any]:
    text = resources.files(__package__).joinpath(VERIFY_ENVELOPE_SCHEMA_NAME).read_text(encoding="utf-8")
    schema: dict[str, Any] = parse_json(text)
    return schema


def verify_envelope_errors(envelope: Any) -> list[str]:
    """Schema errors of a verify Envelope (empty = valid)."""
    validator = Draft202012Validator(verify_envelope_schema())
    errors = sorted(validator.iter_errors(envelope), key=lambda e: [str(p) for p in e.path])
    return [f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors]


def conformance_gap(code: str, count: int, detail: str | None = None) -> dict[str, Any]:
    """One `conformanceGaps` item; ValueError when `code` is not a gap code or `count` < 1."""
    if code not in CONFORMANCE_GAP_CODES:
        raise ValueError(f"{code!r} is not a conformance gap code")
    if isinstance(count, bool) or not isinstance(count, int) or count < MIN_GAP_COUNT:
        raise ValueError(f"Conformance gap {code} needs an integer count >= {MIN_GAP_COUNT}, got {count!r}")
    item: dict[str, Any] = {"code": code, "count": count}
    if detail is not None:
        item["detail"] = detail
    return item


def attach_envelope_fields(exc: BaseException, fields: dict[str, Any]) -> None:
    """Add Envelope fields (kept when already set) to an error the CLI turns into its error Envelope."""
    target = exc.fields if isinstance(exc, UxuiError) else getattr(exc, ENVELOPE_FIELDS_ATTR, None)
    if target is None:
        target = {}
        setattr(exc, ENVELOPE_FIELDS_ATTR, target)
    for key, value in fields.items():
        target.setdefault(key, value)


def error_envelope_fields(exc: BaseException) -> dict[str, Any]:
    """Added Envelope fields an error carries (`UxuiError.fields`, or those `attach_envelope_fields` set)."""
    if isinstance(exc, UxuiError):
        return dict(exc.fields)
    return dict(getattr(exc, ENVELOPE_FIELDS_ATTR, None) or {})
