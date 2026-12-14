"""What the element Checks of Story 6.5 share: the Issue of one `element` fact and whether its file is JSX/TSX."""
from __future__ import annotations

from typing import Any

from ..adapters import ADAPTER_BY_SUFFIX, JSX_ADAPTER
from ..facts import ElementFact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from .declaration import CheckContext


def jsx_file(ctx: CheckContext) -> bool:
    """True when the file's Source adapter is JSX/TSX (its prop values are written as JSX, `a11y_elements`)."""
    return ADAPTER_BY_SUFFIX.get(ctx.path.suffix.lower()) == JSX_ADAPTER


def element_issue(el: ElementFact, rule_id: str, check_id: str, message: str) -> dict[str, Any]:
    return {"file": el.file, "line": el.line, "column": el.column, "ruleId": rule_id, "message": message,
            CHECK_ID_FIELD: check_id, SNIPPET_FIELD: el.snippet}
