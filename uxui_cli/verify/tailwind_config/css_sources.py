"""Tailwind in the CSS of an App scope (Story 6.7; FR-23; AD-11): `@import "tailwindcss"`, `@config`, `@theme`.

Read with `tinycss2` at the top level of each CSS file: `@import "tailwindcss"` (v4; `prefix(tw)` gives the v4 prefix),
`@config "<path>"` (a config candidate, relative to the CSS file; a target that is not a string is unresolved), and
each `@theme` block's custom properties in order (`--color-primary: …`, a namespace reset `--color-*: initial`).
"""
from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field

import tinycss2
from tinycss2.ast import AtRule, FunctionBlock, Node, StringToken, URLToken, WhitespaceToken, Comment

TAILWIND_PACKAGE = "tailwindcss"
CONFIG_AT, THEME_AT, IMPORT_AT = "config", "theme", "import"
PREFIX_FUNCTION = "prefix"
CONFIG_KEY_PATH = "@config"
NOT_STATIC_REASON = "@config target is not a static string"
# `--name: value` (or the namespace reset `--color-*: initial`) inside a `@theme` block.
_THEME_DECLARATION = re.compile(r"(--[A-Za-z0-9_-]*\*?)\s*:\s*([^;{}]+)")


@dataclass
class CssTailwind:
    file: str
    imports_tailwind: bool = False
    prefix: str = ""
    config_refs: list[str] = field(default_factory=list)  # project-relative candidate paths
    unread_configs: int = 0  # `@config` targets that are not a static string
    theme: list[tuple[str, str]] = field(default_factory=list)

    @property
    def is_v4(self) -> bool:
        return self.imports_tailwind or bool(self.theme)


def _tokens(prelude: list[Node]) -> list[Node]:
    return [t for t in prelude if not isinstance(t, (WhitespaceToken, Comment))]


def _read_import(out: CssTailwind, tokens: list[Node]) -> None:
    first = tokens[0] if tokens else None
    if isinstance(first, (StringToken, URLToken)) and first.value.split("/")[0] == TAILWIND_PACKAGE:
        out.imports_tailwind = True
        for token in tokens[1:]:
            if isinstance(token, FunctionBlock) and token.lower_name == PREFIX_FUNCTION:
                out.prefix = tinycss2.serialize(token.arguments).strip()


def css_tailwind(text: str, file: str) -> CssTailwind:
    """What the CSS file `file` (project-relative) declares for Tailwind."""
    out = CssTailwind(file)
    for rule in tinycss2.parse_stylesheet(text, skip_comments=True, skip_whitespace=True):
        if not isinstance(rule, AtRule):
            continue
        tokens = _tokens(rule.prelude)
        if rule.lower_at_keyword == IMPORT_AT:
            _read_import(out, tokens)
        elif rule.lower_at_keyword == CONFIG_AT:
            target = tokens[0] if len(tokens) == 1 else None
            if isinstance(target, StringToken):
                out.config_refs.append(posixpath.normpath(posixpath.join(posixpath.dirname(file), target.value)))
            else:
                out.unread_configs += 1
        elif rule.lower_at_keyword == THEME_AT and rule.content is not None:
            content = tinycss2.serialize(rule.content)
            out.theme.extend((m.group(1), m.group(2).strip()) for m in _THEME_DECLARATION.finditer(content))
    return out
