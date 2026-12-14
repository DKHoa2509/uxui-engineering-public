"""Framework color roles per theme for the per-use contrast Checks (Story 7.3b; FR-57; AD-14).

`framework_colors(token_dir)`: theme -> `--ds-*` CSS name -> (role path, sRGB color) of every `semantic.color.*` role,
resolved under the default brand and density (`sources.AXIS_DEFAULTS`); a Consumer repo using only `--ds-*` tokens
gets the Framework's own values. Reads the Framework token directory only, never a Consumer file.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .color_value import Rgba
from .model import css_name
from .sources import AXIS_DEFAULTS, combinations, get_base, overlays

COLOR_ROLE_PREFIX = "semantic.color."
RGB_CHANNELS = 3
_DEFAULTS = dict(AXIS_DEFAULTS)


def _rgba(value: Mapping[str, Any]) -> Rgba | None:
    parts = value.get("components") if isinstance(value, Mapping) else None
    if not isinstance(parts, list) or len(parts) != RGB_CHANNELS:
        return None
    return Rgba(*(float(c) for c in parts), float(value.get("alpha", 1)))


def framework_colors(token_dir: Path) -> dict[str, dict[str, tuple[str, Rgba]]]:
    """Theme -> `--ds-*` name -> (role, color) of the Framework color roles (module text)."""
    base = get_base(token_dir)[1]
    out: dict[str, dict[str, tuple[str, Rgba]]] = {}
    for mode, _flat, resolved in combinations(base, overlays(token_dir, base)):
        brand, theme, density = mode.split("/")
        if (brand, density) != (_DEFAULTS["brand"], _DEFAULTS["density"]):
            continue
        colors = {}
        for path, value in resolved.items():
            color = _rgba(value) if path.startswith(COLOR_ROLE_PREFIX) else None
            if color is not None:
                colors[css_name(path)] = (path, color)
        out[theme] = colors
    return out
