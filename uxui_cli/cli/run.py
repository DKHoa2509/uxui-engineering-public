"""`main(argv)` of the `uxui` CLI: parse, dispatch to one command handler, map errors (moved from `main.py`).

Story 2.10b (AD-4): the console entry point is the only place that loads the Trust catalog bundled with the package;
it hands it to the handlers on `args.trust_catalog`. A test runner passes an extended catalog as `trust_catalog`.
"""
from __future__ import annotations

import argparse
import io
import sys

from ..frameworkdata import TrustCatalog, bundled_trust_catalog
from ..kernel import (CONFORMANCE_GAPS_FIELD, InvalidError, Status, UxuiError, attach_envelope_fields, exit_code,
                      require_existing_project)
from .commands import COMMAND_HANDLERS, command_key
from .commands.lifecycle import TRUST_CATALOG_ARG
from .output import JSON_DOCUMENTS, JSON_FORMAT, OUTPUT_FORMATS, SARIF_FORMAT, emit_internal_error, emit_uxui_error
from .parser import UsageExit, build_parser

OUTPUT_ENCODING = "utf-8"
# Commands that look for the repository root from `--project` upwards: a missing directory must stop them, or they
# would report on a repository above it. `init` / `install` may create the directory; the other write commands never climb.
PROJECT_MUST_EXIST = frozenset({"status", "doctor", "context", "rules", "skills list", "check-update", "verify",
                                "baseline", "mcp serve"})


def _use_utf8_output() -> None:
    """The Envelope and JSON-RPC are UTF-8 whatever the console code page is (Windows cp1252 cannot write Vietnamese).
    A stream a host program replaced (no `reconfigure`) is left as it is."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding=OUTPUT_ENCODING, errors=stream.errors)


def _asked_format(argv: list[str]) -> str | None:
    """Output format named on a command line that did not parse (`--json`, `--format`); None: text."""
    if "--json" in argv:
        return JSON_FORMAT
    for i, arg in enumerate(argv):
        value = arg.partition("=")[2] if arg.startswith("--format=") else argv[i + 1] if arg == "--format" and i + 1 < len(argv) else None
        if value in OUTPUT_FORMATS:
            return value
    return None


def _usage_error(e: UsageExit, argv: list[str]) -> int:
    """argparse has written the usage to stderr; with a JSON format asked, stdout gets the error Envelope too."""
    fmt = _asked_format(argv)
    if fmt is None:
        return int(e.code) if isinstance(e.code, int) else exit_code(Status.ERROR, "INVALID_INPUT")
    return emit_uxui_error(InvalidError(f"Invalid command line: {e.message}"), as_json=fmt in JSON_DOCUMENTS,
                           sarif=fmt == SARIF_FORMAT)


def _check_project_exists(args: argparse.Namespace, key: str) -> None:
    project = getattr(args, "project", None)
    if project is None or key not in PROJECT_MUST_EXIST or getattr(args, "package_mode", False):
        return
    try:
        require_existing_project(project, "--project" if getattr(args, "redact_paths", False) else None)
    except UxuiError as e:
        if key == "verify":  # every verify error Envelope has the field (Story 3.4b)
            attach_envelope_fields(e, {CONFORMANCE_GAPS_FIELD: []})
        raise


def main(argv: list[str] | None = None, *, trust_catalog: TrustCatalog | None = None) -> int:
    _use_utf8_output()
    ap = build_parser()
    try:
        args = ap.parse_args(argv)
    except UsageExit as e:
        return _usage_error(e, sys.argv[1:] if argv is None else argv)
    except SystemExit as e:
        return int(e.code) if isinstance(e.code, int) else exit_code(Status.ERROR, "INVALID_INPUT")

    fmt = getattr(args, "format", None)  # Story 3.7: `verify --format`
    as_json = getattr(args, "json", False) or fmt in JSON_DOCUMENTS
    sarif = fmt == SARIF_FORMAT
    try:
        handler = COMMAND_HANDLERS.get(command_key(args))
        if handler is None:
            raise InvalidError(f"Unknown command: {args.command}")
        _check_project_exists(args, command_key(args))
        setattr(args, TRUST_CATALOG_ARG, trust_catalog if trust_catalog is not None else bundled_trust_catalog())
        return handler(args, as_json)
    except UxuiError as e:
        return emit_uxui_error(e, as_json=as_json, sarif=sarif)
    except Exception as e:
        return emit_internal_error(e, as_json=as_json, verbose=bool(getattr(args, "verbose", False)), sarif=sarif)


