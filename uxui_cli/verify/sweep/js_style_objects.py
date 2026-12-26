"""Which object literals of a JS/TS file are style, when their keys do not say (feedback on alpha.10, points 13, 14).

`{ width: 1440, height: 900 }` is as often a window size, a rectangle or an image size as a style. A bare number or a
dynamic value at a geometry key (`GEOMETRY_KEYS`) counts only in an object something in the file marks as style:

- another key of the same object that only CSS has (`padding`, `display`, `fontSize`; not `color`, `gap`:
  `AMBIGUOUS_STYLE_KEYS`);
- it is inside a style prop (`style`, `sx`, a prop or key named `…style…`), a style factory or CSS-in-JS call, a call
  whose name holds `style` or that is given `el.style`, or a motion prop (`animate`, `initial`);
- it is typed as style (`CSSProperties`, `SxProps` ...), or its variable or function is named `…style…` or is used
  inside a style prop or CSS-in-JS call of the file.

Nothing escapes by it: a string length (`width: '312px'`) is a hit wherever it is, and an object of another file given
to `style` is `unanalyzed` where it is used (the file is `PARTIAL`). Spans are listed once per file and looked up by
position, never by climbing `node.parent`.
"""
from __future__ import annotations

import bisect
import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ...config import AMBIGUOUS_STYLE_KEYS, CSS_PROPERTY_NAMES, GEOMETRY_KEYS, STYLE_ONLY_KEYS
from ..adapters import SourceText, css_property

_STYLE_NAME = re.compile(r"style|css|^sx$|^animate$|^initial$|^exit$|^while[A-Z]|^variants$", re.IGNORECASE)
_STYLE_TYPE = re.compile(r"CSSProperties|CSSObject|StyleObject|SxProps|StyleRule|StyleProp|\b\w+Style\b|\bStyles?\b")
_STYLE_MEMBER = re.compile(r"\.style$")
_GEOMETRY = frozenset(css_property(k) for k in GEOMETRY_KEYS)
_AMBIGUOUS = frozenset(css_property(k) for k in AMBIGUOUS_STYLE_KEYS)
_MARKING = (CSS_PROPERTY_NAMES | frozenset(css_property(k) for k in STYLE_ONLY_KEYS)) - _AMBIGUOUS


def geometry_key(name: str) -> bool:
    return css_property(name) in _GEOMETRY


def _key(entry: Any, src: SourceText) -> str | None:
    key = entry.child_by_field_name("key")
    if key is None:
        return None
    return src.inner(key)[0] if key.type == "string" else src.text(key)


class StyleObjects:
    """The style spans of one file (module text)."""

    def __init__(self, found: Mapping[str, Sequence[Any]], src: SourceText,
                 spans: Iterable[tuple[int, int]]) -> None:
        self._marked: set[int] = set()  # entries of an object that a CSS-only key marks
        self._src = src
        uses = _merged(spans)
        used = {src.text(n) for n in found.get("name", ()) if _within(uses, n)}
        spans = [*uses, *(self._named(found, used)), *(self._typed(found))]
        self._spans = _merged(spans)
        marked: list[tuple[int, int]] = []
        for obj in found.get("obj", ()):
            entries = [e for e in obj.named_children if e.type == "pair"]
            if any(css_property(k) in _MARKING for k in (_key(e, src) for e in entries) if k is not None):
                self._marked.update(e.id for e in entries)
                marked.extend((e.start_byte, e.end_byte) for e in entries)
        self._marked_spans = _merged(marked)

    def _named(self, found: Mapping[str, Sequence[Any]], used: set[str]) -> Iterable[tuple[int, int]]:
        src = self._src
        for node in found.get("bound", ()):  # a variable or a function
            name = node.child_by_field_name("name")
            if name is not None and (src.text(name) in used or _STYLE_NAME.search(src.text(name))):
                yield node.start_byte, node.end_byte
        for node in found.get("pair", ()):
            name = _key(node, src)
            if name is not None and _STYLE_NAME.search(name):
                yield node.start_byte, node.end_byte
        for node in found.get("attr", ()):
            if node.named_children and _STYLE_NAME.search(src.text(node.named_children[0])):
                yield node.start_byte, node.end_byte
        for node in found.get("call", ()):
            function, args = node.child_by_field_name("function"), node.child_by_field_name("arguments")
            if function is None or args is None or args.type != "arguments":
                continue
            named = function.child_by_field_name("property") or function
            owner = function.child_by_field_name("object")
            if ((named.type in ("identifier", "property_identifier") and _STYLE_NAME.search(src.text(named)))
                    or (owner is not None and owner.type == "identifier" and _STYLE_NAME.search(src.text(owner)))
                    or any(a.type == "member_expression" and _STYLE_MEMBER.search(src.text(a))
                           for a in args.named_children)):
                yield args.start_byte, args.end_byte

    def _typed(self, found: Mapping[str, Sequence[Any]]) -> Iterable[tuple[int, int]]:
        for node in found.get("bound", ()):
            given = node.child_by_field_name("type") or node.child_by_field_name("return_type")
            if given is not None and _STYLE_TYPE.search(self._src.text(given)):
                yield node.start_byte, node.end_byte
        for node in found.get("link", ()):
            if node.type in ("as_expression", "satisfies_expression") and node.named_children[1:] and \
                    _STYLE_TYPE.search(self._src.text(node.named_children[-1])):
                yield node.start_byte, node.end_byte

    def holds(self, pair: Any) -> bool:
        """Whether the object entry `pair` is style."""
        return pair.id in self._marked or _within(self._spans, pair)

    def around(self, value: Any) -> bool:
        """Whether `value` is anywhere inside a style object (an object nested in one included)."""
        return _within(self._marked_spans, value) or _within(self._spans, value)


def _merged(spans: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


def _within(spans: Sequence[tuple[int, int]], node: Any) -> bool:
    i = bisect.bisect_right(spans, (node.start_byte, float("inf"))) - 1
    return i >= 0 and node.end_byte <= spans[i][1]
