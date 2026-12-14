"""`main(argv)` of the `uxui` CLI: parse, dispatch to one command handler, map errors (moved from `main.py`).

Story 2.10b (AD-4): the console entry point is the only place that loads the Trust catalog bundled with the package;
it hands it to the handlers on `args.trust_catalog`. A test runner passes an extended catalog as `trust_catalog`.
"""
from __future__ import annotations

from ..frameworkdata import TrustCatalog, bundled_trust_catalog
from ..kernel import InvalidError, Status, UxuiError, exit_code
from .commands import COMMAND_HANDLERS, command_key
from .commands.lifecycle import TRUST_CATALOG_ARG
from .output import JSON_FORMAT, SARIF_FORMAT, emit_internal_error, emit_uxui_error
from .parser import build_parser


def main(argv: list[str] | None = None, *, trust_catalog: TrustCatalog | None = None) -> int:
    ap = build_parser()
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return int(e.code) if isinstance(e.code, int) else exit_code(Status.ERROR, "INVALID_INPUT")

    fmt = getattr(args, "format", None)  # Story 3.7: `verify --format json|sarif`
    as_json = getattr(args, "json", False) or fmt == JSON_FORMAT
    sarif = fmt == SARIF_FORMAT
    try:
        handler = COMMAND_HANDLERS.get(command_key(args))
        if handler is None:
            raise InvalidError(f"Unknown command: {args.command}")
        setattr(args, TRUST_CATALOG_ARG, trust_catalog if trust_catalog is not None else bundled_trust_catalog())
        return handler(args, as_json)
    except UxuiError as e:
        return emit_uxui_error(e, as_json=as_json, sarif=sarif)
    except Exception as e:
        return emit_internal_error(e, as_json=as_json, verbose=bool(getattr(args, "verbose", False)), sarif=sarif)


