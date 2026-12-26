"""Values the web platform wants written out (plan alpha.13, 2g; AD-11). Pure.

No design values: `sizes` and `media` of an `img`, `source`, `link` or `Image` (which file to load), and the `rootMargin`
and `scrollMargin` of an `IntersectionObserver`; none may hold a `var()`.

Colors a browser reads outside CSS: `<meta name="theme-color">`, `msapplication-TileColor`, `<link rel="mask-icon">`, the
`theme_color` and `background_color` of a web app manifest, `themeColor` of Next, `initial-value` of `@property`. Such a
hit is `platform`: no Issue when the color equals a token value of the App scope (`raw_literal_sweep`).
"""
from __future__ import annotations

from collections.abc import Collection, Mapping

LOADING_TAGS = frozenset({"img", "source", "link", "Image"})
LOADING_ATTRIBUTES = frozenset({"sizes", "media"})
ROOT_MARGIN, SCROLL_MARGIN = "rootMargin", "scrollMargin"
OBSERVER_KEYS = frozenset({"root", ROOT_MARGIN, "threshold"})
MANIFEST_COLORS = frozenset({"theme_color", "background_color", "themeColor"})
INITIAL_VALUE = "initial-value"
_META, _LINK = "meta", "link"
_META_COLORS = frozenset({"theme-color", "msapplication-tilecolor"})
_MASK_ICON = "mask-icon"


def loading_attribute(tag: str, name: str) -> bool:
    return name in LOADING_ATTRIBUTES and tag in LOADING_TAGS


def observer_key(name: str, beside: Collection[str]) -> bool:
    """`beside`: the keys of the same object or tag, `name` included."""
    return name == ROOT_MARGIN or (name == SCROLL_MARGIN and bool(OBSERVER_KEYS & set(beside)))


def platform_color(tag: str, name: str, attributes: Mapping[str, str]) -> bool:
    """The attribute `name` of `<tag>` is a color a browser reads outside CSS; `attributes`: the written-out ones."""
    if tag == _META:
        return name == "content" and attributes.get("name", "").strip().lower() in _META_COLORS
    return tag == _LINK and name == "color" and _MASK_ICON in attributes.get("rel", "").lower().split()
