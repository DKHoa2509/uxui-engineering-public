"""Classes given outside a JSX attribute (FR-22; AD-10, AD-11): element factories, `.attrs()`, the DOM.

- `createElement(type, { className })`, `cloneElement(el, { className })` (`React.` or not) and
  `styled.x.attrs({ className })`, also as a function returning the object: the props are read as those of a JSX
  element: `className`/`class` statically, any other class prop, a spread, props that are no object and a computed key
  are one `unanalyzed-expression` each; the other props hold no class.
- `el.className = …` / `+=`, `el.classList.add(…)`, `.toggle(cls, …)`, `.replace(old, cls)`: the classes set, or one
  `unanalyzed-expression` when not static. `remove` and `contains` set none.

These classes belong to no JSX element (`elementId` None). `setAttribute('class', …)` is not read.
"""
from __future__ import annotations

from typing import Any

from ...config import CLASS_PROP_NAMES, CLASS_PROP_SUFFIX, CSS_IN_JS_ROOTS, READ_CLASS_PROPS
from .jsx_callee import ATTRS_METHOD, IDENTIFIER, MEMBER, callee, member_name
from .jsx_variants import VariantReader

_ELEMENT_FACTORIES = frozenset({"createElement", "cloneElement"})
_PROPS_ARGUMENT = 1
_CLASS_NAME, _CLASS_LIST = "className", "classList"
# `classList` methods that set a class -> their arguments that are classes set.
_CLASS_LIST_SET = {"add": slice(None), "toggle": slice(0, 1), "replace": slice(1, 2)}
ASSIGNMENTS = frozenset({"assignment_expression", "augmented_assignment_expression"})
# Text without any of these gives no class here (the `.ts` prefilter).
CLASS_MARKERS = (*sorted(_ELEMENT_FACTORIES), ATTRS_METHOD, _CLASS_NAME, _CLASS_LIST)
_NO_PROPS = frozenset({"null", "undefined"})


class PropsReader(VariantReader):
    """The class reader that also reads the props of element factories and the DOM's class setters."""

    def class_value(self, node: Any, element_id: int | None) -> bool:
        """Reads a `className` value; True when a part is not static. A class-merge call is read when the walk
        reaches it."""
        return not self.merge_value(node) and self.class_prop_tokens(node, element_id)

    def props_call(self, function: Any, arguments: Any) -> None:
        """The classes a call sets, when it is one of the calls of the module text."""
        if function.type not in (IDENTIFIER, MEMBER) or arguments.type != "arguments":
            return
        found = callee(function, self.src)
        args = [a for a in arguments.named_children if a.type != "comment"]
        if (found.last or found.root) in _ELEMENT_FACTORIES:
            for props in args[_PROPS_ARGUMENT:_PROPS_ARGUMENT + 1]:
                self._props(props)
        elif found.last == ATTRS_METHOD and found.root in CSS_IN_JS_ROOTS:
            for props in args:
                body = props.child_by_field_name("body") if props.type == "arrow_function" else None
                self._props(body if body is not None else props)
        elif found.last in _CLASS_LIST_SET and self._is_class_list(function.child_by_field_name("object")):
            for arg in args[_CLASS_LIST_SET[found.last]]:
                self._set_class(arg)

    def _is_class_list(self, node: Any) -> bool:
        if node is None or node.type not in (IDENTIFIER, MEMBER):
            return False
        return (member_name(node, self.src) if node.type == MEMBER else self.src.text(node)) == _CLASS_LIST

    def class_assignment(self, node: Any) -> None:
        target, value = node.child_by_field_name("left"), node.child_by_field_name("right")
        if (target is None or value is None or target.type != MEMBER or member_name(target, self.src) != _CLASS_NAME
                or value.type in ASSIGNMENTS):  # `a.className = b.className = 'x'`: read at the inner one
            return
        self._set_class(value)

    def _set_class(self, value: Any) -> None:
        if self.class_value(value, None):
            self.unanalyzed(value)

    def _props(self, node: Any) -> None:
        while node.type == "parenthesized_expression" and node.named_child_count == 1:
            node = node.named_children[0]
        if node.type in _NO_PROPS:
            return
        if node.type != "object":
            self.unanalyzed(node)
            return
        for entry in node.named_children:
            if entry.type in ("comment", "method_definition"):
                continue
            name, value = self.object_entry(entry)
            if name is None:
                self.unanalyzed(entry)
            elif value is not None and name in READ_CLASS_PROPS:
                self._set_class(value)
            elif name in CLASS_PROP_NAMES or name.endswith(CLASS_PROP_SUFFIX):
                self.unanalyzed(entry)
