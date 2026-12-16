"""Framework color roles per mode for the per-use contrast Checks (Story 7.3b; FR-57; AD-14).

`framework_colors(token_dir, *, brands=None, preset=None)`: theme (or `brand/theme` when multiple brands are declared)
-> `--ds-*` CSS name -> (semantic role path, sRGB color) of every `semantic.color.*` role and every `component.*` color
alias, resolved under the declared brands (default: `sources.AXIS_DEFAULTS`) and default density. Component color
tokens resolve to their underlying `semantic.color.*` role so contrast thresholds match `contrast-pairs.json`.
Reads the Framework token directory only, never a Consumer file.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

from .color_value import Rgba
from .model import REF, css_name
from .sources import AXIS_DEFAULTS, Flat, combinations, get_base, overlays

COLOR_ROLE_PREFIX = "semantic.color."
COMPONENT_PREFIX = "component."
RGB_CHANNELS = 3
_DEFAULTS = dict(AXIS_DEFAULTS)


def _rgba(value: Mapping[str, Any]) -> Rgba | None:
    parts = value.get("components") if isinstance(value, Mapping) else None
    if not isinstance(parts, list) or len(parts) != RGB_CHANNELS:
        return None
    return Rgba(*(float(c) for c in parts), float(value.get("alpha", 1)))


def _semantic_role(path: str, flat: Flat) -> str:
    """Resolve a component color alias to its underlying `semantic.color.*` role when present."""
    cur = path
    seen: set[str] = set()
    while cur not in seen and cur in flat:
        if cur.startswith(COLOR_ROLE_PREFIX):
            return cur
        seen.add(cur)
        val = flat[cur].get("$value")
        m = REF.fullmatch(val) if isinstance(val, str) else None
        if not m:
            break
        cur = m.group(1)
    return path


def framework_colors(
    token_dir: Path,
    *,
    brands: Collection[str] | None = None,
    preset: str | None = None,
) -> dict[str, dict[str, tuple[str, Rgba]]]:
    """Theme (or `brand/theme` when multiple brands) -> `--ds-*` name -> (role, color) of Framework color roles."""
    if preset and preset != "default":
        from .presets import preset_base_and_overlays  # local import avoids circular dependency
        base, ov = preset_base_and_overlays(token_dir, preset)
    else:
        base = get_base(token_dir)[1]
        ov = overlays(token_dir, base)
    declared = [b for b in (brands or ()) if b in ov["brand"]]
    selected_brands = tuple(dict.fromkeys(declared)) if declared else (_DEFAULTS["brand"],)
    multi_brand = len(selected_brands) > 1
    out: dict[str, dict[str, tuple[str, Rgba]]] = {}
    for mode, flat, resolved in combinations(base, ov):
        brand, theme, density = mode.split("/")
        if brand not in selected_brands or density != _DEFAULTS["density"]:
            continue
        colors: dict[str, tuple[str, Rgba]] = {}
        for path, value in resolved.items():
            node = flat.get(path)
            if node is None or node.get("$type") != "color":
                continue
            if not (path.startswith(COLOR_ROLE_PREFIX) or path.startswith(COMPONENT_PREFIX)):
                continue
            color = _rgba(value)
            if color is not None:
                colors[css_name(path)] = (_semantic_role(path, flat), color)
        key = f"{brand}/{theme}" if multi_brand else theme
        out[key] = colors
    return out
