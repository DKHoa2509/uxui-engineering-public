"""Markup a Source adapter sees and does not read, named one by one (alpha.13; AD-11). Pure.

HTML in a template string (`adapters.jsx_markup`) and the class, style and click bindings of an Angular page
(`adapters.html_angular`) are `unanalyzed-expression` diagnostics like any class value that is not static: the file is `PARTIAL`.
Their message starts with `NOT_READ_PREFIX`, and `partialFiles[].notRead` repeats it, so a reader knows what was not checked and
not only on which line. The other diagnostics keep their one generic message and add nothing there.
"""
from __future__ import annotations

from collections.abc import Iterable

from .facts import UNANALYZED_EXPRESSION, Diagnostic

NOT_READ = "notRead"  # optional key of a `partialFiles` item
NOT_READ_PREFIX = "Not read: "
# Distinct messages kept per file: each names a kind of markup, not a place, so a file rarely has more than three.
MAX_NOT_READ = 10


def not_read(file: str, line: int, column: int, snippet: str, what: str) -> Diagnostic:
    """The diagnostic of one place whose markup is not read; `what` names it."""
    return Diagnostic(UNANALYZED_EXPRESSION, file, line, column, snippet, NOT_READ_PREFIX + what)


def not_read_messages(diagnostics: Iterable[Diagnostic]) -> list[str]:
    """What was not read, each once, in source order."""
    found = (d.message.removeprefix(NOT_READ_PREFIX) for d in diagnostics if d.message.startswith(NOT_READ_PREFIX))
    return merged_not_read(found)


def merged_not_read(*lists: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(what for found in lists for what in found))[:MAX_NOT_READ]
