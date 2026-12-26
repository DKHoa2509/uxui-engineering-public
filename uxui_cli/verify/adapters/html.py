"""Source adapter HTML (`html.parser`): the facts of one authored HTML file (Stories 3.7, 6.1; AD-10).

A pure function of the file text: it never reads the disk. Each start tag is one `element` fact: `snippet` is the
start tag as written (whitespace runs as one space), its position the tag's line and 1-based column, `attributes` as
`html.parser` reads them (lower-case names, character references resolved, in order), its parent and what may name a
button or link come from `html_tree.py`. Each class of the tag's first
`class` attribute is one `class_token` fact with the same `elementId` as its element; `raw` and the position are the
class as written in the source. Story 6.7: each class is resolved like a JSX `className` class (`tailwind.resolve_class`;
an unresolved one is an `unresolved-class` diagnostic), then again under the App scope's Tailwind themes by the scan.
The classes of a Vue or Alpine binding (`:class`) are read by `html_binding.py`; an Angular binding
is not (`html_angular.py`).

`ConsumerHtml` extends the `kernel` HTML ID helper of Story 1.2b, so `ids` stays the one ID reading of HTML.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import replace

from ...kernel import HtmlIdCollector
from ..facts import (CLASS_TOKEN, ELEMENT, FIRST_ELEMENT_ID, UNRESOLVED_CLASS, ClassTokenFact, Diagnostic, ElementFact,
                     Fact, SourceFacts)
from ..snippet import snippet_text
from .html_angular import angular_binding, unread_binding
from .html_binding import CLASS_BINDINGS, binding_classes
from .html_tree import OpenElements
from .jsx_parse import Position
from .tailwind import UNRESOLVED_MESSAGE, resolve_class

# `html.parser` offsets are 0-based; fact columns are 1-based like tinycss2's.
COLUMN_BASE = 1
# Fact kinds this adapter emits.
HTML_FACT_KINDS = frozenset({ELEMENT, CLASS_TOKEN})
_CLASS = "class"
_TAG_NAME = re.compile(r"<[^\s/>]*+")
# One attribute of a start tag as written: its name, then a double-quoted, single-quoted or unquoted value. Read in
# order from the tag name, so text that looks like an attribute inside a value is never one.
_ATTRIBUTE = re.compile(r"""[\s/]*+([^\s/>][^\s/=>]*+)(?:\s*+=\s*+(?:"([^"]*+)"|'([^']*+)'|([^\s>]*+)))?""")
_CLASS_WORD = re.compile(r"\S+")


def _position(tag_line: int, tag_column: int, tag_text: str, offset: int) -> tuple[int, int]:
    """Line and 1-based column of `offset` inside a start tag that begins at (`tag_line`, `tag_column`)."""
    before = tag_text[:offset]
    newlines = before.count("\n")
    if not newlines:
        return tag_line, tag_column + offset
    return tag_line + newlines, offset - before.rfind("\n")


def _attribute_values(tag_text: str) -> Iterator[tuple[str, str, int]]:
    """(lower-case name, value as written, its offset) of each attribute of a start tag that has a value."""
    head = _TAG_NAME.match(tag_text)
    for m in _ATTRIBUTE.finditer(tag_text, head.end() if head is not None else 0):
        if m.lastindex is not None and m.lastindex > 1:
            yield m.group(1).lower(), m.group(m.lastindex), m.start(m.lastindex)


class ConsumerHtml(HtmlIdCollector):
    """The HTML Source adapter's parser: `kernel.HtmlIdCollector` plus one fact per start tag and per class."""

    def __init__(self, file: str = "") -> None:
        super().__init__()
        self.file = file
        self.facts: list[Fact] = []
        self.diagnostics: list[Diagnostic] = []
        self._next_element_id = FIRST_ELEMENT_ID
        self._open = OpenElements()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, offset = self.getpos()
        column = offset + COLUMN_BASE
        tag_text = self.get_starttag_text() or ""
        element_id = self._next_element_id
        self._next_element_id += 1
        parent = self._open.start(tag, attrs, element_id, tag_text.endswith("/>"))
        self.facts.append(ElementFact(ELEMENT, self.file, line, column, snippet_text(tag_text), tag, tuple(attrs),
                                      element_id, parent))
        found: set[str] = set()
        for name, value, start in _attribute_values(tag_text):
            if name in found:
                continue  # HTML keeps the first attribute of a name
            found.add(name)
            if name == _CLASS:
                self._classes(value, start, (line, column, tag_text), element_id)
            elif name in CLASS_BINDINGS:
                at = Position(*_position(line, column, tag_text, start))
                facts, diagnostics = binding_classes(value, self.file, at, element_id)
                self.facts.extend(facts)
                self.diagnostics.extend(diagnostics)
            elif (shown := angular_binding(name)) is not None:
                at = Position(*_position(line, column, tag_text, start))
                self.diagnostics.append(unread_binding(shown, value, self.file, at))
        super().handle_starttag(tag, attrs)

    def _classes(self, value: str, start: int, tag: tuple[int, int, str], element_id: int) -> None:
        """The classes of a `class` value that begins at `start` of the tag (line, column, text)."""
        for word in _CLASS_WORD.finditer(value):
            line, column = _position(*tag, start + word.start())
            resolved = resolve_class(word.group())
            self.facts.append(ClassTokenFact(CLASS_TOKEN, self.file, line, column, word.group(), word.group(),
                                             resolved.declarations, resolved.alpha, element_id, resolved.variants))
            if resolved.unresolved:
                self.diagnostics.append(Diagnostic(UNRESOLVED_CLASS, self.file, line, column, word.group(),
                                                   UNRESOLVED_MESSAGE))

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag: str) -> None:
        self._open.end(tag)

    def handle_data(self, data: str) -> None:
        self._open.text(data)

    def finished(self) -> tuple[Fact, ...]:
        """The facts, each button and link with what may name it, known once its content was read."""
        content = self._open.content
        return tuple(replace(f, content=content[f.element_id])
                     if isinstance(f, ElementFact) and f.element_id in content else f for f in self.facts)


def html_facts(text: str, file: str) -> SourceFacts:
    """Facts of one HTML file (`file`: its project-relative path) in source order."""
    parser = ConsumerHtml(file)
    parser.feed(text)  # no close(): alpha.1 never flushed a trailing partial tag
    return SourceFacts(file, parser.finished(), tuple(parser.diagnostics))
