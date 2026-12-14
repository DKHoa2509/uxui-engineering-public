"""Token bridge fixtures of the contrast Stories (7.3a onwards): the «bảng shadcn» and «đủ vai trò» bridges.

- `SHADCN_TABLE`: the shadcn/ui variables of Story 7.3a AC 3 (19 variables, 15 roles of the contrast pairs).
- `full_role_mapping(pairs)`: that table plus the AC 2 entries (one variable for several roles, `--chart-1` …
  `--chart-4`, `--button-hover-bg`) and one variable per role still missing, named from the role path
  (`semantic.color.ai.accent` -> `--ai-accent`); the required roles are read from the pairs, never copied.
- `token_css(mapping, themes)`: a `tokenSources` file giving every color variable, per theme, the value the Framework gives
  the variable's first role in that theme (default brand and density), so every pair passes by construction.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from uxui_cli.tokens import ContrastPair, combinations, get_base, overlays, required_roles

ROOT = Path(__file__).resolve().parents[1]
TOKEN_DIR = ROOT / "tokens"
ROLE_PREFIX = "semantic.color."
TOKENS_CSS = "src/styles/tokens.css"
THEMES = {"light": ":root", "dark": ".dark"}
# Framework modes whose values the fixture copies (brand / theme / density of `tokens.combinations`).
FRAMEWORK_BRAND, FRAMEWORK_DENSITY = "default", "comfortable"
CHANNEL_MAX = 255
HEX_WIDTH = 2

SHADCN_TABLE: dict[str, str] = {
    "--background": "semantic.color.bg.page", "--card": "semantic.color.bg.surface",
    "--popover": "semantic.color.bg.elevated", "--muted": "semantic.color.bg.subtle",
    "--foreground": "semantic.color.text.primary", "--card-foreground": "semantic.color.text.primary",
    "--popover-foreground": "semantic.color.text.primary", "--accent-foreground": "semantic.color.text.primary",
    "--muted-foreground": "semantic.color.text.muted", "--primary": "semantic.color.action.primary.bg",
    "--primary-foreground": "semantic.color.action.primary.fg", "--secondary": "semantic.color.action.secondary.bg",
    "--secondary-foreground": "semantic.color.action.secondary.fg", "--destructive": "semantic.color.action.danger.bg",
    "--destructive-foreground": "semantic.color.action.danger.fg", "--input": "semantic.color.border.control",
    "--ring": "semantic.color.focus.ring", "--border": "semantic.color.border.divider",
    "--accent": "semantic.color.bg.hover",
}
FULL_ROLE_EXTRAS: dict[str, Any] = {
    "--ring": ["semantic.color.focus.ring", "semantic.color.focus-outer"],
    # AC 2 lists `--success` -> [status.success.bg, status.success.border]; one value for both fails the pair
    # border-on-bg (1:1 < 3:1), so the border has its own variable and the multi-role examples are `--ring` and
    # `--muted-foreground`.
    "--success": "semantic.color.status.success.bg", "--success-border": "semantic.color.status.success.border",
    "--success-foreground": "semantic.color.status.success.fg",
    "--chart-1": "semantic.color.chart.one", "--chart-2": "semantic.color.chart.two",
    "--chart-3": "semantic.color.chart.three", "--chart-4": "semantic.color.chart.four",
    "--button-hover-bg": "semantic.color.action.primary.hover",
    "--muted-foreground": ["semantic.color.text.muted", "semantic.color.text.secondary"],
}


def _roles(value: Any) -> list[str]:
    return [value] if isinstance(value, str) else list(value)


def full_role_mapping(pairs: Sequence[ContrastPair]) -> dict[str, Any]:
    """The «đủ vai trò» mapping: every role of `pairs` has at least one variable."""
    mapping: dict[str, Any] = {**SHADCN_TABLE, **FULL_ROLE_EXTRAS}
    mapped = {r for v in mapping.values() for r in _roles(v)}
    for role in sorted(required_roles(pairs) - mapped):
        mapping["--" + role.removeprefix(ROLE_PREFIX).replace(".", "-")] = role
    return mapping


def framework_values(theme: str) -> dict[str, dict[str, Any]]:
    """Role -> resolved Framework color of `theme` (default brand and density)."""
    base = get_base(TOKEN_DIR)[1]
    wanted = f"{FRAMEWORK_BRAND}/{theme}/{FRAMEWORK_DENSITY}"
    return next(res for mode, _, res in combinations(base, overlays(TOKEN_DIR, base)) if mode == wanted)


def css_color(value: Mapping[str, Any]) -> str:
    rgb = "".join(f"{round(c * CHANNEL_MAX):0{HEX_WIDTH}x}" for c in value["components"])
    alpha = value.get("alpha", 1)
    return f"#{rgb}" if alpha == 1 else f"#{rgb}{round(alpha * CHANNEL_MAX):0{HEX_WIDTH}x}"


def token_css(mapping: Mapping[str, Any], themes: Mapping[str, str] = THEMES,
              overrides: Mapping[str, Mapping[str, str]] | None = None) -> str:
    """`tokenSources` CSS: one block per theme selector; `overrides`: theme -> variable -> value written instead."""
    blocks = []
    for theme, selector in themes.items():
        values = framework_values(theme)
        lines = [f"  {name}: {(overrides or {}).get(theme, {}).get(name) or css_color(values[_roles(v)[0]])};"
                 for name, v in mapping.items() if "components" in values[_roles(v)[0]]]  # color roles only
        blocks.append(selector + " {\n" + "\n".join(lines) + "\n}\n")
    return "\n".join(blocks)
