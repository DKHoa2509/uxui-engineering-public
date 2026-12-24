"""`iconSet` of `design.config.json` (Rule FND-008; feedback on alpha.10, point 11): the released icon set of the product
(`name`, `version`, `license`) and `paths`, the folders its files or generated components are in. verify lists hand-drawn
`<svg><path>` outside those folders for review (`consistencySignals.handDrawnIcons`); the key hides no Issue.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .scopes import normalize_root

ICON_SET_KEY = "iconSet"


def icon_set_paths(cfg: Mapping[str, Any] | None) -> tuple[str, ...]:
    """The declared icon folders, as project-relative POSIX paths (none declared: empty)."""
    icon_set = cfg.get(ICON_SET_KEY) if isinstance(cfg, Mapping) else None
    paths = icon_set.get("paths") if isinstance(icon_set, Mapping) else None
    return tuple(normalize_root(p) for p in paths or () if isinstance(p, str))
