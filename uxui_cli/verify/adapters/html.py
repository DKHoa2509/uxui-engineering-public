"""Source adapter HTML (`html.parser`): the facts of one authored HTML file (Stories 3.7, 6.1; AD-10).

A pure function of the file text: it never reads the disk. Each start tag is one `element` fact: `snippet` is the
start tag as written (whitespace runs as one space), its position the tag's line and 1-based column, `attributes` as
`html.parser` reads them (lower-case names, character references resolved, in order). Each class of the tag's first
`class` attribute is one `class_token` fact with the same `elementId` as its element; `raw` and the position are the
class as written in the source. Story 6.7: each class is resolved like a JSX `className` class (`tailwind.resolve_class`;
an unresolved one is an `unresolved-class` diagnostic), then again under the App scope's Tailwind themes by the scan.

`ConsumerHtml` extends the `kernel` HTML ID helper of Story 1.2b, so `ids` stays the one ID reading of HTML.
"""
from __future__ import annotations

import re

from ...kernel import HtmlIdCollector
from ..facts import (CLASS_TOKEN, ELEMENT, FIRST_ELEMENT_ID, UNRESOLVED_CLASS, ClassTokenFact, Diagnostic, ElementFact,
                     Fact, SourceFacts)
from ..snippet import snippet_text
from .tailwind import UNRESOLVED_MESSAGE, resolve_class

# `html.parser` offsets are 0-based; fact columns are 1-based like tinycss2's.
COLUMN_BASE = 1
# Fact kinds this adapter emits.
HTML_FACT_KINDS = frozenset({ELEMENT, CLASS_TOKEN})
# The first `class` attribute of a start tag as written: double-quoted, single-quoted or unquoted value.
_CLASS_ATTR = re.compile(r"""\sclass\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""", re.IGNORECASE)
_CLASS_WORD = re.compile(r"\S+")


def _position(tag_line: int, tag_column: int, tag_text: str, offset: int) -> tuple[int, int]:
    """Line and 1-based column of `offset` inside a start tag that begins at (`tag_line`, `tag_column`)."""
    before = tag_text[:offset]
    newlines = before.count("\n")
    if not newlines:
        return tag_line, tag_column + offset
    return tag_line + newlines, offset - before.rfind("\n")


class ConsumerHtml(HtmlIdCollector):
    """The HTML Source adapter's parser: `kernel.HtmlIdCollector` plus one fact per start tag and per class."""

    def __init__(self, file: str = "") -> None:
        super().__init__()
        self.file = file
        self.facts: list[Fact] = []
        self.diagnostics: list[Diagnostic] = []
        self._next_element_id = FIRST_ELEMENT_ID

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, offset = self.getpos()
        column = offset + COLUMN_BASE
        tag_text = self.get_starttag_text() or ""
        element_id = self._next_element_id
        self._next_element_id += 1
        self.facts.append(ElementFact(ELEMENT, self.file, line, column, snippet_text(tag_text), tag, tuple(attrs),
                                      element_id))
        match = _CLASS_ATTR.search(tag_text)
        if match is not None:
            group = next(g for g in (1, 2, 3) if match.group(g) is not None)
            for word in _CLASS_WORD.finditer(match.group(group)):
                at_line, at_column = _position(line, column, tag_text, match.start(group) + word.start())
                resolved = resolve_class(word.group())
                self.facts.append(ClassTokenFact(CLASS_TOKEN, self.file, at_line, at_column, word.group(),
                                                 word.group(), resolved.declarations, resolved.alpha, element_id,
                                                 resolved.variants))
                if resolved.unresolved:
                    self.diagnostics.append(Diagnostic(UNRESOLVED_CLASS, self.file, at_line, at_column, word.group(),
                                                       UNRESOLVED_MESSAGE))
        super().handle_starttag(tag, attrs)

    handle_startendtag = handle_starttag


def html_facts(text: str, file: str) -> SourceFacts:
    """Facts of one HTML file (`file`: its project-relative path) in source order."""
    parser = ConsumerHtml(file)
    parser.feed(text)  # no close(): alpha.1 never flushed a trailing partial tag
    return SourceFacts(file, tuple(parser.facts), tuple(parser.diagnostics))
