"""Source adapter CSS (`tinycss2`, AD-11): the facts of one authored CSS file (Stories 3.7, 6.1, 6.6).

A pure function of the file text: it never reads the disk. The walk is alpha.1's (`tools/lint_consumer.py`, moved in
Story 3.1): the at-rules the adapter understands (`css_at_rules.ALLOWED_AT`, Story 6.6 adds Tailwind v3/v4 and modern
CSS) are entered, any other at-rule is an `at_rule` fact with `supported` false and its block is not read (a name nobody
knows is an `unanalyzed-expression` too); a parse error is a `parse-error` diagnostic. Every `at_rule` fact carries its parsed prelude (`preludeTokens`, schema 4). A
media query width condition the adapter cannot read (`media_query.py`) and a Tailwind theme function in a value are
`unanalyzed-expression` diagnostics; `@apply` classes are `class_token` facts.

Story 7.2: a `declaration` / `custom_property` fact carries its `context` (the at-rule headers and the rule selector
around it), so `tokens` can tell a theme or density block from `:root`. A nested rule is read as the rule it stands
for (`css_nesting.py`): `:root { &.dark {…} }` has the context `:root.dark`.

`snippet` holds no line number and no path, so it does not change when lines are inserted above it (AD-12): a
declaration is `<property>: <value>`, an at-rule `@<name> <prelude>`, a parse error its tinycss2 message;
whitespace runs are one space.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import tinycss2

from ..facts import (
    AT_RULE,
    CLASS_TOKEN,
    CUSTOM_PROPERTY,
    DECLARATION,
    PARSE_ERROR,
    UNANALYZED_EXPRESSION,
    AtRuleFact,
    DeclarationFact,
    Diagnostic,
    Fact,
    SourceFacts,
)
from ..media_query import MEDIA_AT_RULES, custom_media_message, media_widths
from ..snippet import snippet_text
from ..source_limits import stylesheet
from .css_at_rules import (ALLOWED_AT, APPLY_AT, DECLARATION_BLOCK_AT, KEYFRAMES_AT, PAGE_AT, SILENT_AT, THEME_AT,
                           apply_classes, at_rule_supported, theme_content, theme_functions, unanalyzed_function,
                           unread_message)
from .css_nesting import (INVALID_NESTED_RULE_MESSAGE, NESTING_TOO_DEEP_MESSAGE, Scope, block_nodes,
                          is_nested_selector)
from .css_tokens import value_tokens

CUSTOM_PROPERTY_PREFIX = "--"
# Fact kinds this adapter emits (a Check that needs none of them never runs on a CSS file). Story 6.6: `@apply`
# classes are `class_token` facts.
CSS_FACT_KINDS = frozenset({DECLARATION, CUSTOM_PROPERTY, AT_RULE, CLASS_TOKEN})
MEDIA_UNANALYZED_MESSAGE = "Media query width condition not analyzable statically (partly checked)"

__all__ = ["ALLOWED_AT", "CSS_FACT_KINDS", "CUSTOM_PROPERTY_PREFIX", "css_facts", "value_tokens"]


def declared_name(declaration: Any) -> str:
    """Name of a tinycss2 declaration: custom properties are case-sensitive (`--appText` is not `--apptext`), the
    other properties are not."""
    name = str(declaration.name)
    return name if name.startswith(CUSTOM_PROPERTY_PREFIX) else str(declaration.lower_name)


def css_facts(text: str, file: str) -> SourceFacts:
    """Facts of one CSS file (`file`: its project-relative path) in source order, and its parse errors."""
    facts: list[Fact] = []
    diagnostics: list[Diagnostic] = []

    def error(node: Any) -> None:
        diagnostics.append(Diagnostic(PARSE_ERROR, file, node.source_line, node.source_column,
                                      snippet_text(node.message), node.message))

    def unread(node: Any) -> None:
        diagnostics.append(Diagnostic(UNANALYZED_EXPRESSION, file, node.source_line, node.source_column,
                                      snippet_text(NESTING_TOO_DEEP_MESSAGE), NESTING_TOO_DEEP_MESSAGE))

    def block(content: Any, scope: Scope, in_page: bool = False) -> None:
        """Declarations of a block and the rules nested in it (`in_page`: the block of a `@page`)."""
        for d in block_nodes(content):
            if d.type == "error":
                error(d)
            elif d.type == "at-rule":
                at_rule(d, scope, True, in_page)
            elif d.type == "qualified-rule":
                if is_nested_selector(d.prelude):
                    rule(d, scope)
                else:
                    diagnostics.append(Diagnostic(PARSE_ERROR, file, d.source_line, d.source_column,
                                                  snippet_text(INVALID_NESTED_RULE_MESSAGE),
                                                  INVALID_NESTED_RULE_MESSAGE))
            elif d.type == "declaration":
                val = tinycss2.serialize(d.value).strip()
                name = declared_name(d)
                kind = CUSTOM_PROPERTY if name.startswith(CUSTOM_PROPERTY_PREFIX) else DECLARATION
                tokens = value_tokens(d.value)
                snippet = snippet_text(f"{name}: {val}")
                facts.append(DeclarationFact(kind, file, d.source_line, d.source_column, snippet, name, val,
                                             d.important, tokens, scope.context))
                diagnostics.extend(unanalyzed_function(file, t, snippet) for t in theme_functions(tokens))

    def rule(r: Any, scope: Scope) -> None:
        inner = scope.rule(r)
        if inner.too_deep:
            unread(r)
        else:
            block(r.content, inner)

    def rules(items: Iterable[Any], scope: Scope) -> None:
        for r in items:
            if r.type == "error":
                error(r)
            elif r.type == "qualified-rule":
                rule(r, scope)
            elif r.type == "at-rule":
                at_rule(r, scope, False)

    def at_rule(r: Any, scope: Scope, in_block: bool, in_page: bool = False) -> None:
        """`in_block`: inside a rule or a declaration block, where its own block holds declarations too."""
        name = r.lower_at_keyword
        prelude = tinycss2.serialize(r.prelude)
        supported = at_rule_supported(r, in_page)
        tokens = value_tokens(r.prelude)
        snippet = snippet_text(f"@{name} {prelude}")
        facts.append(AtRuleFact(AT_RULE, file, r.source_line, r.source_column, snippet, name, prelude, supported,
                                tokens))
        why = unread_message(name, prelude)
        if why is not None:
            diagnostics.append(Diagnostic(UNANALYZED_EXPRESSION, file, r.source_line, r.source_column, snippet, why))
        if not supported:
            return
        if name in MEDIA_AT_RULES:
            diagnostics.extend(Diagnostic(UNANALYZED_EXPRESSION, file, w.line, w.column, snippet,
                                          custom_media_message(w) or MEDIA_UNANALYZED_MESSAGE)
                               for w in media_widths(tokens) if w.px is None)
        if name == APPLY_AT:
            classes, unresolved = apply_classes(r, file)
            facts.extend(classes)
            diagnostics.extend(unresolved)
        if r.content is None or name in SILENT_AT:
            return
        content = theme_content(r.content) if name == THEME_AT else r.content
        nested = in_block and name not in KEYFRAMES_AT
        inner = scope.at_rule(snippet, keep_selector=nested)
        if inner.too_deep:
            unread(r)
        elif nested or name in DECLARATION_BLOCK_AT:
            block(content, inner, name == PAGE_AT)
        else:
            rules(tinycss2.parse_rule_list(content, skip_whitespace=True, skip_comments=True), inner)

    rules(stylesheet(text), Scope())
    return SourceFacts(file, tuple(facts), tuple(diagnostics))
