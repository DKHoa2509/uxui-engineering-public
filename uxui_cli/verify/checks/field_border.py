"""Check `field-border` (FND-003; feedback on alpha.11, point 47): an `input`, `select` or `textarea` with the divider
color as its border.

The divider separates content: no Check holds it to 3:1, and the Framework value is under it, so a person with low vision
may not see the field (WCAG 1.4.11). A bridged divider that does reach 3:1 is reported too: its role promises nothing.
`divider_borders` reads the rules of one file (its text names the limits); a disabled or read-only field, and an `input`
that is no text field (a checkbox, a range, a button) are left out. A button may have a quiet edge: it is the note
`dividerButtonBorders`.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from ..divider_borders import divider_borders
from ..facts import AT_RULE, DECLARATION, Diagnostic, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from ..selector_parts import Compound
from .declaration import CheckContext, CheckDecl

FIELD_BORDER_CHECK_ID = "field-border"
FIELD_BORDER_RULE_ID = "FND-003"
FIELD_BORDER_MESSAGE = ("Input, select or textarea with the decorative divider color as its border: use "
                        "--ds-component-input-border (3:1 against the background)")
_FIELDS = frozenset({"input", "select", "textarea"})
_NO_TEXT_FIELD = re.compile(r"""\[type\s*[~|^$*]?=\s*["']?(?:checkbox|radio|range|color|file|hidden|submit|button|reset"""
                            r"""|image)\b""", re.IGNORECASE)


def _is_field(c: Compound) -> bool:
    return c.tag in _FIELDS and not any(_NO_TEXT_FIELD.match(a) for a in c.atoms)


def field_border_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic],
                        ctx: CheckContext) -> list[dict[str, Any]]:
    return [{"file": f.file, "line": f.line, "column": f.column, "property": f.property, "value": f.value,
             "ruleId": FIELD_BORDER_RULE_ID, "message": FIELD_BORDER_MESSAGE, CHECK_ID_FIELD: FIELD_BORDER_CHECK_ID,
             SNIPPET_FIELD: f.snippet} for f in divider_borders(facts, _is_field, ctx.contrast)]


CHECK = CheckDecl(FIELD_BORDER_CHECK_ID, (FIELD_BORDER_RULE_ID,), frozenset({DECLARATION, AT_RULE}), field_border_issues)
