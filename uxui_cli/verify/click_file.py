"""The elements of one file as `click_paths` asks about them: what is around and inside one, whether the keyboard gets to
it, and which controls have an action or a `ref`. Pure.

Every walk counts against `MAX_VISITS` (`Spent` past it); what is asked for each handler of the file is indexed once.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field

from .a11y_elements import (CLICK_PROP, CONTROL_WITH_PROP, HIDDEN_INPUT_TYPE, INPUT_TAG, KEY_PROPS, TABINDEX_PROP,
                            TYPE_PROP, Verdict, is_intrinsic, props_of, static_value)
from .facts import ElementFact
from .handler_text import Handler, action, expression, read_handler

_CONTROLS = frozenset({"button", "summary", "select", "textarea"})
_SAME_ACTION = (CLICK_PROP, *sorted(KEY_PROPS), "onchange", "onfocus")
_COMPONENT_ACTION = frozenset({"onclick", "onpress", "onselect", "onclose", "ondismiss", "onsubmit"})
_DRAWINGS = ("Icon", "Svg", "Logo", "Image", "Avatar")  # components named so draw a picture, no control
# Elements looked at per file for all its handlers; past it nothing more is decided (a page nested 10,000 deep).
MAX_VISITS = 500_000


class Spent(Exception):
    """`MAX_VISITS` elements were looked at."""


@dataclass(frozen=True)
class ClickFile:
    """What the adapter knows of the file besides its elements. `trees`: `elementId` -> the tree it stands in (a component
    returns one tree; empty: the file is one page); `constant`: the text of a handler kept in a `const` of the file."""

    jsx: bool
    trees: Mapping[int, int] = field(default_factory=dict)
    constant: Callable[[str], str | None] = lambda name: None


class FileElements:
    def __init__(self, elements: Sequence[ElementFact], file: ClickFile) -> None:
        self.file, self.jsx = file, file.jsx
        self.elements = elements
        self.by_id = {el.element_id: el for el in elements}
        self.props = {el.element_id: props_of(el.attributes) for el in elements}
        self.children: dict[int, list[ElementFact]] = {}
        self.off: set[int] = set()  # hidden, inert or turned off, itself or around it
        for el in elements:
            if el.parent_id is not None:
                self.children.setdefault(el.parent_id, []).append(el)
            if el.parent_id in self.off or self._turned_off(el):
                self.off.add(el.element_id)
        self.visits = 0
        self.popups: dict[int, Verdict] = {}  # container -> what a combobox does for it
        self._entered: dict[int, bool] = {}
        self._actions: dict[tuple[int | None, str], list[int]] | None = None  # (tree, action) -> the controls with it
        self._anywhere: dict[str, list[int]] = {}  # action -> the controls of the file with it
        self._refs: set[tuple[int | None, str]] | None = None  # (tree, ref) of each control

    def static(self, el: ElementFact, name: str) -> str | None:
        """The text of a prop, None when it is absent or an expression."""
        known, text = static_value(self.props[el.element_id].get(name), self.jsx)
        return text if known else None

    def _on(self, el: ElementFact, name: str) -> bool:
        """A boolean prop that is on for certain (`disabled`, `disabled={true}`)."""
        props = self.props[el.element_id]
        return name in props and (props[name] in (None, "{true}") or (not self.jsx or bool(self.static(el, name))))

    def _turned_off(self, el: ElementFact) -> bool:
        if not is_intrinsic(el.tag):
            return False
        value = self.props[el.element_id].get("aria-hidden")
        return (any(self._on(el, name) for name in ("disabled", "hidden", "inert"))
                or self.static(el, "aria-hidden") == "true" or value == "{true}"
                or "hidden" in (self.static(el, "classname" if self.jsx else "class") or "").split())

    def handler(self, el: ElementFact, name: str = CLICK_PROP) -> Handler | None:
        """The handler of a prop; one kept in a constant of the file is read there."""
        value = self.props[el.element_id].get(name)
        found = read_handler(value, self.jsx)
        if found is not None and self.jsx:
            kept = self.file.constant(found.text)
            found = read_handler("{" + kept + "}", True) if kept is not None else found
        return found

    def visit(self) -> None:
        self.visits += 1
        if self.visits > MAX_VISITS:
            raise Spent

    def above(self, el: ElementFact) -> Iterator[ElementFact]:
        while el.parent_id is not None and el.parent_id in self.by_id:
            el = self.by_id[el.parent_id]
            self.visit()
            yield el

    def below(self, el: ElementFact) -> Iterator[ElementFact]:
        stack = list(self.children.get(el.element_id, ()))
        while stack:
            inner = stack.pop()
            self.visit()
            yield inner
            stack.extend(self.children.get(inner.element_id, ()))

    def reachable(self, el: ElementFact) -> bool:
        props = self.props[el.element_id]
        if el.element_id in self.off or self.static(el, "aria-disabled") == "true" or (
                (self.static(el, TABINDEX_PROP) or "").strip() == "-1"):
            return False
        if el.tag == INPUT_TAG:
            return (self.static(el, TYPE_PROP) or "").lower() != HIDDEN_INPUT_TYPE
        return el.tag in _CONTROLS or (el.tag in ("a", "area") and CONTROL_WITH_PROP[el.tag] in props)

    def offers(self, el: ElementFact) -> Iterator[str]:
        """The actions of a control the keyboard gets to, or of a component that may be one."""
        if self.reachable(el):
            names: Sequence[str] = _SAME_ACTION
        elif el.element_id not in self.off and self.jsx and not is_intrinsic(el.tag) and not el.tag.endswith(_DRAWINGS):
            names = [n for n in self.props[el.element_id]
                     if n in _COMPONENT_ACTION or (n.startswith("on") and n.endswith("change"))]
        else:
            return
        for name in names:
            found = self.handler(el, name) if name in self.props[el.element_id] else None
            done = action(found) if found is not None else None
            if done is not None:
                yield done

    def tab_enters(self, box: ElementFact) -> bool:
        """The container or something in it has a `tabIndex` other than -1."""
        if box.element_id not in self._entered:
            self._entered[box.element_id] = any(
                TABINDEX_PROP in self.props[x.element_id] and (self.static(x, TABINDEX_PROP) or "").strip() != "-1"
                for x in (box, *self.below(box)))
        return self._entered[box.element_id]

    def tree(self, el: ElementFact) -> int | None:
        return self.file.trees.get(el.element_id)

    def elsewhere(self, el: ElementFact, done: str, whole_file: bool) -> bool:
        """Another control has the same action, in the tree of `el` or anywhere in the file."""
        if self._actions is None:
            self._actions = {}
            for other in self.elements:
                for offered in self.offers(other):
                    self._actions.setdefault((self.tree(other), offered), []).append(other.element_id)
                    self._anywhere.setdefault(offered, []).append(other.element_id)
        found = self._anywhere.get(done, ()) if whole_file else self._actions.get((self.tree(el), done), ())
        return any(i != el.element_id for i in found)

    def has_ref(self, el: ElementFact, ref: str) -> bool:
        """A control in the tree of `el` has this `ref`."""
        if self._refs is None:
            named = ((x, expression(self.props[x.element_id].get("ref"), self.jsx)) for x in self.elements)
            self._refs = {(self.tree(x), name) for x, name in named if name is not None and self.reachable(x)}
        return (self.tree(el), ref) in self._refs
