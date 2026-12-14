"""`uxui` CLI entry point (console script `uxui = uxui_cli.main:main`, ledger prelude `from uxui_cli.main import main`).

The CLI lives in the `cli` package (parser, handlers per domain, output); this module only exposes it.
"""
from __future__ import annotations

import sys

from .cli import build_parser, bundled_trust_catalog, main

# `bundled_trust_catalog` (Story 2.10b): the test runner extends it and passes it as `main(argv, trust_catalog=...)`.
__all__ = ["build_parser", "bundled_trust_catalog", "main"]

if __name__ == "__main__":
    sys.exit(main())
