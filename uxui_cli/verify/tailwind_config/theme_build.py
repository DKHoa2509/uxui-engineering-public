"""A theme from configs read statically (Story 6.7; FR-23; AD-11): v3 merge rules, v4 `@theme`, unread parts.

v3 (`tailwind.config.*` and its `presets`, flattened lowest first: each preset's own presets, the preset, then the
config): a `theme.<key>` replaces the default of that key (the highest layer declaring it wins), then every layer's
`theme.extend.<key>` is merged over it, lowest first. v4 (`@theme` custom properties): the defaults of v4, a namespace
reset (`--color-*: initial`, `--*: initial`) clears them, `--color-<name>` -> `colors`, `--text-*`, `--radius-*`,
`--tracking-*`, `--leading-*`, `--container-*`, `--shadow-*`, `--spacing-*` (named spacing), and `--spacing` (the base
of numeric spacing).

Every value the reader could not give (`Unread`) is an `UnresolvedPart`: file, key path by section (`theme.colors`,
`theme.extend.colors`, `theme.spacing`, `presets`, `plugins` ...) and reason; `kinds` are the theme sections the
Checks depend on (`color`, `length`): the `css-design-values` Check is then `NOT_RUN` (`TAILWIND_CONFIG_UNRESOLVED`)
on a file using a class looked up in that section. A plugin is only listed (no kind): a utility it adds stays
unresolved where a file uses it (`TAILWIND_CLASS_UNRESOLVED`).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..adapters.tailwind_defaults import DEFAULT_KEY, V4, V4_SPACING_BASE, default_scales
from ..adapters.tailwind_theme import COLOR_KIND, LENGTH_KIND, SCREENS, V4_NAMESPACES, TailwindTheme
from .budget import Budget
from .js_values import SPREAD_KEY, Unread

BOTH_KINDS = frozenset({COLOR_KIND, LENGTH_KIND})
THEME, EXTEND, PRESETS, PLUGINS, PREFIX, IMPORTANT = "theme", "extend", "presets", "plugins", "prefix", "important"
PLUGIN_REASON = "plugin not read statically; a utility it adds is unresolved where used"
NOT_OBJECT_REASON = "config is not a static object"
# Unread parts listed per run: a config sharing one unread value along many paths must not flood the Envelope.
MAX_UNRESOLVED_PARTS = 200
CAPPED_REASON = f"more parts not read statically (list capped at {MAX_UNRESOLVED_PARTS})"
COLOR_THEME_KEYS = frozenset({
    "colors", "backgroundColor", "textColor", "borderColor", "ringColor", "ringOffsetColor", "divideColor",
    "outlineColor", "fill", "stroke", "accentColor", "caretColor", "placeholderColor", "textDecorationColor",
    "boxShadowColor", "gradientColorStops", "boxShadow"})
LENGTH_THEME_KEYS = frozenset({
    "spacing", "padding", "margin", "gap", "width", "height", "size", "minWidth", "minHeight", "maxWidth",
    "maxHeight", "inset", "space", "translate", "scrollMargin", "scrollPadding", "flexBasis", "textIndent",
    "borderSpacing", "borderRadius", "fontSize", "lineHeight", "letterSpacing", "borderWidth", "divideWidth",
    "outlineWidth", "outlineOffset", "ringWidth", "ringOffsetWidth", "strokeWidth", "textDecorationThickness",
    "textUnderlineOffset", "boxShadow"})
# Keys whose unread value leaves the whole theme unknown.
_WHOLE_THEME_KEYS = frozenset({"", THEME, PRESETS, PREFIX})
V4_RESET = "initial"
V4_SPACING = "--spacing"
_ALL_NAMESPACES = "--*"


@dataclass(frozen=True)
class UnresolvedPart:
    file: str
    key_path: str
    reason: str
    kinds: frozenset[str] = BOTH_KINDS

    def as_json(self) -> dict[str, str]:
        return {"file": self.file, "keyPath": self.key_path, "reason": self.reason}


def part_kinds(key_path: str) -> frozenset[str]:
    """Theme sections an unread value at `key_path` hides."""
    parts = key_path.split(".")
    if parts[0] in _WHOLE_THEME_KEYS:
        if parts[0] != THEME or len(parts) == 1 or parts[1:] == [EXTEND]:
            return BOTH_KINDS
        key = parts[2] if parts[1] == EXTEND else parts[1]
        return frozenset({COLOR_KIND} if key in COLOR_THEME_KEYS else set()) | frozenset(
            {LENGTH_KIND} if key in LENGTH_THEME_KEYS else set())
    return frozenset()


def collect_unread(value: Any, path: str, out: list[UnresolvedPart], budget: Budget) -> None:
    """Unread parts of `value` under `path` into `out`; each key path built is charged (`budget.BudgetExceeded`)."""
    budget.spend_or_raise(len(path) + 1)
    if len(out) >= MAX_UNRESOLVED_PARTS:
        if out[-1].reason != CAPPED_REASON:
            out.append(UnresolvedPart(out[-1].file, "", CAPPED_REASON))  # both sections: never fewer NOT_RUN
        return
    if isinstance(value, Unread):
        out.append(UnresolvedPart(value.file, path, value.reason, part_kinds(path)))
    elif isinstance(value, Mapping):
        for key, item in value.items():
            if key == SPREAD_KEY:
                for spread in item:
                    collect_unread(spread, path, out, budget)
            else:
                collect_unread(item, f"{path}.{key}" if path else key, out, budget)
    elif isinstance(value, list):
        for item in value:
            collect_unread(item, path, out, budget)


def config_layers(config: Any, file: str, out: list[UnresolvedPart],
                  budget: Budget | None = None) -> list[Mapping[str, Any]]:
    """The layers of a config, lowest first (presets before the config), recording its unread parts in `out`."""
    budget = budget if budget is not None else Budget()
    if isinstance(config, Unread):
        out.append(UnresolvedPart(config.file, "", config.reason))
        return []
    if not isinstance(config, Mapping):
        out.append(UnresolvedPart(file, "", NOT_OBJECT_REASON))
        return []
    layers: list[Mapping[str, Any]] = []
    presets = config.get(PRESETS, [])
    for preset in presets if isinstance(presets, list) else [presets]:
        if isinstance(preset, Mapping):
            layers.extend(config_layers(preset, file, out, budget))
        else:
            collect_unread(preset if isinstance(preset, Unread) else Unread(file, NOT_OBJECT_REASON), PRESETS, out,
                           budget)
    for key in (THEME, PREFIX, SPREAD_KEY):
        if key in config:
            collect_unread({key: config[key]} if key != SPREAD_KEY else {SPREAD_KEY: config[key]}, "", out, budget)
    plugins = config.get(PLUGINS, [])
    for plugin in plugins if isinstance(plugins, list) else [plugins]:
        detail = (plugin.text or plugin.reason) if isinstance(plugin, Unread) else type(plugin).__name__
        out.append(UnresolvedPart(file, PLUGINS, f"{PLUGIN_REASON} ({detail})", frozenset()))
    layers.append(config)
    return layers


def flatten(value: Any, budget: Budget, prefix: str = "") -> dict[str, str]:
    """Flat names of a theme scale: nested keys joined by `-`, a nested `DEFAULT` names its parent; a list (fontSize
    `['0.875rem', {...}]`) gives its first item; unread values are left out (recorded as parts). Each name built is
    charged (`budget.BudgetExceeded`)."""
    out: dict[str, str] = {}
    if not isinstance(value, Mapping):
        return out
    for key, item in value.items():
        if key == SPREAD_KEY:
            continue
        name = (prefix if key == DEFAULT_KEY else f"{prefix}-{key}") if prefix else key
        budget.spend_or_raise(len(name) + 1)
        if isinstance(item, Mapping):
            out.update(flatten(item, budget, name))
        elif isinstance(item, list) and item and isinstance(item[0], str):
            out[name] = item[0]
        elif isinstance(item, str):
            out[name] = item
    return out


def _all_strings(scale: Any) -> bool:
    return isinstance(scale, Mapping) and SPREAD_KEY not in scale and all(isinstance(v, str) for v in scale.values())


def _theme_of(layer: Mapping[str, Any]) -> Mapping[str, Any]:
    theme = layer.get(THEME)
    return theme if isinstance(theme, Mapping) else {}


def build_theme(layers: Sequence[Mapping[str, Any]], major: int, source: str,
                budget: Budget | None = None) -> TailwindTheme:
    """The v3-rules theme of a config's layers over the defaults of `major` (`budget.BudgetExceeded` past budget)."""
    budget = budget if budget is not None else Budget()
    scales: dict[str, dict[str, str]] = {k: dict(v) for k, v in default_scales(major).items()}
    for layer in layers:  # lowest first: a higher layer's key replaces a lower one's
        for key, value in _theme_of(layer).items():
            if key not in (EXTEND, SPREAD_KEY) and not isinstance(value, Unread):
                scales[key] = flatten(value, budget)
    for layer in layers:
        extend = _theme_of(layer).get(EXTEND)
        for key, value in (extend.items() if isinstance(extend, Mapping) else ()):
            if key != SPREAD_KEY:
                scales[key] = {**scales.get(key, {}), **flatten(value, budget)}
    written = [part[SCREENS] for layer in layers for part in (_theme_of(layer), _theme_of(layer).get(EXTEND))
               if isinstance(part, Mapping) and SCREENS in part]
    if not all(_all_strings(value) for value in written):
        scales[SCREENS] = {}  # an unread section of no Check's kind: its defaults must not stand in for it
    prefix = next((p for p in (layer.get(PREFIX) for layer in reversed(layers)) if isinstance(p, str)), "")
    important = next((i for i in (layer.get(IMPORTANT) for layer in reversed(layers)) if i is not None), False)
    return TailwindTheme(scales, major, prefix, V4_SPACING_BASE if major >= V4 else None, source,
                         bool(important))


def css_theme(declarations: Sequence[tuple[str, str]], prefix: str, source: str) -> TailwindTheme:
    """The v4 theme of the `@theme` custom properties of an App scope (in file order)."""
    scales: dict[str, dict[str, str]] = {k: dict(v) for k, v in default_scales(V4).items()}
    base: str | None = V4_SPACING_BASE
    for name, value in declarations:
        if name == _ALL_NAMESPACES and value == V4_RESET:
            scales, base = {k: {} for k in scales}, None
        elif name == V4_SPACING:
            base = None if value == V4_RESET else value
        else:
            _v4_entry(scales, name, value)
    return TailwindTheme(scales, V4, prefix, base, source)


def _v4_entry(scales: dict[str, dict[str, str]], name: str, value: str) -> None:
    for namespace, key in V4_NAMESPACES.items():
        head = f"--{namespace}"
        if name == head:
            scales[key][DEFAULT_KEY] = value
        elif name == head + "-*" and value == V4_RESET:
            scales[key] = {}
        elif name.startswith(head + "-") and "--" not in name[len(head) + 1:]:
            scales[key][name[len(head) + 1:]] = value

