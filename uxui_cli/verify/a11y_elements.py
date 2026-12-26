"""Static accessibility of one element (Story 6.5; FR-22; AD-5, AD-10, AD-11): the one decision the Checks
`img-alt` and `click-non-interactive` apply, and the one the JSX Source adapter reads to count what they cannot decide.

Both read an element as the Source adapters give it: its `tag` and its `attributes` (name, value). In HTML every
value is literal text (`html.parser`, lower-case names). In JSX (`jsx=True`) a string prop is its text, an expression
prop is its source with the braces (`{0}`, `{role}`), a valueless prop is `None` and a spread is (`...`, source).

- Only intrinsic elements are decided: a tag that starts with a lower-case letter and has no `.` (`<Image />`,
  `<motion.div>` are components: their root element is checked in the file that defines them) and no `-` (a custom
  element sets its own semantics, which the source does not show).
- A spread may carry any prop, so an element with one is never decided here; the JSX adapter already counts each
  spread as an unanalyzed expression (Story 6.3), so the file is `CLASS_EXPRESSION_UNANALYZED` and never `PASS`.
- `img`: an `alt` prop, whatever its value (`alt=""` marks a decorative image), decides it; without one: Issue.
- Click handler (`onClick`) on an element: no Issue when the element is a native control (`button`, `select`,
  `textarea`, `option`, `summary`, `input` not `type="hidden"`, `a`/`area` with `href`, `audio`/`video` with
  `controls`) or when it has an interactive ARIA `role`, a `tabIndex` of 0 or more and a key handler (`onKeyDown`,
  `onKeyUp`, `onKeyPress`). A `role`, `tabIndex` or `input` `type` written as an expression that decides the result is
  `UNKNOWN`: no Issue, and the JSX adapter counts each such value as unanalyzed (never a silent pass).
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from enum import Enum

Attributes = Sequence[tuple[str, str | None]]

SPREAD_PROP = "..."
_MARK = "\ufffc"  # what a template mark writes, as the HTML adapter reads it (`adapters.html_marks.HOLE`)
IMG_TAG = "img"
ALT_PROP = "alt"
CLICK_PROP = "onclick"  # names compared lower-case: JSX `onClick`, HTML `onclick`
KEY_PROPS = frozenset({"onkeydown", "onkeyup", "onkeypress"})
ROLE_PROP = "role"
TABINDEX_PROP = "tabindex"
TYPE_PROP = "type"
HIDDEN_INPUT_TYPE = "hidden"
# Native controls: interactive whatever their props (WAI-ARIA in HTML, implicit roles of interactive content).
NATIVE_CONTROLS = frozenset({"button", "select", "textarea", "option", "summary"})
# Native elements interactive only with the given prop (`<a>` without `href` is not a link).
CONTROL_WITH_PROP = {"a": "href", "area": "href", "audio": "controls", "video": "controls"}
INPUT_TAG = "input"
# WAI-ARIA 1.2 widget roles a user operates (not composite containers such as `grid`, `tablist`).
INTERACTIVE_ROLES = frozenset({
    "button", "checkbox", "combobox", "gridcell", "link", "menuitem", "menuitemcheckbox", "menuitemradio", "option",
    "radio", "scrollbar", "searchbox", "slider", "spinbutton", "switch", "tab", "textbox", "treeitem"})
# `tabIndex` at or above this value puts the element in the keyboard focus order.
FOCUSABLE_TABINDEX_MIN = 0
# A JSX expression whose whole value is a literal: a string, a template without substitution, or an integer.
_JSX_LITERAL = re.compile(r"""^\{\s*(?:"([^"\\]*)"|'([^'\\]*)'|`([^`\\$]*)`|(-?\d+))\s*\}$""")


class Verdict(Enum):
    NOT_APPLICABLE = "not-applicable"
    OK = "ok"
    ISSUE = "issue"
    UNKNOWN = "unknown"


def is_intrinsic(tag: str) -> bool:
    return bool(tag) and tag[0].islower() and "." not in tag and "-" not in tag


def has_spread(attributes: Attributes, jsx: bool) -> bool:
    """A JSX spread, or in HTML a template mark in the place of an attribute (`<img {{ attrs }}>`)."""
    return any(name == SPREAD_PROP and (jsx or value == _MARK) for name, value in attributes)


def props_of(attributes: Attributes) -> dict[str, str | None]:
    """Props by lower-case name; the last of duplicates wins (as `html-document` and React read them)."""
    return {name.lower(): value for name, value in attributes if name != SPREAD_PROP}


def static_value(value: str | None, jsx: bool) -> tuple[bool, str | None]:
    """(known, text) of a prop value: HTML text and JSX strings are known; a JSX expression is known only when it is a
    literal (`{0}`, `{'button'}`), an HTML value only without a template mark."""
    if value is not None and not jsx and _MARK in value:
        return False, None
    if value is None or not jsx or not value.startswith("{"):
        return True, value
    match = _JSX_LITERAL.match(value)
    if match is None:
        return False, None
    return True, next(g for g in match.groups() if g is not None)


def img_alt(tag: str, attributes: Attributes, jsx: bool) -> Verdict:
    """Verdict of the `img-alt` Check on one element."""
    if tag.lower() != IMG_TAG or not is_intrinsic(tag) or has_spread(attributes, jsx):
        return Verdict.NOT_APPLICABLE
    return Verdict.OK if ALT_PROP in props_of(attributes) else Verdict.ISSUE


def click_access(tag: str, attributes: Attributes, jsx: bool) -> tuple[Verdict, tuple[str, ...]]:
    """(verdict of the `click-non-interactive` Check on one element, names of the props written as expressions that
    keep it from being decided: non-empty only for `UNKNOWN`)."""
    props = props_of(attributes)
    if not is_intrinsic(tag) or has_spread(attributes, jsx) or CLICK_PROP not in props:
        return Verdict.NOT_APPLICABLE, ()
    name = tag.lower()
    if name in NATIVE_CONTROLS or (name in CONTROL_WITH_PROP and CONTROL_WITH_PROP[name] in props):
        return Verdict.OK, ()
    if name == INPUT_TAG:
        known, kind = static_value(props.get(TYPE_PROP), jsx)
        if not known:
            return Verdict.UNKNOWN, (_written(attributes, TYPE_PROP),)
        return (Verdict.ISSUE if (kind or "").strip().lower() == HIDDEN_INPUT_TYPE else Verdict.OK), ()
    if not KEY_PROPS & props.keys() or ROLE_PROP not in props or TABINDEX_PROP not in props:
        return Verdict.ISSUE, ()
    unknown: list[str] = []
    known, role = static_value(props[ROLE_PROP], jsx)
    if not known:
        unknown.append(_written(attributes, ROLE_PROP))
    elif not role or role.split()[0].lower() not in INTERACTIVE_ROLES:
        return Verdict.ISSUE, ()  # the first token is the role a browser applies
    known, index = static_value(props[TABINDEX_PROP], jsx)
    if not known:
        unknown.append(_written(attributes, TABINDEX_PROP))
    elif not _focusable(index):
        return Verdict.ISSUE, ()
    return (Verdict.UNKNOWN, tuple(unknown)) if unknown else (Verdict.OK, ())


def _focusable(index: str | None) -> bool:
    try:
        return index is not None and int(index.strip()) >= FOCUSABLE_TABINDEX_MIN
    except ValueError:
        return False  # not an integer: browsers ignore it, the element is not focusable


def _written(attributes: Attributes, lower_name: str) -> str:
    """The prop name as written (the last one of that lower-case name)."""
    return [name for name, _ in attributes if name.lower() == lower_name][-1]
