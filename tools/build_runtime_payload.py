#!/usr/bin/env python3
"""Thin generator shell: build `uxui_cli/_data/runtime` and its Artifact manifest (Story 1.6a, AD-3).

Run before tests and before building a wheel. The tree is the same one the consumer ZIP holds
(`release.build_runtime_tree`); the output is untracked (only `uxui_cli/_data/__init__.py` is in git).
"""
import json
import sys

from common import ROOT, VERSION, Invalid
from uxui_cli.kernel import UxuiError
from uxui_cli.release import build_runtime_payload

if __name__ == "__main__":
    try:
        print(json.dumps(build_runtime_payload(ROOT, version=VERSION), indent=2, sort_keys=True))
    except (UxuiError, Invalid, OSError, ValueError) as e:
        print("ERROR:", e, file=sys.stderr)
        sys.exit(1)
