"""Config diff text shown in plan Envelopes; alpha.1 code moved unchanged from `uxui_cli/ownership.py` (Story 2.1c)."""
from __future__ import annotations

import difflib
from typing import Any

from ..kernel import dump_json


def preview_json_diff(before: Any, after: Any) -> str:
    b_lines = dump_json(before).splitlines(keepends=True) if before is not None else []
    a_lines = dump_json(after).splitlines(keepends=True) if after is not None else []
    return "".join(difflib.unified_diff(b_lines, a_lines, fromfile="before", tofile="after"))
