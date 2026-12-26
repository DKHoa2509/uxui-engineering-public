"""Angular bindings in an HTML page that no Check reads (alpha.13; AD-11). Pure.

`[ngClass]`, `[class.x]`, `[ngStyle]`, `[style.x]` set classes and styles from an expression of the component, `(click)` a handler
on any element; the page alone does not say with what value. Each is one place not read, so the file is `PARTIAL`; the static
`class` and `style` of the same tag are still read. Names come lower-case, as `html.parser` gives them.
"""
from __future__ import annotations

from ..facts import Diagnostic
from ..snippet import snippet_text
from ..unread_markup import not_read
from .class_tokens import DIAGNOSTIC_SNIPPET_MAX
from .jsx_parse import Position

_NAMES = {
    "[ngclass]": "[ngClass]", "[class]": "[class]", "[classname]": "[className]", "[attr.class]": "[attr.class]",
    "[ngstyle]": "[ngStyle]", "[style]": "[style]", "[attr.style]": "[attr.style]", "(click)": "(click)", "on-click": "on-click",
}
_PREFIXES = {"[class.": "[class.x]", "[style.": "[style.x]"}


def angular_binding(name: str) -> str | None:
    """How a report names the binding `name`; None: not one of the module text."""
    return _NAMES.get(name) or next((shown for start, shown in _PREFIXES.items() if name.startswith(start)), None)


def unread_binding(shown: str, value: str, file: str, at: Position) -> Diagnostic:
    return not_read(file, at.line, at.column, snippet_text(value[:DIAGNOSTIC_SNIPPET_MAX]), f"Angular binding {shown}")
