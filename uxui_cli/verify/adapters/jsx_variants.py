"""Variant configs given to a class-merge call: `cva(base, { variants })`, `cva({ base, … })`, `tv({ base, slots, … })`
(Story 6.4; FR-22; AD-11).

In `clsx({ 'p-4': on })` the keys are the classes; in a variants config the values are. An object argument is a config
when it is where `cva` or `tv` takes one, or when it has a config key (`base`, `variants`, `slots` …) whose value can
hold classes: `clsx({ base: isBase })` stays an object of conditions. Every string value of the config is a class at
any depth (`variants.size.sm`), except what only names a variant: `defaultVariants`, and in each item of
`compoundVariants`/`compoundSlots` every entry but `class`/`className`. What is not static is one
`unanalyzed-expression`.
"""
from __future__ import annotations

from typing import Any

from ...config import READ_CLASS_PROPS
from ..source_limits import check_code_depth
from .jsx_class import ClassReader

CVA_FUNCTION, TV_FUNCTION = "cva", "tv"
# Where each function takes its config; `tv`'s other argument holds options, no class.
_CONFIG_INDEX = {CVA_FUNCTION: 1, TV_FUNCTION: 0}
_DEFAULTS = "defaultVariants"
_COMPOUND = frozenset({"compoundVariants", "compoundSlots"})
_CONFIG_KEYS = frozenset({"base", "variants", "slots"}) | _COMPOUND
_CLASS_HOLDERS = frozenset({"object", "array", "string", "template_string"})
_SHORTHAND = "shorthand_property_identifier"


class VariantReader(ClassReader):
    """The class reader that also reads variants configs."""

    def object_entry(self, entry: Any) -> tuple[str | None, Any]:
        """(key as written, value node) of one entry of an object: a shorthand has no value; a spread, a method or a
        computed key gives (None, None)."""
        if entry.type == _SHORTHAND:
            return self.src.text(entry), None
        key = entry.child_by_field_name("key") if entry.type == "pair" else None
        if key is None or key.type not in ("property_identifier", "string"):
            return None, None
        name = self.src.inner(key)[0] if key.type == "string" else self.src.text(key)
        return name, entry.child_by_field_name("value")

    def merge_arg(self, name: str, index: int, node: Any, element_id: int | None) -> None:
        if name == TV_FUNCTION and index > _CONFIG_INDEX[name]:
            return
        if node.type == "object" and self._is_config(name, index, node):
            self._config(node, element_id)
        else:
            super().merge_arg(name, index, node, element_id)

    def _is_config(self, name: str, index: int, obj: Any) -> bool:
        if _CONFIG_INDEX.get(name) == index:
            return True
        for entry in obj.named_children:
            key, value = self.object_entry(entry)
            if key in _CONFIG_KEYS and (name in _CONFIG_INDEX or (value is not None and (
                    value.type in _CLASS_HOLDERS or self.merge_name(value) is not None))):
                return True
        return False

    def _config(self, obj: Any, element_id: int | None) -> None:
        for entry in obj.named_children:
            key, value = self.object_entry(entry)
            if entry.type == "comment" or key == _DEFAULTS:
                continue
            if key in _COMPOUND and value is not None and value.type == "array":
                for item in value.named_children:
                    self._compound(item, element_id)
            elif key in _COMPOUND:
                self.unanalyzed(entry)
            else:
                self._entry_value(entry, element_id)

    def _compound(self, item: Any, element_id: int | None) -> None:
        if item.type == "comment":
            return
        if item.type != "object":
            self.unanalyzed(item)
            return
        for entry in item.named_children:
            if entry.type == "spread_element" or self.object_entry(entry)[0] in READ_CLASS_PROPS:
                self._entry_value(entry, element_id)

    def _entry_value(self, entry: Any, element_id: int | None) -> None:
        """Classes of one entry's value, an object's values included (whatever its key: a computed one too)."""
        value = entry.child_by_field_name("value") if entry.type == "pair" else None
        if value is None:
            if entry.type != "comment":
                self.unanalyzed(entry)
        elif value.type == "object":
            self._nested += 1
            check_code_depth(self._nested)
            for inner in value.named_children:
                self._entry_value(inner, element_id)
            self._nested -= 1
        else:
            self._merge_arg(value, element_id)
