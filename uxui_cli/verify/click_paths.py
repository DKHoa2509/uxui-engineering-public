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

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .a11y_elements import (CLICK_PROP, INPUT_TAG, KEY_PROPS, ROLE_PROP, TABINDEX_PROP, TYPE_PROP, Verdict, click_access,
                            has_spread, is_intrinsic, static_value)
from .click_file import MAX_VISITS, ClickFile, FileElements, Spent
from .facts import ElementFact
from .handler_text import Handler, action, checks_target, clicked_ref, closes, expression, goes_to, is_idle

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
_BUBBLING_INPUTS = frozenset({"checkbox", "radio"})
_OWN_WORK = frozenset({CLICK_PROP, "onchange", "oninput", *KEY_PROPS, "popovertarget", "command", "commandfor"})
_SUBMITS = frozenset({"submit", "reset"})
_DIALOG = "dialog"
@dataclass(frozen=True)
class ClickPaths:
    """`elementId` -> `KEYBOARD_STATES`; `undecided`: those of `NOT_SHOWN` that were an Issue without it."""

    found: Mapping[int, str]
    undecided: frozenset[int]


def _item(file: FileElements, el: ElementFact, role: str) -> Verdict:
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


def _from_combobox(file: FileElements, box: ElementFact) -> Verdict:
    """The focus and the keys stay in a combobox that names the popup by its ID."""
    name = expression(file.props[box.element_id].get("id"), file.jsx)
    found = Verdict.ISSUE
    for el in file.elements:
        file.visit()
        if file.tree(el) != file.tree(box) or file.static(el, ROLE_PROP) != _COMBOBOX:
            continue
        props = file.props[el.element_id]
        if name is not None and KEY_PROPS & props.keys() and any(
                expression(props.get(p), file.jsx) == name for p in _LABELS_POPUP):
            return Verdict.OK
        found = Verdict.UNKNOWN
    return found


def _bubbles(file: FileElements, el: ElementFact, handler: Handler | None) -> bool:
    if handler is None or checks_target(handler):
        return False
    return any(_plain_control(file, x) and not _stopped(file, x, el) for x in file.below(el))


def _plain_control(file: FileElements, x: ElementFact) -> bool:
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


def _stopped(file: FileElements, x: ElementFact, el: ElementFact) -> bool:
    for around in file.above(x):
        if around.element_id == el.element_id:
            return False
        if CLICK_PROP in file.props[around.element_id]:
            return True
    return True


def _links_there(file: FileElements, el: ElementFact, handler: Handler) -> bool:
    for x in file.below(el):
        props = file.props[x.element_id]
        if not (file.reachable(x) if is_intrinsic(x.tag) else x.element_id not in file.off):
            continue
        for name in ("href", "to"):
            place = expression(props.get(name), file.jsx)
            if place is not None and goes_to(handler, place):
                return True
    return False


def _clicks_a_control(file: FileElements, el: ElementFact, handler: Handler) -> bool:
    ref = clicked_ref(handler)
    return ref is not None and file.has_ref(el, ref)


def _decide(file: FileElements, el: ElementFact) -> Verdict:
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
    known, found, undecided = FileElements(elements, file), {}, set()
    for el, verdict in asked:
        try:
            decided = _decide(known, el) if known.visits <= MAX_VISITS else Verdict.UNKNOWN
        except Spent:
            decided = Verdict.UNKNOWN
        if decided is Verdict.OK:
            found[el.element_id] = REACHED
        elif decided is Verdict.UNKNOWN and verdict is Verdict.ISSUE:
            found[el.element_id] = NOT_SHOWN
            undecided.add(el.element_id)
    return ClickPaths(found, frozenset(undecided))
