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

Marks of a template language (`{{ x }}`, `{% if %}`) are replaced first (`html_marks.py`); `snippet` is always the text as
written. What a mark writes is `HOLE` characters in the facts: in a class it is an `unanalyzed-expression`, in the place of an
attribute the element is not known, like a JSX spread (`...`), and so counted too. IDs a page with marks or branches does
not let `html_ids` decide, and a click `click_paths` cannot decide, are counted the same way.

`ConsumerHtml` extends the `kernel` HTML ID helper of Story 1.2b, so `ids` stays the one ID reading of HTML.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import replace

from ...kernel import HtmlIdCollector
from ..a11y_elements import SPREAD_PROP
from ..click_paths import CLICK_UNDECIDED_MESSAGE, ClickFile, click_paths
from ..facts import (CLASS_TOKEN, ELEMENT, FIRST_ELEMENT_ID, UNANALYZED_EXPRESSION, UNRESOLVED_CLASS, ClassTokenFact,
                     Diagnostic, ElementFact, Fact, SourceFacts)
from ..html_ids import BOUND_IDS, BRANCH_ATTRS, BRANCH_TEXT, UNDECIDED, id_findings, undecided
from ..snippet import snippet_text
from .html_angular import angular_binding, unread_binding
from .html_binding import CLASS_BINDINGS, binding_classes
from .html_marks import HOLE, Marks, blank
from .html_tree import OpenElements
from .class_tokens import DIAGNOSTIC_SNIPPET_MAX, UNANALYZED_MESSAGE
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
# Elements whose content shows or holds code: a branch written there chooses nothing of the page.
_QUIET = frozenset({"script", "style", "pre", "code"})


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
    """The HTML Source adapter's parser: `kernel.HtmlIdCollector` plus one fact per start tag and per class. `written`: the
    page as its author wrote it, when the text fed has its marks replaced."""

    def __init__(self, file: str = "", written: str | None = None, branches: tuple[int, ...] = ()) -> None:
        super().__init__()
        self.file = file
        self.facts: list[Fact] = []
        self.diagnostics: list[Diagnostic] = []
        self._next_element_id = FIRST_ELEMENT_ID
        self._open = OpenElements()
        self._written = written
        self._line_starts = [0, *(m.end() for m in re.finditer("\n", written))] if written is not None else [0]
        self._branches = list(reversed(branches))  # the next one last
        self._quiet: str | None = None  # the outermost open element of `_QUIET`, and how many of its tag are open
        self._quiet_depth = 0
        self.branched = False  # the page chooses between contents
        self.writes_content = False  # a mark or a binding writes text or an ID

    def _place(self) -> int:
        line, offset = self.getpos()
        return self._line_starts[line - 1] + offset

    def _pass_branches(self, end: int) -> None:
        """Takes the branch marks before `end`: one outside code makes the page `branched`."""
        while self._branches and self._branches[-1] < end:
            self._branches.pop()
            self.branched = self.branched or not self._quiet

    def _tag_as_written(self, tag_text: str) -> str:
        if self._written is None:
            return tag_text
        at = self._place()
        self._pass_branches(at + len(tag_text))
        return self._written[at:at + len(tag_text)]

    def _attributes(self, attrs: list[tuple[str, str | None]]) -> tuple[tuple[str, str | None], ...]:
        """The attributes, one a mark writes as a spread (`<img {{ attrs }}>`)."""
        names = {name for name, _ in attrs}
        self.branched = self.branched or bool(names & BRANCH_ATTRS)
        self.writes_content = self.writes_content or bool(names & BOUND_IDS) or any(
            name == "id" and value is not None and HOLE in value for name, value in attrs)
        return tuple((SPREAD_PROP, HOLE) if HOLE in name else (name, value) for name, value in attrs)

    def count(self, line: int, column: int, snippet: str, message: str = UNANALYZED_MESSAGE) -> None:
        self.diagnostics.append(Diagnostic(UNANALYZED_EXPRESSION, self.file, line, column,
                                           snippet_text(snippet[:DIAGNOSTIC_SNIPPET_MAX]), message))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, offset = self.getpos()
        column = offset + COLUMN_BASE
        tag_text = self.get_starttag_text() or ""
        as_written = self._tag_as_written(tag_text)
        element_id = self._next_element_id
        self._next_element_id += 1
        attributes = self._attributes(attrs)
        closed = tag_text.endswith("/>")
        parent = self._open.start(tag, attributes, element_id, closed)
        self.facts.append(ElementFact(ELEMENT, self.file, line, column, snippet_text(as_written), tag, attributes,
                                      element_id, parent))
        if (SPREAD_PROP, HOLE) in attributes:
            self.count(line, column, as_written)
        if not closed and (tag == self._quiet or (self._quiet is None and tag in _QUIET)):
            self._quiet, self._quiet_depth = tag, self._quiet_depth + 1
        found: set[str] = set()
        for name, value, start in _attribute_values(tag_text):
            if name in found:
                continue  # HTML keeps the first attribute of a name
            found.add(name)
            if name == _CLASS:
                self._classes(value, start, (line, column, tag_text), as_written, element_id)
            elif name in CLASS_BINDINGS:
                at = Position(*_position(line, column, tag_text, start))
                facts, diagnostics = binding_classes(value, self.file, at, element_id)
                self.facts.extend(facts)
                self.diagnostics.extend(diagnostics)
            elif (shown := angular_binding(name)) is not None:
                at = Position(*_position(line, column, tag_text, start))
                self.diagnostics.append(unread_binding(shown, value, self.file, at))
        super().handle_starttag(tag, attrs)

    def _classes(self, value: str, start: int, tag: tuple[int, int, str], as_written: str, element_id: int) -> None:
        """The classes of a `class` value that begins at `start` of the tag (line, column, text)."""
        for word in _CLASS_WORD.finditer(value):
            line, column = _position(*tag, start + word.start())
            if HOLE in word.group():
                self.count(line, column, as_written[start + word.start():start + word.end()])
                continue
            resolved = resolve_class(word.group())
            self.facts.append(ClassTokenFact(CLASS_TOKEN, self.file, line, column, word.group(), word.group(),
                                             resolved.declarations, resolved.alpha, element_id, resolved.variants))
            if resolved.unresolved:
                self.diagnostics.append(Diagnostic(UNRESOLVED_CLASS, self.file, line, column, word.group(),
                                                   UNRESOLVED_MESSAGE))

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag: str) -> None:
        if self._written is not None:
            self._pass_branches(self._place())
        if tag == self._quiet:
            self._quiet_depth -= 1
            self._quiet = self._quiet if self._quiet_depth else None
        self._open.end(tag)

    def handle_data(self, data: str) -> None:
        if not self._quiet:
            self.writes_content = self.writes_content or HOLE in data
            self.branched = self.branched or ("@" in data and BRANCH_TEXT.search(data) is not None)
        self._open.text(data)

    def finished(self) -> tuple[Fact, ...]:
        """The facts, each button and link with what may name it and each click with how a keyboard gets to it, known once
        the whole page was read."""
        self._pass_branches(len(self._written or ""))
        elements = [f for f in self.facts if isinstance(f, ElementFact)]
        for f in undecided(id_findings(elements, HOLE), self.branched, self.writes_content):
            self.count(f.element.line, f.element.column, f.element.snippet, UNDECIDED.format(f.message))
        paths = click_paths(elements, ClickFile(jsx=False))
        for el in elements:
            if el.element_id in paths.undecided:
                self.count(el.line, el.column, el.snippet, CLICK_UNDECIDED_MESSAGE)
        content = self._open.content
        return tuple(replace(f, content=content.get(f.element_id), keyboard=paths.found.get(f.element_id))
                     if isinstance(f, ElementFact) else f for f in self.facts)


def _read(marks: Marks, text: str, file: str) -> ConsumerHtml:
    """The page with its marks replaced, unless a tag gets lost that way: then as written, each lost tag counted."""
    parser = ConsumerHtml(file, text, marks.branches)
    parser.feed(marks.text)  # no close(): alpha.1 never flushed a trailing partial tag
    if marks.text == text:
        return parser
    plain = ConsumerHtml(file, text, marks.branches)
    plain.feed(text)
    places = {(f.line, f.column) for f in parser.facts if isinstance(f, ElementFact)}
    lost = [f for f in plain.facts if isinstance(f, ElementFact) and (f.line, f.column) not in places]
    if not lost:
        return parser
    for f in lost:
        plain.count(f.line, f.column, f.snippet)
    return plain


def html_facts(text: str, file: str) -> SourceFacts:
    """Facts of one HTML file (`file`: its project-relative path) in source order."""
    marks = blank(text)
    parser = _read(marks, text, file)
    line, start, seen = 1, 0, 0
    for offset in marks.unread:  # rising offsets: one pass over the text
        breaks = text.count("\n", seen, offset)
        if breaks:
            line, start = line + breaks, text.rfind("\n", seen, offset) + 1
        seen = offset
        parser.count(line, offset - start + COLUMN_BASE, text[offset:offset + DIAGNOSTIC_SNIPPET_MAX])
    facts = parser.finished()
    return SourceFacts(file, facts, tuple(parser.diagnostics))
