"""HTML in the strings of a JS/TS file, which no Source adapter reads (alpha.13; FR-22; AD-11). Pure.

- a template whose tag is named `html` or `svg` (`` html`<p>…` ``, `` lit.html`…` ``, `` html<T>`…` ``), whatever it is imported from;
- a `template:` entry whose string, template or `+` of strings holds a tag (an Angular or Vue component; the path of a file
  holds none).

Each outermost one is a place not read, so the file is `PARTIAL`. `template: SOME_CONSTANT`, `innerHTML` and strings built
elsewhere are not looked for. `may_hold_markup` is a cheap test of the text: a file without it needs no parse for this.
"""
from __future__ import annotations

import re
from typing import Any

from ...config import holds_template_tag
from ..facts import Diagnostic
from ..snippet import snippet_text
from ..unread_markup import not_read
from .class_tokens import DIAGNOSTIC_SNIPPET_MAX
from .jsx_callee import IDENTIFIER, MEMBER, callee
from .jsx_parse import SourceText, grammar_for, parse_tree, walk
from .jsx_type_arguments import OPENING_NODES, TEMPLATE, typed_templates

MARKUP_TAGS = ("html", "svg")
TEMPLATE_KEY = "template"
_CANDIDATE = re.compile(r"\b(?:html|svg)\s*(?:[`<]|/\*)|\btemplate['\"]?\s*:")
_STRINGS = frozenset({"string", TEMPLATE, "binary_expression", "parenthesized_expression"})
_IN_TAG = "HTML in a template string tagged `{tag}`"
_IN_KEY = "HTML in the string of `template:`"


def may_hold_markup(text: str) -> bool:
    return _CANDIDATE.search(text) is not None


def _tag(node: Any, src: SourceText) -> str | None:
    if node is None or node.type not in (IDENTIFIER, MEMBER):
        return None
    found = callee(node, src)
    name = found.last or found.root
    return name if name in MARKUP_TAGS else None


def _in_key(pair: Any, src: SourceText) -> bool:
    key, value = pair.child_by_field_name("key"), pair.child_by_field_name("value")
    if key is None or value is None or src.text(key).strip("'\"") != TEMPLATE_KEY:
        return False
    return value.type in _STRINGS and holds_template_tag(src.text(value))


def _typed(opening: list[Any], templates: list[Any], src: SourceText, grammar: str) -> list[tuple[Any, str]]:
    names: list[str] = []

    def is_markup(tag: Any) -> bool:
        name = _tag(tag, src)
        names.extend([name] if name is not None else [])
        return name is not None

    typed = [t.template for t in typed_templates(opening, templates, src, grammar, is_markup)]
    return [(t, _IN_TAG.format(tag="` or `".join(dict.fromkeys(names)))) for t in typed]


def markup_places(root: Any, src: SourceText, file: str) -> list[Diagnostic]:
    """The places of the module text in one parsed file."""
    found: list[tuple[Any, str]] = []
    opening: list[Any] = []
    templates: list[Any] = []
    for node in walk(root):
        if node.type == "call_expression":
            template = node.child_by_field_name("arguments")
            tag = _tag(node.child_by_field_name("function"), src) if template is not None and template.type == TEMPLATE else None
            if tag is not None and src.text(template).strip("` \t\r\n"):
                found.append((template, _IN_TAG.format(tag=tag)))
        elif node.type == "pair" and _in_key(node, src):
            found.append((node.child_by_field_name("value"), _IN_KEY))
        elif node.type in OPENING_NODES:
            opening.append(node)
        elif node.type == TEMPLATE:
            templates.append(node)
    found += _typed(opening, templates, src, grammar_for(file))
    out: list[Diagnostic] = []
    end = 0
    for node, what in sorted(found, key=lambda item: item[0].start_byte):
        if node.start_byte < end:
            continue  # inside another one
        end = node.end_byte
        at = src.start(node)
        out.append(not_read(file, at.line, at.column, snippet_text(src.text(node)[:DIAGNOSTIC_SNIPPET_MAX]), what))
    return out


def markup_diagnostics(text: str, file: str) -> tuple[Diagnostic, ...]:
    """`markup_places` of a file nothing else needs parsed (the `.ts` pre-filter skipped it)."""
    if not may_hold_markup(text):
        return ()
    src = SourceText(text)
    return tuple(markup_places(parse_tree(src.bytes, grammar_for(file)).root_node, src, file))
