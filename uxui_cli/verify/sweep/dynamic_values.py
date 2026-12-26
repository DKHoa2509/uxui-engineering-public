"""Where a value a JS/TS file does not show may hide a raw one (plan alpha.13, 2e; AD-11). Pure.

A dynamic value counts where the same thing written there would be an Issue. A hex code or a length with a unit is found
where it is written, in whatever file; a color name and a bare number are not, so they count where they are used:

- an attribute: a color prop (`bg={c}`), a prop that takes a whole style object (`sx={x}`); a length prop does not
  (`gap={8}` is a step of a scale, `width={300}` a size);
- an object key: a color key, unless the value only copies a field of the same sort (`{ color: row.color }`, written at
  that field); a length key whose bare number is pixels (`{ fontSize: n }`), unless data has it as often as style
  (`AMBIGUOUS_STYLE_KEYS`): those, and a copied color, count in a style object only;
- text put together into CSS (`` `${n}px` ``, `'#' + hex`, `rgb(${r}, …)`): always.
"""
from __future__ import annotations

import re
from typing import Any

from ...config import (AMBIGUOUS_STYLE_KEYS, COLOR_PROP_NAMES, CSS_COLOR_PROPERTIES, CSS_LENGTH_PROPERTIES,
                       CSS_LENGTH_UNITS, CSS_COLOR_FUNCTIONS, STYLE_OBJECT_PROPS, STYLE_SYSTEM_SPACING_KEYS)
from ..adapters import REACT_UNITLESS, SourceText, css_property, operands, walk
from .js_values import DYNAMIC, is_choice, static_value, unwrap

SPACING_KEYS = frozenset(k for keys in STYLE_SYSTEM_SPACING_KEYS.values() for k in keys)
# A bare number of these is no length (`lineHeight: 1.5`), as the JSX/TSX Source adapter reads it.
UNITLESS_PROPERTIES = frozenset(css_property(key) for key in REACT_UNITLESS)
_AMBIGUOUS = frozenset(css_property(k) for k in AMBIGUOUS_STYLE_KEYS)
_PART = "\x00"  # stands for a dynamic part
_UNITS = "|".join(sorted(CSS_LENGTH_UNITS, key=len, reverse=True))
_FUNCTIONS = "|".join(sorted({*CSS_COLOR_FUNCTIONS, "calc", "clamp", "min", "max", "minmax", "var"}, key=len, reverse=True))
_ASSEMBLED = re.compile(rf"#\x00|\x00(?:{_UNITS})(?![\w-])|(?<![\w-])(?:{_FUNCTIONS})\([^)]*\x00", re.IGNORECASE)
# Code of one value longer than this is not searched for text put together: it counts.
MAX_VALUE_CHARS = 4000
_MEMBER = "member_expression"


def ambiguous_key(name: str) -> bool:
    return css_property(name) in _AMBIGUOUS


def color_name(name: str) -> bool:
    return name in COLOR_PROP_NAMES or css_property(name) in CSS_COLOR_PROPERTIES


def _skeleton(node: Any, src: SourceText) -> str:
    """The text of a template or `+` chain with each part that is not written out as `_PART`."""
    if node.type == "string":
        return src.inner(node)[0]
    if node.type == "template_string":
        return "".join(_PART if c.type == "template_substitution" else src.text(c) for c in node.named_children)
    if node.type == "binary_expression":
        parts = operands(node, lambda n: [n.child_by_field_name("left"), n.child_by_field_name("right")]
                         if n.type == "binary_expression" and src.text(n.child_by_field_name("operator")) == "+" else None)
        return "".join(_PART if p.type == "binary_expression" else _skeleton(p, src) for p in parts)
    return _PART


def assembled(value: Any, src: SourceText) -> bool:
    """CSS text is put together somewhere in the value."""
    if value.end_byte - value.start_byte > MAX_VALUE_CHARS:
        return True
    return any(_ASSEMBLED.search(_skeleton(n, src)) is not None for n in walk(value)
               if n.type in ("template_string", "binary_expression"))


def _copies_color(value: Any, src: SourceText) -> bool:
    """Every value it may have is a field called like a color (`row.color`), or written out."""
    def opened(node: Any) -> list[Any] | None:
        if node.type == "ternary_expression":
            return [node.child_by_field_name(f) for f in ("consequence", "alternative")]
        if is_choice(node, src):
            return [node.child_by_field_name(f) for f in ("left", "right")]
        inner = unwrap(node)
        return [inner] if inner is not None and inner is not node else None

    for part in operands(value, opened):
        named = part.child_by_field_name("property") if part.type == _MEMBER else None
        if static_value(part, src) == DYNAMIC and not (named is not None and color_name(src.text(named))) and (
                src.text(part) != "undefined"):
            return False
    return True


def attribute_counts(name: str, value: Any, src: SourceText) -> bool:
    return name in STYLE_OBJECT_PROPS or color_name(name) or assembled(value, src)


def key_counts(name: str, value: Any, src: SourceText, styled: bool) -> bool:
    """`styled`: the key is in a style object (`js_style_objects`)."""
    if name in STYLE_OBJECT_PROPS or assembled(value, src):
        return True
    if color_name(name):
        return styled or not _copies_color(value, src)
    prop = css_property(name)
    if prop not in CSS_LENGTH_PROPERTIES or prop in UNITLESS_PROPERTIES or name in SPACING_KEYS:
        return False
    return styled or not ambiguous_key(name)
