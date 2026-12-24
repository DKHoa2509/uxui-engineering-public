"""What the JSX/TSX adapter reads around and inside an element, besides its own props (facts schema 8): the element of the
file around it, what may name a button or link (`jsx_content.py`), and the props of a spread local constant
(`jsx_bindings.py`). The walk goes in source order, so the parent comes from a stack, never from `node.parent`.
"""
from __future__ import annotations

from collections.abc import Collection
from typing import Any

from ...config import CLASS_PROP_NAMES, CLASS_PROP_SUFFIX, DESIGN_VALUE_PROPS
from ..a11y_elements import SPREAD_PROP
from ..control_names import NAMED_FROM_CONTENT
from .jsx_bindings import LocalObjects, Prop
from .jsx_content import content_state
from .jsx_parse import SourceText
from .jsx_props import PropsReader

STYLE_PROP = "style"
OPENING_TAG = "jsx_opening_element"
# Characters all followed spreads of one file may add to its facts; past it a spread is an unanalyzed expression again.
MAX_SPREAD_CHARS = 1_000_000
# Props this adapter reads the value of: a spread that may set one is never followed.
_READ_PROPS = frozenset({*CLASS_PROP_NAMES, *DESIGN_VALUE_PROPS, STYLE_PROP})


class ElementReader(PropsReader):
    """The props reader that also knows where the walk is."""

    def __init__(self, src: SourceText, file: str, merge_functions: Collection[str], root: Any) -> None:
        super().__init__(src, file, merge_functions)
        self._entered: Any = None  # the last `jsx_element` seen
        self._around: list[tuple[int, int]] = []  # (end byte, element id) of the elements around the walk
        self.objects = LocalObjects(root, src)
        self._spread_left = MAX_SPREAD_CHARS

    def enter_element(self, node: Any) -> None:
        """A `jsx_element`, seen right before its opening tag."""
        self._entered = node

    def parent_of(self, tag: Any, element_id: int) -> int | None:
        """The nearest element around `tag`; one with children is around what comes before its end."""
        while self._around and self._around[-1][0] <= tag.start_byte:
            self._around.pop()
        parent = self._around[-1][1] if self._around else None
        if tag.type == OPENING_TAG and self._entered is not None:
            self._around.append((self._entered.end_byte, element_id))
        return parent

    def content_of(self, tag: Any, name: str) -> str | None:
        if name not in NAMED_FROM_CONTENT:
            return None
        whole = self._entered if tag.type == OPENING_TAG and self._entered is not None else tag
        return content_state(whole, self.src, self._raw_attributes)

    def _raw_attributes(self, tag: Any) -> list[tuple[str, str | None]]:
        return [self.raw_attribute(a) for a in tag.children_by_field_name("attribute")]

    def raw_attribute(self, attr: Any) -> tuple[str, str | None]:
        if attr.type != "jsx_attribute":
            return SPREAD_PROP, self.src.text(attr)[1:-1].strip().removeprefix(SPREAD_PROP)
        parts = attr.named_children
        if len(parts) < 2:
            return self.src.text(parts[0]), None
        return self.src.text(parts[0]), (self.src.inner(parts[1])[0] if parts[1].type == "string"
                                         else self.src.text(parts[1]))

    def spread(self, attr: Any) -> tuple[Prop, ...] | None:
        """(name, value as an expression, node) of each prop of `{...x}` when `x` is a local constant this adapter can
        follow and none of its keys is one it reads (class, style, `fill` ...)."""
        spread = next((c for c in attr.named_children if c.type == "spread_element"), None)
        name = spread.named_children[0] if spread is not None and spread.named_children else None
        if name is None or name.type != "identifier":
            return None
        props = self.objects.props(self.src.text(name))
        if props is None or any(k in _READ_PROPS or k.endswith(CLASS_PROP_SUFFIX) for k, _, _ in props):
            return None
        self._spread_left -= sum(len(k) + len(text) for k, text, _ in props)
        return props if self._spread_left >= 0 else None
