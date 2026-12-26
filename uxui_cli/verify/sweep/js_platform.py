"""The places of a JS/TS file whose value the web platform wants written out (`platform_values.py`; plan alpha.13, 2g)."""
from __future__ import annotations

from typing import Any

from ..adapters import SourceText
from .js_values import attr_name, key_name
from .platform_values import (LOADING_ATTRIBUTES, MANIFEST_COLORS, ROOT_MARGIN, SCROLL_MARGIN, loading_attribute,
                              observer_key, platform_color)

_HOLDERS = {"key": "pair", "attr": "jsx_attribute"}
_ATTRIBUTES = LOADING_ATTRIBUTES | {ROOT_MARGIN, SCROLL_MARGIN, "content", "color"}
_KEYS = MANIFEST_COLORS | {ROOT_MARGIN, SCROLL_MARGIN}
_THEME_COLOR, _COLOR = "themeColor", "color"
# From the text of `themeColor: [{ media: '…', color: '#…' }]` up to that key: pair, object, array, pair and a wrapper.
_THEME_COLOR_LEVELS = 6


class PlatformPlaces:
    def __init__(self, src: SourceText) -> None:
        self._src = src
        self._next = _THEME_COLOR.encode() in src.bytes

    def wants(self, value: Any, name: str, kind: str | None) -> bool | None:
        """True: a color the platform wants written out; None: no design value at all; False: any other place."""
        if kind == "key" and name == _COLOR:
            return self._next and self._in_theme_color(value)
        if kind not in _HOLDERS or name not in (_KEYS if kind == "key" else _ATTRIBUTES):
            return False
        holder = value.parent
        while holder is not None and holder.type != _HOLDERS[kind]:
            holder = holder.parent
        around = holder.parent if holder is not None else None
        if around is None:
            return False
        if kind == "key":
            beside = [key_name(p, self._src) or "" for p in around.named_children if p.type == "pair"]
            return None if observer_key(name, beside) else name in MANIFEST_COLORS
        attributes = [a for a in around.named_children if a.type == "jsx_attribute"]
        tag = self._src.text(around.child_by_field_name("name"))
        if loading_attribute(tag, name) or observer_key(name, [attr_name(a, self._src) for a in attributes]):
            return None
        written = {attr_name(a, self._src): self._src.inner(a.named_children[1])[0] for a in attributes
                   if len(a.named_children) > 1 and a.named_children[1].type == "string"}
        return platform_color(tag, name, written)

    def _in_theme_color(self, node: Any) -> bool:
        for _ in range(_THEME_COLOR_LEVELS):
            node = node.parent
            if node is None:
                return False
            if node.type == "pair" and key_name(node, self._src) == _THEME_COLOR:
                return True
        return False
