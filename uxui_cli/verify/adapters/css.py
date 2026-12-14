"""Source adapter CSS (`tinycss2`, AD-11): the facts of one authored CSS file (Stories 3.7, 6.1, 6.6).

A pure function of the file text: it never reads the disk. The walk is alpha.1's (`tools/lint_consumer.py`, moved in
Story 3.1): the at-rules the adapter understands (`css_at_rules.ALLOWED_AT`, Story 6.6 adds Tailwind v3/v4 and modern
CSS) are entered, any other at-rule is an `at_rule` fact with `supported` false and its block is not read; a parse
error is a `parse-error` diagnostic. Every `at_rule` fact carries its parsed prelude (`preludeTokens`, schema 4). A
media query width condition the adapter cannot read (`media_query.py`) and a Tailwind theme function in a value are
`unanalyzed-expression` diagnostics; `@apply` classes are `class_token` facts.

Story 7.2: a `declaration` / `custom_property` fact carries its `context` (the at-rule headers and the rule selector
around it), so `tokens` can tell a theme or density block from `:root`.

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
from ..media_query import MEDIA_AT_RULES, media_widths
from ..snippet import snippet_text
from .css_at_rules import (ALLOWED_AT, APPLY_AT, DECLARATION_BLOCK_AT, THEME_AT, apply_classes, at_rule_supported,
                           theme_content, theme_functions, unanalyzed_function)
from .css_tokens import value_tokens

CUSTOM_PROPERTY_PREFIX = "--"
# Fact kinds this adapter emits (a Check that needs none of them never runs on a CSS file). Story 6.6: `@apply`
# classes are `class_token` facts.
CSS_FACT_KINDS = frozenset({DECLARATION, CUSTOM_PROPERTY, AT_RULE, CLASS_TOKEN})
MEDIA_UNANALYZED_MESSAGE = "Media query width condition not analyzable statically (partly checked)"

__all__ = ["ALLOWED_AT", "CSS_FACT_KINDS", "CUSTOM_PROPERTY_PREFIX", "css_facts", "value_tokens"]


def css_facts(text: str, file: str) -> SourceFacts:
    """Facts of one CSS file (`file`: its project-relative path) in source order, and its parse errors."""
    facts: list[Fact] = []
    diagnostics: list[Diagnostic] = []

    def error(node: Any) -> None:
        diagnostics.append(Diagnostic(PARSE_ERROR, file, node.source_line, node.source_column,
                                      snippet_text(node.message), node.message))

    def decls(items: Iterable[Any], context: tuple[str, ...]) -> None:
        for d in items:
            if d.type == "error":
                error(d)
            elif d.type == "at-rule":
                rules([d], context)
            elif d.type == "declaration":
                val = tinycss2.serialize(d.value).strip()
                kind = CUSTOM_PROPERTY if d.lower_name.startswith(CUSTOM_PROPERTY_PREFIX) else DECLARATION
                tokens = value_tokens(d.value)
                snippet = snippet_text(f"{d.lower_name}: {val}")
                facts.append(DeclarationFact(kind, file, d.source_line, d.source_column, snippet, d.lower_name, val,
                                             d.important, tokens, context))
                diagnostics.extend(unanalyzed_function(file, t, snippet) for t in theme_functions(tokens))

    def rules(items: Iterable[Any], context: tuple[str, ...]) -> None:
        for r in items:
            if r.type == "error":
                error(r)
            elif r.type == "qualified-rule":
                selector = snippet_text(tinycss2.serialize(r.prelude))
                decls(tinycss2.parse_declaration_list(r.content, skip_whitespace=True, skip_comments=True),
                      (*context, selector))
            elif r.type == "at-rule":
                at_rule(r, context)

    def at_rule(r: Any, context: tuple[str, ...]) -> None:
        name = r.lower_at_keyword
        prelude = tinycss2.serialize(r.prelude)
        supported = at_rule_supported(r)
        tokens = value_tokens(r.prelude)
        snippet = snippet_text(f"@{name} {prelude}")
        facts.append(AtRuleFact(AT_RULE, file, r.source_line, r.source_column, snippet, name, prelude, supported,
                                tokens))
        if not supported:
            return
        if name in MEDIA_AT_RULES:
            diagnostics.extend(Diagnostic(UNANALYZED_EXPRESSION, file, w.line, w.column, snippet,
                                          MEDIA_UNANALYZED_MESSAGE) for w in media_widths(tokens) if w.px is None)
        if name == APPLY_AT:
            classes, unresolved = apply_classes(r, file)
            facts.extend(classes)
            diagnostics.extend(unresolved)
        if r.content is None:
            return
        content = theme_content(r.content) if name == THEME_AT else r.content
        inner = (*context, snippet)
        if name in DECLARATION_BLOCK_AT:
            decls(tinycss2.parse_declaration_list(content, skip_whitespace=True, skip_comments=True), inner)
        else:
            rules(tinycss2.parse_rule_list(content, skip_whitespace=True, skip_comments=True), inner)

    rules(tinycss2.parse_stylesheet(text, skip_comments=True, skip_whitespace=True), ())
    return SourceFacts(file, tuple(facts), tuple(diagnostics))
