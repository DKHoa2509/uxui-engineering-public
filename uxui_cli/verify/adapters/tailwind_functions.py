"""Tailwind's own CSS functions in a class or a theme value, read from the theme (Story 6.7; FR-23; AD-11). Pure.

`theme(colors.red.500)`, `theme('spacing[2.5]')`, `theme(colors.red.500 / 50%)`, v4 `--theme(--color-red-500)` and
`--spacing(4)` are replaced by the value the theme holds, so a default reached through a function stays raw
(`FND-001`), as the class that names it. A function the theme gives no value for, one with a fallback it would need,
and any other `--name(…)` make the whole value unresolved (`TAILWIND_CLASS_UNRESOLVED`), never accepted.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .tailwind_defaults import DEFAULT_KEY, V4
from .tailwind_theme import COLOR_KIND, LENGTH_KIND, V4_NAMESPACES, TailwindTheme, color_value, spacing_length

_ANY_FUNCTION = re.compile(r"(?<![\w-])(?:theme|--[a-zA-Z][\w-]*)\(")
# A call whose arguments hold no call: a nested one is replaced first, by the next pass.
_CALL = re.compile(r"(?<![\w-])(--)?(theme|spacing)\(([^()]*+)\)")
_SEGMENT = re.compile(r"\[([^\]]*)\]|([^.\[\]]+)")
_ALPHA = re.compile(r"(\d*\.?\d+)(%?)")
_SPACING = "spacing"
_PERCENT = 100
# A theme value may name another one. Passes and characters after which a value is given up as unresolved: far above any
# written by hand, and a value that names itself ends.
MAX_PASSES = 8
MAX_LENGTH = 4096


@dataclass
class _Expansion:
    theme: TailwindTheme
    kinds: set[str] = field(default_factory=set)
    failed: bool = False
    length: int = 0

    def call(self, match: re.Match[str]) -> str:
        dashed, name, argument = match.groups()
        found = None
        if name != _SPACING:
            found = self._theme_value(argument.split(",")[0].strip().strip("'\"").strip())
        elif dashed and self.theme.major >= V4:
            self.kinds.add(LENGTH_KIND)
            found = spacing_length(self.theme, argument.strip())
        self.length += len(found or "")
        self.failed = self.failed or found is None or self.length > MAX_LENGTH
        return "" if self.failed else found or ""

    def _theme_value(self, path: str) -> str | None:
        found = self._lookup(path)
        if found is not None or "/" not in path:
            return found
        path, _, modifier = path.rpartition("/")
        found, alpha = self._lookup(path.strip()), _ALPHA.fullmatch(modifier.strip())
        if found is None or alpha is None:
            return None
        percent = float(alpha.group(1)) * (1 if alpha.group(2) else _PERCENT)
        return f"color-mix(in oklab, {found} {percent:g}%, transparent)"

    def _lookup(self, path: str) -> str | None:
        key, names = _dashed_path(path) if path.startswith("--") else _dotted_path(path)
        self.kinds.add(COLOR_KIND if "color" in key.lower() or key in ("fill", "stroke") else LENGTH_KIND)
        scale = self.theme.scales.get(key, {})
        found = next((scale[name] for name in names if name in scale), None)
        if found is None and key == _SPACING:
            found = next(filter(None, (spacing_length(self.theme, name) for name in names)), None)
        return color_value(found, None) if found is not None else None


def _dashed_path(path: str) -> tuple[str, list[str]]:
    """(theme key, name) of a v4 custom property (`--color-red-500`)."""
    for namespace, key in V4_NAMESPACES.items():
        head = f"--{namespace}"
        if path == head:
            return key, [DEFAULT_KEY]
        if path.startswith(head + "-"):
            return key, [path[len(head) + 1:]]
    return path, []


def _dotted_path(path: str) -> tuple[str, list[str]]:
    """(theme key, the flat names it can have) of a config path (`colors.red.500`, `spacing.2.5`, `spacing[2.5]`)."""
    parts = [(inner or plain).strip("'\"") for inner, plain in _SEGMENT.findall(path)]
    if len(parts) < 2:
        return parts[0] if parts else "", []  # a whole scale is no value
    names = parts[1:-1] if parts[-1] == DEFAULT_KEY and len(parts) > 2 else parts[1:]
    return parts[0], ["-".join(names), ".".join(names)]


def expand(value: str, theme: TailwindTheme | None) -> tuple[str | None, frozenset[str]]:
    """(`value` with its Tailwind functions replaced, theme sections looked up); None when one is not resolved."""
    if _ANY_FUNCTION.search(value) is None:
        return value, frozenset()
    if theme is None:
        return None, frozenset()
    run = _Expansion(theme)
    for _ in range(MAX_PASSES):
        run.length = 0
        value = _CALL.sub(run.call, value)
        if run.failed:
            break
        if _ANY_FUNCTION.search(value) is None:
            return value, frozenset(run.kinds)
    return None, frozenset(run.kinds)
