"""The class keys of a JS/TS file, wherever they are written (plan alpha.13, 2b). Pure.

A component that forwards its own `className` is not partly checked: it says nothing about the class. That is only true
when whoever writes one is read, so every way to write a class key is looked at here, in every JS/TS file, with or without
JSX: `{ className: … }`, `{ 'className': … }`, `{ className }`, `*ClassName`, `classNames`, `x.className = …`,
`x['className'] = …`, a default value (`{ className = '…' }`), a class field, `defaultProps`. What can be read is read; the
rest is one `unanalyzed-expression` there. Not counted: a class that is only read again (`x.className`,
`el.getAttribute('class')`), written somewhere else; `PropTypes.string`, a type. A computed key of an object given to a
component called as a function may be a class key: counted.

`class` alone is no class key of a plain object (`{ class: 'economy' }`).
"""
from __future__ import annotations

from typing import Any

from ...config import CLASS_PROP_SUFFIX
from .jsx_callee import CALL, IDENTIFIER, MEMBER, member_name
from .jsx_props import ASSIGNMENTS, PropsReader
from .jsx_tables import ACCESS, property_name, unwrap

_CLASS_KEYS = frozenset({"className", "classNames"})
_CLASS_GETTER, _CLASS_NAMES = "getAttribute", ("class", "className")
_PROP_TYPES = ("PropTypes", "propTypes")
_KEYS = frozenset({"property_identifier", "string", "shorthand_property_identifier"})
_COMPUTED = "computed_property_name"
# Nodes that give a name a default value -> the field with the name and the one with the value.
_DEFAULTS = {"object_assignment_pattern": ("left", "right"), "required_parameter": ("pattern", "value"),
             "optional_parameter": ("pattern", "value")}
KEY_NODES = frozenset({"object", "pair_pattern", "method_definition", "public_field_definition", *_DEFAULTS})


def is_class_key(name: str | None) -> bool:
    return name is not None and (name in _CLASS_KEYS or name.endswith(CLASS_PROP_SUFFIX))


class ClassKeyReader(PropsReader):
    """The props reader that also reads the class keys of objects, assignments and default values."""

    def class_key_node(self, node: Any) -> None:
        """The walk reached a node of `KEY_NODES`."""
        if node.type == "object":
            for entry in node.named_children if node.id not in self.read_objects else ():
                self._entry(entry)
        elif node.type == "pair_pattern":  # `{ className: c = '…' }`
            value = node.child_by_field_name("value")
            if value is not None and value.type == "assignment_pattern" and self._is_key(node.child_by_field_name("key")):
                self.written_class(value.child_by_field_name("right"))
        elif node.type == "method_definition":
            if self._is_key(node.child_by_field_name("name")):
                self.unanalyzed(node.child_by_field_name("name"))
        elif node.type == "public_field_definition":
            if self._is_key(node.child_by_field_name("name")):
                self.written_class(node.child_by_field_name("value"))
        else:
            name, value = (node.child_by_field_name(f) for f in _DEFAULTS[node.type])
            if name is not None and is_class_key(self.src.text(name)):
                self.written_class(value)

    def _is_key(self, key: Any) -> bool:
        if key is None or key.type not in _KEYS:
            return False
        return is_class_key(self.src.inner(key)[0] if key.type == "string" else self.src.text(key))

    def _entry(self, entry: Any) -> None:
        if entry.type == "shorthand_property_identifier" and self._is_key(entry):
            self.written_class(entry)
        elif entry.type == "pair" and self._is_key(entry.child_by_field_name("key")):
            self.written_class(entry.child_by_field_name("value"))

    def written_class(self, value: Any) -> None:
        """The value of a class key; `classNames={{ root: '…' }}`: the values of an object are classes."""
        inner = unwrap(value)
        if inner is None:
            return
        if inner.type != "object":
            self._set_class(inner)
            return
        self.read_objects.add(inner.id)
        for entry in inner.named_children:
            if entry.type == "comment":
                continue
            given = entry.child_by_field_name("value") if entry.type == "pair" else (
                entry if entry.type == "shorthand_property_identifier" else None)
            if given is None:
                self.unanalyzed(entry)
            else:
                self._set_class(given)

    def _set_class(self, value: Any) -> None:
        self.rereads = True
        try:
            super()._set_class(value)
        finally:
            self.rereads = False

    def written_elsewhere(self, node: Any) -> bool:
        node = unwrap(node)
        if node is None:
            return False
        if node.type in ACCESS:
            owner = node.child_by_field_name("object")
            return is_class_key(property_name(node, self.src)) or (owner is not None
                                                                   and self.src.text(owner).startswith(_PROP_TYPES))
        function = node.child_by_field_name("function") if node.type == CALL else None
        if function is None or function.type != MEMBER or member_name(function, self.src) != _CLASS_GETTER:
            return False
        given = [a for a in node.child_by_field_name("arguments").named_children if a.type != "comment"]
        return len(given) == 1 and given[0].type == "string" and self.src.inner(given[0])[0] in _CLASS_NAMES

    def class_assignment(self, node: Any) -> None:
        target, value = unwrap(node.child_by_field_name("left")), node.child_by_field_name("right")
        if (target is None or value is None or target.type not in ACCESS or value.type in ASSIGNMENTS
                or not is_class_key(property_name(target, self.src))):
            return  # `a.className = b.className = 'x'`: read at the inner one
        self.written_class(value)

    def component_call(self, function: Any, arguments: Any) -> None:
        """`Card({ [KEY]: '…' })`: the key may be `className`."""
        if function.type != IDENTIFIER or not self.src.text(function)[:1].isupper() or arguments.type != "arguments":
            return
        for arg in arguments.named_children:
            held = unwrap(arg)
            if held is not None and held.type == IDENTIFIER:
                held = self.values.constant(held)
            for entry in held.named_children if held is not None and held.type == "object" else ():
                key = entry.child_by_field_name("key") if entry.type == "pair" else None
                if key is not None and key.type == _COMPUTED:
                    self.unanalyzed(arg)
                    break
