"""At-rules of the CSS adapter (Story 6.6; FR-23, audit TR-05; AD-10, AD-11): which ones it reads, and how.

alpha.1's set (`@media`, `@supports`, `@container`, `@layer`, `@keyframes`, `@font-face`, `@page`,
`@starting-style`) plus the Tailwind v3/v4 and modern CSS at-rules below. Each read at-rule is an `at_rule` fact with
`supported` true and the facts of its block. An at-rule read here but written wrongly (`@import` of a remote file, `@apply`
with a block) stays `supported` false and keeps the alpha.1 Issue. One with a name nobody here knows (`@value` of CSS
Modules, a PostCSS plugin's) is `supported` false too, but only an `unanalyzed-expression` (`known_at_rule`): the file is
partly checked, never silently accepted.

- `@import` with a local target (a path or a package name, `"tailwindcss"`): read, no block. The imported file is a
  file of its own (checked when it is File UI), a package is not authored UI. A target with a scheme or `//`
  (`https:`, `data:` ...) or none is not read: the alpha.1 Issue.
- `@tailwind base;` (v3): read, no block, no value.
- `@theme` (v4): its block is a declaration list; each `--name: value` is a `custom_property` fact checked like any
  local custom property (a literal theme value is raw, PRD §FR-23). A namespace reset `--color-*: initial` is read
  as the custom property `--color-*`, not a parse error.
- `@utility`, `@property`: declaration blocks; `@scope`: a rule block. Audit 2026-12-22 item 29: `@counter-style`,
  `@view-transition`, `@position-try` and the margin boxes of `@page` (`@top-center` ..., only directly in it) are
  declaration blocks too; `@charset` and `@namespace` are statements.
- `@plugin`, `@font-palette-values`, `@color-profile`: declaration blocks, checked like any other; `@variant`,
  `@custom-variant`, `@screen` (Tailwind v3): rule blocks. `@source`, `@reference`, `@slot`, `@custom-selector` hold no
  value, `@font-feature-values` only feature numbers. `@source inline(…)` makes classes from a text not read here: counted.
- `@custom-media --x (…)`: its widths are checked where it is declared; `@media (--x)` is counted, until the scan finds the
  declaration in a `.css` file of the App scope (`project_css.py`).
- `@apply` (no block): each class is a `class_token` fact resolved like a `className` class (`tailwind.py`); a
  color or length class the resolver cannot give is an `unresolved-class` diagnostic (`TAILWIND_CLASS_UNRESOLVED`).
- A Tailwind CSS function in a declaration value (`theme()`, `--theme()`, `--spacing()`, `--alpha()`, `--value()`,
  `--modifier()`) takes its value from a theme this adapter does not read: an `unanalyzed-expression` diagnostic
  (the file is only partly checked, `CLASS_EXPRESSION_UNANALYZED`), never accepted as checked.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from typing import Any

from tinycss2.ast import IdentToken

from ..facts import CLASS_TOKEN, UNANALYZED_EXPRESSION, UNRESOLVED_CLASS, ClassTokenFact, CssValueToken, Diagnostic
from ..snippet import snippet_text
from .tailwind import UNRESOLVED_MESSAGE, resolve_class

ALPHA1_AT = {"media", "supports", "container", "layer", "keyframes", "-webkit-keyframes", "font-face", "page",
             "starting-style"}
# Story 6.6: Tailwind v3/v4 and modern CSS at-rules the adapter reads.
MODERN_AT = {"import", "tailwind", "theme", "utility", "apply", "property", "scope",
             "config",  # Story 6.7: `@config "./tailwind.config.js";` names a config candidate
             "charset", "namespace", "view-transition", "counter-style", "position-try",
             "plugin", "source", "reference", "custom-variant", "variant", "slot", "screen",  # Tailwind v4 and v3
             "custom-media", "custom-selector", "font-feature-values", "font-palette-values", "color-profile"}
ALLOWED_AT = ALPHA1_AT | MODERN_AT
# At-rules whose block holds declarations, not rules.
DECLARATION_BLOCK_AT = ("font-face", "page", "theme", "utility", "property", "view-transition",
                        "counter-style", "position-try", "plugin", "font-palette-values", "color-profile")
PAGE_AT = "page"
# CSS Paged Media 3 section 4.2: the margin boxes of a page, at-rules only inside `@page`.
PAGE_MARGIN_AT = frozenset({
    "top-left-corner", "top-left", "top-center", "top-right", "top-right-corner", "bottom-left-corner", "bottom-left",
    "bottom-center", "bottom-right", "bottom-right-corner", "left-top", "left-middle", "left-bottom", "right-top",
    "right-middle", "right-bottom"})
# At-rules whose block holds keyframe selectors, never the declarations of a rule around it.
KEYFRAMES_AT = ("keyframes", "-webkit-keyframes")
# At-rules that end with `;` (a block makes them unsupported).
STATEMENT_AT = ("import", "tailwind", "apply", "config", "charset", "namespace", "source", "reference", "slot",
                "custom-media", "custom-selector")
# At-rules whose block says nothing of a design value (feature numbers of a font).
SILENT_AT = ("font-feature-values",)
SOURCE_AT = "source"
# `@source inline("bg-red-500")` makes classes; `@source not inline(…)` takes them away.
_INLINE_SOURCE = re.compile(r"^\s*inline\s*\(", re.IGNORECASE)
UNREAD_AT_MESSAGE = "At-rule @{} is not known to the CSS adapter; its content was not checked (partly checked)"
INLINE_SOURCE_MESSAGE = "Classes made by @source inline() are not read (partly checked)"
THEME_AT = "theme"
APPLY_AT = "apply"
IMPORT_AT = "import"
# `@apply p-4 !important` (Tailwind v3): the word marks the whole rule important, it is no class.
APPLY_IMPORTANT = "!important"
# A URL with a scheme (`https:`, `data:`) or protocol-relative (`//`): not a local import.
_NON_LOCAL_TARGET = re.compile(r"^\s*(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")
# Tailwind functions resolved from the theme at build time; custom-property-named functions are Tailwind v4's.
TAILWIND_THEME_FUNCTION = "theme"
DASHED_FUNCTION_PREFIX = "--"
UNANALYZED_FUNCTION_MESSAGE = "Tailwind CSS function value not analyzable statically (partly checked)"
_SKIPPED = ("whitespace", "comment")


def at_rule_supported(rule: Any, in_page: bool = False) -> bool:
    """The adapter reads this at-rule (and the facts of its block); `in_page`: it stands directly in a `@page`."""
    name = rule.lower_at_keyword
    if in_page and name in PAGE_MARGIN_AT:
        return rule.content is not None
    if name not in ALLOWED_AT:
        return False
    if name in STATEMENT_AT:
        return rule.content is None and (name != IMPORT_AT or _local_import(rule.prelude))
    return True


def known_at_rule(name: str) -> bool:
    """The adapter knows what the at-rule means: one it cannot read is written wrongly."""
    return name in ALLOWED_AT or name in PAGE_MARGIN_AT


def unread_message(name: str, prelude: str) -> str | None:
    """Why the at-rule leaves the file partly checked; None: it does not."""
    if name == SOURCE_AT and _INLINE_SOURCE.match(prelude):
        return INLINE_SOURCE_MESSAGE
    return None if known_at_rule(name) else UNREAD_AT_MESSAGE.format(name)


def _local_import(prelude: Iterable[Any]) -> bool:
    first = next((t for t in prelude if t.type not in _SKIPPED), None)
    target: str | None = None
    if first is not None and first.type in ("string", "url"):
        target = first.value
    elif first is not None and first.type == "function" and first.lower_name == "url":
        args = [a for a in first.arguments if a.type not in _SKIPPED]
        target = args[0].value if len(args) == 1 and args[0].type == "string" else None
    return bool(target and target.strip()) and not _NON_LOCAL_TARGET.match(str(target))


def theme_content(content: Sequence[Any]) -> list[Any]:
    """`@theme` block tokens with each namespace reset name (`--color-` then `*`) joined into one ident."""
    out: list[Any] = []
    for t in content:
        prev = out[-1] if out else None
        if (t.type == "literal" and t.value == "*" and prev is not None and prev.type == "ident"
                and prev.value.startswith(DASHED_FUNCTION_PREFIX) and prev.value.endswith("-")):
            out[-1] = IdentToken(prev.source_line, prev.source_column, prev.value + "*")
        else:
            out.append(t)
    return out


def apply_classes(rule: Any, file: str) -> tuple[list[ClassTokenFact], list[Diagnostic]]:
    """`class_token` facts (and `unresolved-class` diagnostics) of the classes of one `@apply`."""
    facts: list[ClassTokenFact] = []
    diagnostics: list[Diagnostic] = []
    for raw, line, column in _words(rule.prelude):
        if raw == APPLY_IMPORTANT:
            continue
        resolved = resolve_class(raw)
        facts.append(ClassTokenFact(CLASS_TOKEN, file, line, column, snippet_text(raw), raw, resolved.declarations,
                                    resolved.alpha, None, resolved.variants))
        if resolved.unresolved:
            diagnostics.append(Diagnostic(UNRESOLVED_CLASS, file, line, column, snippet_text(raw),
                                          UNRESOLVED_MESSAGE))
    return facts, diagnostics


def _words(prelude: Iterable[Any]) -> Iterator[tuple[str, int, int]]:
    """Whitespace-separated words of a prelude as written, each with the position of its first token."""
    parts: list[str] = []
    at = (0, 0)
    for t in [*prelude, None]:
        if t is None or t.type in _SKIPPED:
            if parts:
                yield "".join(parts), at[0], at[1]
            parts = []
            continue
        if not parts:
            at = (t.source_line, t.source_column)
        parts.append(t.serialize())


def theme_functions(tokens: Iterable[CssValueToken]) -> Iterator[CssValueToken]:
    """Every Tailwind theme function token of a parsed value, nested ones included."""
    for t in tokens:
        name = (t.name or "").lower()
        if t.type == "function" and (name == TAILWIND_THEME_FUNCTION or name.startswith(DASHED_FUNCTION_PREFIX)):
            yield t  # one diagnostic for the outermost function
        else:
            yield from theme_functions(t.children)


def unanalyzed_function(file: str, token: CssValueToken, snippet: str) -> Diagnostic:
    return Diagnostic(UNANALYZED_EXPRESSION, file, token.line, token.column, snippet, UNANALYZED_FUNCTION_MESSAGE)
