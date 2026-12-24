"""What the `uxui` CLI writes: the Envelope on stdout, error Envelopes and diagnostics (moved from `main.py`)."""
from __future__ import annotations

import json
import sys
import traceback
from typing import Any

from ..kernel import Status, UxuiError, dump_json, error_envelope_fields, exit_code
from ..verify import envelope_to_sarif

# Story 3.7: `uxui verify --format`: `json` is the Envelope (as `--json`), `sarif` a SARIF 2.1.0 log of it.
JSON_FORMAT = "json"
SARIF_FORMAT = "sarif"
OUTPUT_FORMATS = (JSON_FORMAT, SARIF_FORMAT)


def emit(data: Any, *, as_json: bool) -> None:
    if as_json:
        sys.stdout.write(dump_json(data))
    else:
        if isinstance(data, dict):
            sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        else:
            sys.stdout.write(str(data) + "\n")


def emit_context(data: dict[str, Any], *, as_json: bool) -> None:
    """The Envelope of `uxui context` with one line per Rule: an agent reads it whole, so indentation inside the Rule
    entries is cut (Story 9.4: at most 8 KB). Same document as `emit` writes."""
    rules = data.get("rules")
    if not as_json or not isinstance(rules, list) or not rules:
        emit(data, as_json=as_json)
        return
    lines = ",\n".join(f"    {json.dumps(r, ensure_ascii=False, sort_keys=True, allow_nan=False)}" for r in rules)
    head, tail = dump_json({**data, "rules": []}).split('\n  "rules": []', 1)
    sys.stdout.write(f'{head}\n  "rules": [\n{lines}\n  ]{tail}')


def emit_sarif(envelope: dict[str, Any], code: int) -> None:
    """Story 3.7: stdout holds exactly one document, the SARIF log of the verify Envelope (AD-5)."""
    sys.stdout.write(dump_json(envelope_to_sarif(envelope, code)))


def emit_uxui_error(e: UxuiError, *, as_json: bool, sarif: bool = False) -> int:
    payload = {"status": "ERROR", "reasonCode": e.reason_code, "error": str(e), "exitCode": e.exit_code,
               **({"paths": e.paths} if e.paths else {}), **e.fields}  # added fields: Stories 2.4, 2.5
    if sarif:
        emit_sarif(payload, e.exit_code)
        sys.stderr.write(f"ERROR [{e.reason_code}]: {e}\n")
    elif as_json:
        sys.stdout.write(dump_json(payload))
    else:
        sys.stderr.write(f"ERROR [{e.reason_code}]: {e}\n")
        recovery = e.fields.get("recovery") or {}
        for field in ("preimagesKept", "runtimeFilesKept"):  # user data recovery moved: named without `--json` too
            for rel, saved in recovery.get(field, {}).items():
                sys.stderr.write(f"Recovery kept a copy of {rel} in {saved}\n")
    return e.exit_code


def emit_internal_error(e: Exception, *, as_json: bool, verbose: bool, sarif: bool = False) -> int:
    internal = exit_code(Status.ERROR, "INTERNAL_ERROR")
    payload = {"status": "ERROR", "reasonCode": "INTERNAL_ERROR", "error": f"{type(e).__name__}: {e}", "exitCode": internal,
               **error_envelope_fields(e)}  # Story 3.4b: `conformanceGaps` in the INTERNAL_ERROR Envelope of verify
    if sarif:
        emit_sarif(payload, internal)
    elif as_json:
        sys.stdout.write(dump_json(payload))
    # Story 3.4a: the diagnostic always goes to stderr (stdout holds only the Envelope); --verbose adds the traceback.
    sys.stderr.write(f"INTERNAL ERROR: {type(e).__name__}: {e}\n")
    if verbose:
        traceback.print_exception(e, file=sys.stderr)
    return internal
