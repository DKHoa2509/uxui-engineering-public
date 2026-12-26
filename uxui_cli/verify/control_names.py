"""Does a button or link have a name? The one decision of the Check `control-name` (A11Y-005) and of the Source
adapters that read what is inside the element (feedback on alpha.10, point 5). Pure.

A name comes from the element's own `aria-label`, `aria-labelledby` or `title`, or from its content: text, an image with
an `alt`, a child with one of those attributes. Content of a child with `aria-hidden="true"` names nothing (`<span
aria-hidden="true">×</span>`). The adapters give the content as one of:

- `named`: static text or a named child is there;
- `data`: a value the page writes as text (`{label}`, `{{ item.name }}`), taken for a name and only counted
  (`consistencySignals.controlNamesFromData`);
- `unknown`: no static name, but a component or an expression that may render one;
- `none`: nothing inside can give a name.

Only `none` on a `button` or `a[href]` without a naming attribute is an Issue: `<button><CloseIcon /></button>` is
`unknown`, so never an Issue; a button holding only components is listed for review (`consistencySignals`). Nor is one with
`hidden` written on it or around it, or inside a `<template>` (`not_shown`): a script fills it before it is seen.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping

from .a11y_elements import ALT_PROP, IMG_TAG, Attributes, Verdict, has_spread, is_intrinsic, props_of, static_value
from .facts import ElementFact

CONTENT_NAMED, CONTENT_DATA, CONTENT_UNKNOWN, CONTENT_NONE = "named", "data", "unknown", "none"
CONTENT_STATES = (CONTENT_NAMED, CONTENT_DATA, CONTENT_UNKNOWN, CONTENT_NONE)  # the first one found names the element
LINK_TAG, HREF_PROP = "a", "href"
# Elements the adapters read the content of.
NAMED_FROM_CONTENT = frozenset({"button", LINK_TAG})
_NAMING_PROPS = ("aria-label", "aria-labelledby", "title")
_HIDDEN_PROP = "aria-hidden"
_HIDDEN, _UNTIL_FOUND, _TEMPLATE = "hidden", "until-found", "template"
# Attributes that set the content or a name when the page runs (React, Vue, Alpine).
_DYNAMIC_PROPS = frozenset({"dangerouslysetinnerhtml", "children", "v-text", "v-html", "x-text", "x-html"})
_BINDING_PREFIXES = ("v-bind:", "x-bind:", ":")


def names_itself(tag: str, attributes: Attributes, jsx: bool) -> str:
    """What the element's own attributes say about its name (`CONTENT_*`)."""
    props = {name.lower(): value for name, value in attributes}
    naming = (*_NAMING_PROPS, ALT_PROP) if tag.lower() == IMG_TAG else _NAMING_PROPS
    for name in naming:
        if name in props:
            known, text = static_value(props[name], jsx)
            if not known or (text or "").strip():
                return CONTENT_NAMED  # an expression is taken for a name: the author wrote one
    if has_spread(attributes, jsx) or props.keys() & _DYNAMIC_PROPS or any(
            name.startswith(_BINDING_PREFIXES) and name.rsplit(":", 1)[-1] in naming for name in props):
        return CONTENT_UNKNOWN
    return CONTENT_NONE


def hidden_from_names(attributes: Attributes, jsx: bool) -> bool:
    """Whether `aria-hidden="true"` keeps this element and what is in it out of every name."""
    for name, value in attributes:
        if name.lower() == _HIDDEN_PROP:
            known, text = static_value(value, jsx)
            return known and (text == "true" or value == "{true}" or (jsx and value is None))
    return False


def strongest(states: Iterable[str]) -> str:
    """What all of several parts say together."""
    return min(states, key=CONTENT_STATES.index, default=CONTENT_NONE)


def _hidden(attributes: Attributes, jsx: bool) -> bool:
    """`hidden` as written: not `hidden={x}`, and not `until-found`, which a page search shows."""
    props = props_of(attributes)
    if _HIDDEN not in props or has_spread(attributes, jsx):
        return False
    value = props[_HIDDEN]
    if value is None or value == "{true}":
        return True
    known, text = static_value(value, jsx)
    return known and (text or "").strip().lower() != _UNTIL_FOUND and (not jsx or bool(text))


def not_shown(el: ElementFact, by_id: Mapping[int, ElementFact], jsx: bool) -> bool:
    """The element is hidden as written, or part of a `<template>` (module text)."""
    at: ElementFact | None = el
    while at is not None:
        if is_intrinsic(at.tag) and (_hidden(at.attributes, jsx) or (at is not el and at.tag == _TEMPLATE)):
            return True
        at = by_id.get(at.parent_id) if at.parent_id is not None else None
    return False


def _name_state(tag: str, attributes: Attributes, content: str | None, jsx: bool) -> str | None:
    """`CONTENT_*` of the element with its own attributes; None when no name is asked of it."""
    if tag not in NAMED_FROM_CONTENT or content is None:
        return None
    if tag == LINK_TAG and not has_spread(attributes, jsx) and HREF_PROP not in {n.lower() for n, _ in attributes}:
        return None
    if hidden_from_names(attributes, jsx):
        return None  # no assistive technology meets it
    return strongest((names_itself(tag, attributes, jsx), content))


def control_name(tag: str, attributes: Attributes, content: str | None, jsx: bool) -> Verdict:
    """Verdict of the Check on one element."""
    state = _name_state(tag, attributes, content, jsx)
    if state is None:
        return Verdict.NOT_APPLICABLE
    if state in (CONTENT_NAMED, CONTENT_DATA):
        return Verdict.OK
    return Verdict.UNKNOWN if state == CONTENT_UNKNOWN else Verdict.ISSUE


def name_from_data(tag: str, attributes: Attributes, content: str | None, jsx: bool) -> bool:
    """Only a value the page writes names the element."""
    return _name_state(tag, attributes, content, jsx) == CONTENT_DATA
