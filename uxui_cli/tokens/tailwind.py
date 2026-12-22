"""Tailwind outputs of `tokens export` (Story 6.8; FR-23): v3 preset and v4 `@theme` block. Pure.

Every semantic token gets one theme entry whose value is its CSS custom property (`var(--ds-semantic-…)`), so the
scoped `[data-brand][data-theme][data-density]` blocks of `tokens.css` keep switching values. The theme key comes
from `TAILWIND_ROLES` (token group and `$type`); a token no row covers goes under `FALLBACK_ROLE`, so both outputs
always hold the whole semantic set of the Runtime. The v3 preset is one object literal of string literals: Story 6.7
reads it statically, without running it.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass

from ..kernel import InvalidError
from .export_set import TokenSet


@dataclass(frozen=True)
class TailwindRole:
    """Where a semantic token goes: v3 `theme.extend` key, v4 theme variable namespace, path segment dropped."""

    v3_key: str
    v4_namespace: str
    # A sub-group the key leaves out (`font.family.body` -> `body` under `fontFamily`); None keeps every segment.
    strip: str | None = None


# (token group, `$type`) -> role. Groups and types are those of `tokens/semantic.json`. Tailwind v4 creates utilities only
# from the namespaces it knows: `duration-*` reads `--transition-duration-*`, not `--duration-*`.
TAILWIND_ROLES: dict[tuple[str, str], TailwindRole] = {
    ("color", "color"): TailwindRole("colors", "color"),
    ("space", "dimension"): TailwindRole("spacing", "spacing"),
    ("size", "dimension"): TailwindRole("spacing", "spacing"),
    ("radius", "dimension"): TailwindRole("borderRadius", "radius"),
    ("blur", "dimension"): TailwindRole("backdropBlur", "backdrop-blur"),
    ("border", "dimension"): TailwindRole("borderWidth", "border-width"),
    ("font", "dimension"): TailwindRole("fontSize", "text"),
    ("font", "fontFamily"): TailwindRole("fontFamily", "font", "family"),
    ("font", "fontWeight"): TailwindRole("fontWeight", "font-weight", "weight"),
    ("font", "number"): TailwindRole("lineHeight", "leading", "line-height"),
    ("layer", "number"): TailwindRole("zIndex", "z-index"),
    ("motion", "duration"): TailwindRole("transitionDuration", "transition-duration"),
    ("motion", "cubicBezier"): TailwindRole("transitionTimingFunction", "ease"),
    ("shadow", "shadow"): TailwindRole("boxShadow", "shadow"),
}
# v4 namespaces as releases before 4.0.0-alpha.8 wrote them: only to recognise their files and give them back.
_OLD_V4_NAMESPACES = {"transition-duration": "duration"}
# A token no row covers keeps its whole path as key under this custom theme key / namespace.
FALLBACK_ROLE = TailwindRole("uxui", "uxui")
JS_INDENT = "  "

V3_HEADER = (
    "/* Tailwind CSS v3 preset of the UXUI semantic tokens. Load the Framework CSS (vendor/rulebook/tokens/tokens.css)\n"
    " * in the app, then add this file to `presets` in tailwind.config.js. Values are the --ds-semantic-* variables. */\n"
)
V4_HEADER = (
    "/* Tailwind CSS v4 theme of the UXUI semantic tokens. Import it after `@import \"tailwindcss\";` and the Framework\n"
    " * CSS (vendor/rulebook/tokens/tokens.css). `inline` keeps the --ds-semantic-* variables live in every mode scope. */\n"
)


def _role_and_key(path: str, token_type: str) -> tuple[TailwindRole, str]:
    group, *rest = path.split(".")
    role = TAILWIND_ROLES.get((group, token_type))
    if role is None or not rest:
        return FALLBACK_ROLE, path.replace(".", "-")
    if role.strip is not None and rest[0] == role.strip and len(rest) > 1:
        rest = rest[1:]
    return role, "-".join(rest)


def theme_entries(tokens: TokenSet) -> list[tuple[TailwindRole, str, str]]:
    """(role, key, semantic path) for every semantic token, in path order; two tokens on one key are an error."""
    out: list[tuple[TailwindRole, str, str]] = []
    seen: dict[tuple[str, str], str] = {}
    for path in tokens.paths:
        role, key = _role_and_key(path, tokens.types[path])
        slot = (role.v3_key, key)
        if slot in seen:
            raise InvalidError(f"Tailwind export: semantic tokens {seen[slot]} and {path} map to {role.v3_key}.{key}")
        seen[slot] = path
        out.append((role, key, path))
    return out


def render_tailwind_v3(tokens: TokenSet, marker_line: str) -> str:
    """CommonJS preset: `module.exports = { theme: { extend: { <key>: { <name>: "var(--ds-…)" } } } }`."""
    groups: dict[str, list[tuple[str, str]]] = {}
    for role, key, path in theme_entries(tokens):
        groups.setdefault(role.v3_key, []).append((key, tokens.css_var(path)))
    i2, i3, i4 = JS_INDENT * 2, JS_INDENT * 3, JS_INDENT * 4
    lines = [marker_line, V3_HEADER.rstrip("\n"), "module.exports = {", f"{JS_INDENT}theme: {{", f"{i2}extend: {{"]
    for v3_key in sorted(groups):
        lines.append(f"{i3}{v3_key}: {{")
        lines += [f"{i4}{json.dumps(k)}: {json.dumps(v)}," for k, v in sorted(groups[v3_key])]
        lines.append(f"{i3}}},")
    lines += [f"{i2}}},", f"{JS_INDENT}}},", "};"]
    return "\n".join(lines) + "\n"


def render_tailwind_v4(tokens: TokenSet, marker_line: str) -> str:
    """`@theme inline { --<namespace>-<key>: var(--ds-…); }` with one theme variable per semantic token."""
    return _v4_theme(tokens, marker_line, {})


def render_old_tailwind_v4(tokens: TokenSet, marker_line: str) -> str:
    """`render_tailwind_v4` of the releases before 4.0.0-alpha.8."""
    return _v4_theme(tokens, marker_line, _OLD_V4_NAMESPACES)


def _v4_theme(tokens: TokenSet, marker_line: str, renamed: Mapping[str, str]) -> str:
    decls = sorted((f"--{renamed.get(role.v4_namespace, role.v4_namespace)}-{key}", tokens.css_var(path))
                   for role, key, path in theme_entries(tokens))
    body = "".join(f"{JS_INDENT}{name}: {value};\n" for name, value in decls)
    return marker_line + "\n" + V4_HEADER + "@theme inline {\n" + body + "}\n"
