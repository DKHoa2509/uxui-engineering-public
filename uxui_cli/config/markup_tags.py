"""HTML tags in a text, for files and strings no Source adapter reads (alpha.13). Pure.

`holds_tag` answers one question: does this text write an HTML or SVG element? It decides only whether something is
reported as *not read*, so a doubtful text counts as markup; names an XML config, a doc comment or a placeholder uses as often
as HTML does (`<title>`, `<name>`, `<config>`) do not count alone: a page always holds one of the others too.
"""
from __future__ import annotations

import re

# Element names that are markup on their own (HTML and SVG). Left out: `title`, `link`, `source`, `data`, `param`,
# `object`, `summary`, `time`, `address`, `meta`, `base`, `map`, `image`, `text`, `use`, `defs` (common in XML and docs).
TAG_NAMES: tuple[str, ...] = (
    "a", "abbr", "article", "aside", "audio", "b", "blockquote", "body", "br", "button", "canvas", "caption", "code",
    "dd", "details", "dialog", "div", "dl", "dt", "em", "fieldset", "figcaption", "figure", "footer", "form",
    "h1", "h2", "h3", "h4", "h5", "h6", "head", "header", "hr", "html", "i", "iframe", "img", "input", "label", "legend",
    "li", "main", "nav", "ol", "optgroup", "option", "p", "picture", "pre", "progress", "section", "select", "small",
    "span", "strong", "style", "sub", "sup", "svg", "table", "tbody", "td", "template", "textarea", "tfoot", "th", "thead", "tr",
    "u", "ul", "video", "path", "circle", "rect", "polygon", "polyline",
)
# Not after a word character or `)`: `List<A>` and `f()<b` are code. Case-insensitive, as HTML is.
_TAG = re.compile(r"(?<![\w)])<(?:" + "|".join(TAG_NAMES) + r")(?=[\s/>])", re.IGNORECASE)
# A component (`<App />`, `<.button>`, `<x-card>`): markup only where the caller knows the text is a template.
_COMPONENT = re.compile(r"(?<![\w)])<(?:\.[a-z][\w.]*|[A-Z][\w.]*|[a-z][\w.]*[-:][\w.:-]*)(?=[\s/>])")
# `</x>` or `<x ... />` of any name: enough in a string that is a template, never written by a placeholder (`<name>`).
_CLOSED = re.compile(r"</[A-Za-z][\w.:-]*\s*>|(?<![\w)])<[A-Za-z][\w.:-]*(?:\s[^<>]*)?/>")


def holds_tag(text: str, *, components: bool = False) -> bool:
    """`text` writes an HTML or SVG element; `components`: or a component or a custom element."""
    if "<" not in text:
        return False
    return _TAG.search(text) is not None or (components and _COMPONENT.search(text) is not None)


def holds_template_tag(text: str) -> bool:
    """`text`, known to be a template (the value of `template:`), writes any element."""
    return holds_tag(text, components=True) or _CLOSED.search(text) is not None
