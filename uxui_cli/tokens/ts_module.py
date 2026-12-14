"""TypeScript module of `tokens export --format ts` (Story 6.8; FR-23). Pure.

Typed constants for code that cannot read CSS custom properties (email templates, canvas): `TOKEN_CSS_VARS` (the
`var(--ds-semantic-…)` of each token, for inline styles), `SEMANTIC_TOKENS` (resolved values of the default mode),
`TOKEN_MODE_VALUES` (per mode, the values that differ from the default) and `tokenValue(token, mode)`. This is the
fix for a colour literal in TS code: import the constant, never write the literal.
"""
from __future__ import annotations

import json

from .export_set import TokenSet

TS_INDENT = "  "
TS_HEADER = (
    "/* Semantic tokens of the pinned UXUI Runtime, for code that cannot use the --ds-semantic-* CSS variables\n"
    " * (email templates, canvas). Import these constants instead of writing colour or length literals. */\n"
)


def _object(entries: list[tuple[str, str]], depth: int) -> list[str]:
    pad = TS_INDENT * depth
    return [f"{pad}{json.dumps(k)}: {json.dumps(v)}," for k, v in entries]


def render_ts(tokens: TokenSet, marker_line: str) -> str:
    """The module text: typed constants and `tokenValue`, keys in path order, modes in key order."""
    default = tokens.modes[tokens.default_mode]
    lines = [marker_line, TS_HEADER.rstrip("\n")]
    lines.append("export type TokenMode =")
    lines += [f"{TS_INDENT}| {json.dumps(mode)}" for mode in tokens.modes]
    lines[-1] += ";"
    lines.append(f"export const DEFAULT_TOKEN_MODE: TokenMode = {json.dumps(tokens.default_mode)};")
    lines.append("export const TOKEN_CSS_VARS = {")
    lines += _object([(p, tokens.css_var(p)) for p in tokens.paths], 1)
    lines.append("} as const;")
    lines.append("export type SemanticToken = keyof typeof TOKEN_CSS_VARS;")
    lines.append("export const SEMANTIC_TOKENS: Readonly<Record<SemanticToken, string>> = {")
    lines += _object([(p, default[p]) for p in tokens.paths], 1)
    lines.append("};")
    lines.append("export const TOKEN_MODE_VALUES: Readonly<Record<TokenMode, Readonly<Partial<Record<SemanticToken, string>>>>> = {")
    for mode, values in tokens.modes.items():
        diff = [(p, values[p]) for p in tokens.paths if values[p] != default[p]]
        if not diff:
            lines.append(f"{TS_INDENT}{json.dumps(mode)}: {{}},")
            continue
        lines.append(f"{TS_INDENT}{json.dumps(mode)}: {{")
        lines += _object(diff, 2)
        lines.append(f"{TS_INDENT}}},")
    lines.append("};")
    lines.append("export function tokenValue(token: SemanticToken, mode: TokenMode = DEFAULT_TOKEN_MODE): string {")
    lines.append(f"{TS_INDENT}return TOKEN_MODE_VALUES[mode][token] ?? SEMANTIC_TOKENS[token];")
    lines.append("}")
    return "\n".join(lines) + "\n"
