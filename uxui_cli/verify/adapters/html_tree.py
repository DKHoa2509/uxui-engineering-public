"""The open elements of an HTML document while it is parsed: the parent of each element and what names a control.

`html.parser` gives tags only. Void elements and `/>` open nothing; an end tag closes up to its start tag, one without
a start tag closes nothing; a start tag closes the elements whose end tag HTML lets an author leave out (`<li>`,
`<p>`, table parts, `<option>`), so a sibling is never read as a parent.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ..control_names import (CONTENT_DATA, CONTENT_NAMED, CONTENT_NONE, CONTENT_UNKNOWN, NAMED_FROM_CONTENT,
                             hidden_from_names, names_itself, strongest)
from .html_marks import HOLE

_VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source",
                   "track", "wbr"})
_SLOT = "slot"
_NO_TEXT = frozenset({"script", "style"})
_BLOCKS = frozenset({"address", "article", "aside", "blockquote", "details", "div", "dl", "fieldset", "figure", "footer",
                     "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "main", "menu", "nav", "ol", "p",
                     "pre", "section", "table", "ul"})
_CELLS, _GROUPS = frozenset({"td", "th"}), frozenset({"thead", "tbody", "tfoot"})
# Start tag -> (open elements it closes, elements that stop the search).
_CLOSES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "li": (frozenset({"li", "p"}), frozenset({"ul", "ol", "menu"})),
    "dt": (frozenset({"dt", "dd", "p"}), frozenset({"dl"})), "dd": (frozenset({"dt", "dd", "p"}), frozenset({"dl"})),
    "option": (frozenset({"option"}), frozenset({"select", "datalist"})),
    **{t: (_CELLS | {"p"}, frozenset({"tr", "table"})) for t in _CELLS},
    "tr": (_CELLS | {"tr", "p"}, frozenset({"table"}) | _GROUPS),
    **{t: (_CELLS | _GROUPS | {"tr", "p"}, frozenset({"table"})) for t in _GROUPS},
    **{t: (frozenset({"p"}), frozenset({"button", "li", "td", "th", "div", "section", "article", "main", "aside",
                                         "header", "footer", "form", "dialog", "body"})) for t in _BLOCKS},
}


@dataclass
class _Open:
    tag: str
    element_id: int
    hidden: bool  # its content names nothing: `aria-hidden`, `<script>`, `<style>`


class OpenElements:
    """`parent_id` of the next element and, per control, the `CONTENT_*` state read so far (`content`)."""

    def __init__(self) -> None:
        self._stack: list[_Open] = []
        self.content: dict[int, str] = {}

    def _say(self, state: str) -> None:
        """Something that may name every open control, unless it is hidden inside it."""
        for item in reversed(self._stack):
            if item.hidden:
                return
            if item.element_id in self.content and self.content[item.element_id] != CONTENT_NAMED:
                self.content[item.element_id] = strongest((state, self.content[item.element_id]))

    def _imply_end(self, tag: str) -> None:
        closes, stops = _CLOSES.get(tag, (frozenset(), frozenset()))
        cut = None
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i].tag in closes:
                cut = i
            elif self._stack[i].tag in stops:
                break
        if cut is not None:
            del self._stack[cut:]

    def start(self, tag: str, attributes: Sequence[tuple[str, str | None]], element_id: int, closed: bool) -> int | None:
        """The parent of the element that begins here (`closed`: written `<x/>`)."""
        self._imply_end(tag)
        parent = self._stack[-1].element_id if self._stack else None
        hidden = hidden_from_names(attributes, jsx=False)
        if not hidden and tag not in _NO_TEXT:
            named = names_itself(tag, attributes, jsx=False)
            if named == CONTENT_NONE and (tag == _SLOT or "-" in tag):
                named = CONTENT_UNKNOWN  # filled or drawn when the page runs
            if named != CONTENT_NONE:
                self._say(CONTENT_NAMED if named == CONTENT_NAMED else CONTENT_UNKNOWN)
        if tag in NAMED_FROM_CONTENT:
            self.content[element_id] = CONTENT_NONE
        if not closed and tag not in _VOID:
            self._stack.append(_Open(tag, element_id, hidden or tag in _NO_TEXT))
        return parent

    def end(self, tag: str) -> None:
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i].tag == tag:
                del self._stack[i:]
                return

    def text(self, data: str) -> None:
        if data.replace(HOLE, "").strip():
            self._say(CONTENT_NAMED)
        elif HOLE in data:
            self._say(CONTENT_DATA)
