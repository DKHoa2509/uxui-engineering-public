"""Another way to the action of a click handler on an element that is no control (plan alpha.13, 1e; A11Y-005), given by
the HTML and JSX adapters as `ElementFact.keyboard`. Pure.

Only an element `a11y_elements.click_access` calls an Issue or cannot decide is looked at. What a file shows:

- the handler does nothing of its own (it stops the event, or moves the focus);
- an item of a `listbox`, `menu`, `tablist` ... of the file that has the keys and can be focused, also from a `combobox`;
- a control the keyboard gets to, in the same tree of elements, with the same action; for a backdrop (`aria-hidden`), one
  anywhere in the file; a link inside to the same place; a control the handler itself clicks;
- a control inside without work of its own: the click its key makes bubbles up to the handler;
- a `<dialog>`: Escape closes it.

`undecided`: the file does not show enough (an item without its container, a `<dialog>` that does something else): it is
partly checked. Everything else stays an Issue. Only `onClick` is read: `onMouseDown`, `onPointerUp` serve dragging and
keeping the focus.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field

from .a11y_elements import (CLICK_PROP, CONTROL_WITH_PROP, HIDDEN_INPUT_TYPE, INPUT_TAG, KEY_PROPS, ROLE_PROP,
                            TABINDEX_PROP, TYPE_PROP, Verdict, click_access, has_spread, is_intrinsic, props_of,
                            static_value)
from .facts import ElementFact
from .handler_text import (Handler, action, checks_target, clicked_ref, closes, expression, goes_to, is_idle,
                           read_handler)

REACHED, NOT_SHOWN = "reached", "not-shown"
KEYBOARD_STATES = (REACHED, NOT_SHOWN)
CLICK_UNDECIDED_MESSAGE = "Click handler whose keyboard access this file does not show; not decided (partly checked)"

_POPUPS = frozenset({"listbox", "tree", "grid"})  # a script focuses them when they open; a combobox may hold their focus
_SHOWN = frozenset({"tablist", "menubar", "radiogroup"})  # always there: Tab must get to one of the items
_MENUS, _GRIDS = frozenset({"menu", "menubar"}), frozenset({"grid", "treegrid"})
_CONTAINERS: Mapping[str, frozenset[str]] = {
    "option": frozenset({"listbox"}), "tab": frozenset({"tablist"}), "treeitem": frozenset({"tree"}),
    "menuitem": _MENUS, "menuitemcheckbox": _MENUS, "menuitemradio": _MENUS, "gridcell": _GRIDS, "row": _GRIDS,
    "radio": frozenset({"radiogroup"})}
_COMBOBOX, _LABELS_POPUP = "combobox", ("aria-controls", "aria-owns")
_CONTROLS = frozenset({"button", "summary", "select", "textarea"})
_BUBBLING_INPUTS = frozenset({"checkbox", "radio"})
_SAME_ACTION = (CLICK_PROP, *sorted(KEY_PROPS), "onchange", "onfocus")
_COMPONENT_ACTION = frozenset({"onclick", "onpress", "onselect", "onclose", "ondismiss", "onsubmit"})
_DRAWINGS = ("Icon", "Svg", "Logo", "Image", "Avatar")  # components named so draw a picture, no control
_OWN_WORK = frozenset({CLICK_PROP, "onchange", "oninput", *KEY_PROPS, "popovertarget", "command", "commandfor"})
_SUBMITS = frozenset({"submit", "reset"})
_DIALOG = "dialog"
# Elements looked at per file for all its handlers; past it nothing more is decided (a page nested 10,000 deep).
MAX_VISITS = 500_000


@dataclass(frozen=True)
class ClickFile:
    """What the adapter knows of the file besides its elements. `trees`: `elementId` -> the tree it stands in (a component
    returns one tree; empty: the file is one page); `constant`: the text of a handler kept in a `const` of the file."""

    jsx: bool
    trees: Mapping[int, int] = field(default_factory=dict)
    constant: Callable[[str], str | None] = lambda name: None


@dataclass(frozen=True)
class ClickPaths:
    """`elementId` -> `KEYBOARD_STATES`; `undecided`: those of `NOT_SHOWN` that were an Issue without it."""

    found: Mapping[int, str]
    undecided: frozenset[int]


class _File:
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
        self._actions: dict[int | None, dict[str, list[int]]] | None = None  # tree -> action -> the controls with it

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

    def above(self, el: ElementFact) -> Iterator[ElementFact]:
        while el.parent_id is not None and el.parent_id in self.by_id:
            el = self.by_id[el.parent_id]
            self.visits += 1
            yield el

    def below(self, el: ElementFact) -> Iterator[ElementFact]:
        stack = list(self.children.get(el.element_id, ()))
        while stack:
            inner = stack.pop()
            self.visits += 1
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
                    self._actions.setdefault(self.tree(other), {}).setdefault(offered, []).append(other.element_id)
        trees = self._actions.values() if whole_file else (self._actions.get(self.tree(el), {}),)
        return any(i != el.element_id for t in trees for i in t.get(done, ()))


def _item(file: _File, el: ElementFact, role: str) -> Verdict:
    """An item of a composite widget: does its container have the keys, and can the focus get in?"""
    box, component = None, False
    for around in file.above(el):
        if (file.static(around, ROLE_PROP) or "").strip() in _CONTAINERS[role]:
            box = around
            break
        component = component or not is_intrinsic(around.tag)
    if box is None:
        return Verdict.UNKNOWN if component or el.parent_id is None else Verdict.ISSUE
    if has_spread(box.attributes, file.jsx):
        return Verdict.UNKNOWN
    kind = (file.static(box, ROLE_PROP) or "").strip()
    own, item = file.props[box.element_id], file.props[el.element_id]
    enters = file.tab_enters(box) if kind in _SHOWN else (
        TABINDEX_PROP in own or TABINDEX_PROP in item or "aria-activedescendant" in own)
    if enters and KEY_PROPS & (own.keys() | item.keys()):
        return Verdict.OK
    if kind not in _POPUPS:
        return Verdict.ISSUE
    if box.element_id not in file.popups:
        file.popups[box.element_id] = _from_combobox(file, box)
    return file.popups[box.element_id]


def _from_combobox(file: _File, box: ElementFact) -> Verdict:
    """The focus and the keys stay in a combobox that names the popup by its ID."""
    name = expression(file.props[box.element_id].get("id"), file.jsx)
    found = Verdict.ISSUE
    for el in file.elements:
        file.visits += 1
        if file.tree(el) != file.tree(box) or file.static(el, ROLE_PROP) != _COMBOBOX:
            continue
        props = file.props[el.element_id]
        if name is not None and KEY_PROPS & props.keys() and any(
                expression(props.get(p), file.jsx) == name for p in _LABELS_POPUP):
            return Verdict.OK
        found = Verdict.UNKNOWN
    return found


def _bubbles(file: _File, el: ElementFact, handler: Handler | None) -> bool:
    if handler is None or checks_target(handler):
        return False
    return any(_plain_control(file, x) and not _stopped(file, x, el) for x in file.below(el))


def _plain_control(file: _File, x: ElementFact) -> bool:
    kind = (file.static(x, TYPE_PROP) or "").lower()
    if not file.reachable(x) or not (x.tag in ("button", "summary") or (x.tag == INPUT_TAG and kind in _BUBBLING_INPUTS)):
        return False
    props = file.props[x.element_id]
    if _OWN_WORK & props.keys() or has_spread(x.attributes, file.jsx) or kind in _SUBMITS:
        return False
    parent = file.by_id.get(x.parent_id) if x.parent_id is not None else None
    if parent is not None and "aschild" in file.props[parent.element_id]:
        return False  # the component around it gives it its work
    known, _ = static_value(props.get(TYPE_PROP), file.jsx)
    submits = x.tag == "button" and (TYPE_PROP not in props or not known) and any(a.tag == "form" for a in file.above(x))
    return not submits


def _stopped(file: _File, x: ElementFact, el: ElementFact) -> bool:
    for around in file.above(x):
        if around.element_id == el.element_id:
            return False
        if CLICK_PROP in file.props[around.element_id]:
            return True
    return True


def _clicks_a_control(file: _File, el: ElementFact, handler: Handler) -> bool:
    ref = clicked_ref(handler)
    return ref is not None and any(expression(file.props[x.element_id].get("ref"), file.jsx) == ref and file.reachable(x)
                                   for x in file.elements if file.tree(x) == file.tree(el))


def _links_there(file: _File, el: ElementFact, handler: Handler) -> bool:
    for x in file.below(el):
        props = file.props[x.element_id]
        if not (file.reachable(x) if is_intrinsic(x.tag) else x.element_id not in file.off):
            continue
        for name in ("href", "to"):
            place = expression(props.get(name), file.jsx)
            if place is not None and goes_to(handler, place):
                return True
    return False


def _decide(file: _File, el: ElementFact) -> Verdict:
    handler = file.handler(el)
    if handler is not None and is_idle(handler):
        return Verdict.OK
    role = ((file.static(el, ROLE_PROP) or "").split() or [""])[0].lower()
    item = _item(file, el, role) if role in _CONTAINERS else Verdict.ISSUE
    if item is Verdict.OK:
        return item
    done = action(handler) if handler is not None else None
    backdrop = file.static(el, "aria-hidden") == "true" or file.props[el.element_id].get("aria-hidden") == "{true}"
    if handler is not None and done is not None and (
            file.elsewhere(el, done, backdrop) or _links_there(file, el, handler) or _clicks_a_control(file, el, handler)):
        return Verdict.OK
    if _bubbles(file, el, handler):
        return Verdict.OK
    if el.tag == _DIALOG:
        closed = "open" not in file.props[el.element_id]
        return Verdict.OK if closed and ("oncancel" in file.props[el.element_id] or (
            handler is not None and closes(handler))) else Verdict.UNKNOWN
    return item


def click_paths(elements: Sequence[ElementFact], file: ClickFile) -> ClickPaths:
    asked = [(el, verdict) for el in elements
             if (verdict := click_access(el.tag, el.attributes, file.jsx)[0]) in (Verdict.ISSUE, Verdict.UNKNOWN)]
    if not asked:
        return ClickPaths({}, frozenset())
    known, found, undecided = _File(elements, file), {}, set()
    for el, verdict in asked:
        decided = _decide(known, el) if known.visits <= MAX_VISITS else Verdict.UNKNOWN
        if decided is Verdict.OK:
            found[el.element_id] = REACHED
        elif decided is Verdict.UNKNOWN and verdict is Verdict.ISSUE:
            found[el.element_id] = NOT_SHOWN
            undecided.add(el.element_id)
    return ClickPaths(found, frozenset(undecided))
