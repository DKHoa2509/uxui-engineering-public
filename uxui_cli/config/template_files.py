"""Server and string template files that write HTML: File UI no Source adapter reads (alpha.13; PRD §3). Pure.

`.php`, `.twig`, `.erb` and the like hold pages in one repo and only code, mail text or a server config in the next, so
their suffix alone decides nothing: `writes_html` looks for an HTML tag outside the code blocks (`<?php ... ?>`, `<% ... %>`,
`{{ ... }}`, `{% ... %}`), comments left out. `.pug`, `.haml` and `.slim` write elements without tags, so there the suffix decides.
A template whose inner suffix names another kind of file (`nginx.conf.erb`, `card.tsx.hbs`) produces that file, not a page.

Reading is the caller's: `template_ui_files` takes `read` (project path -> text), and a file that is there but cannot be read
counts as File UI: it is reported unread, never taken as clean. HTML built in a PHP string (`echo '<p>'`) is not seen.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from pathlib import PurePosixPath

from .markup_tags import holds_tag

# Templates whose content decides (lower case, compared case-insensitively).
TEMPLATE_SUFFIXES: frozenset[str] = frozenset({
    ".php", ".phtml", ".twig", ".latte", ".tpl", ".liquid", ".erb", ".rhtml", ".eex", ".leex", ".heex", ".hbs", ".handlebars",
    ".mustache", ".ejs", ".eta", ".njk", ".nunjucks", ".j2", ".jinja", ".jinja2", ".cshtml", ".vbhtml", ".razor", ".aspx",
    ".ascx", ".master", ".jsp", ".jspx", ".jspf", ".ftl", ".ftlh", ".vm", ".gohtml", ".tmpl", ".templ", ".marko",
})
# Templates that write elements without a tag: always File UI.
TAGLESS_TEMPLATE_SUFFIXES: frozenset[str] = frozenset({".pug", ".jade", ".haml", ".slim"})
# Formats made for pages only: a file holding nothing but components (`<Counter />`, `<x-card>`) is one too.
_PAGE_ENDINGS = (".razor", ".cshtml", ".vbhtml", ".heex", ".leex", ".blade.php", ".jsp", ".jspx", ".templ", ".marko")
# Inner suffixes of a template that produces something else than a page (`x.conf.erb`): its output is that kind of file.
_OTHER_OUTPUT = frozenset({
    ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte", ".astro", ".css", ".scss", ".sass", ".less",
    ".json", ".yml", ".yaml", ".toml", ".ini", ".conf", ".cfg", ".env", ".xml", ".txt", ".text", ".md", ".mdx", ".csv", ".sql",
    ".sh", ".py", ".rb", ".go", ".rs", ".java", ".kt", ".cs", ".swift", ".dart", ".ex", ".exs", ".c", ".h", ".cpp",
})
# Opening mark of a block that is not markup -> its closing mark. Order: the longest opening mark first.
_BLOCKS: tuple[tuple[str, str], ...] = (
    ("<!--", "-->"), ("<%--", "--%>"), ("<#--", "-->"), ("{{!--", "--}}"), ("{{--", "--}}"), ("<?", "?>"), ("<%", "%>"), ("{{", "}}"),
    ("{%", "%}"), ("{#", "#}"),
)
_CLOSER = dict(_BLOCKS)
# These run to the end of the file when nothing closes them (a PHP file of code only never writes `?>`).
_OPEN_ENDED = frozenset({"<?", "<%"})
# A `/* */` comment counts at the start of a line only: `accept="image/*"` opens none.
_OPENER = re.compile("|".join(re.escape(o) for o, _ in _BLOCKS) + r"|(?m:^[ \t]*/\*)")
_COMMENT_END = "*/"
_XML_START = "<?xml"


def is_template_candidate(rel: str) -> bool:
    """`rel` is a template by suffix; whether it writes HTML may still depend on its text."""
    suffix = PurePosixPath(rel).suffix.lower()
    return suffix in TEMPLATE_SUFFIXES or suffix in TAGLESS_TEMPLATE_SUFFIXES


def outside_code(text: str) -> str:
    """`text` without its code blocks and comments, each replaced by a space. One pass: a closing mark that is missing is
    looked for once, so a file of opening marks costs no more than any other."""
    out: list[str] = []
    missing: set[str] = set()
    at = 0
    while (found := _OPENER.search(text, at)) is not None:
        opener = found.group().lstrip(" \t")
        closer = _CLOSER.get(opener, _COMMENT_END)
        end = -1 if closer in missing else text.find(closer, found.end())
        out.append(text[at:found.start()])
        if end >= 0:
            out.append(" ")
            at = end + len(closer)
        elif opener in _OPEN_ENDED:
            return "".join(out)
        else:  # nothing closes it: plain text
            missing.add(closer)
            out.append(text[found.start():found.end()])
            at = found.end()
    out.append(text[at:])
    return "".join(out)


def writes_html(rel: str, text: str) -> bool:
    """The template `rel` holding `text` writes HTML (module text)."""
    path = PurePosixPath(rel)
    if path.suffix.lower() in TAGLESS_TEMPLATE_SUFFIXES:
        return True
    if PurePosixPath(path.stem).suffix.lower() in _OTHER_OUTPUT:
        return False
    if text.lstrip("\ufeff \t\r\n").startswith(_XML_START) and "<html" not in text.lower():
        return False  # an XML document (a feed, a sitemap)
    return holds_tag(outside_code(text), components=path.name.lower().endswith(_PAGE_ENDINGS))


def template_ui_files(paths: Iterable[str], read: Callable[[str], str | None]) -> frozenset[str]:
    """The templates of `paths` that are File UI. `read`: the text of a project file, "" when it is gone, None when it
    is there and cannot be read (then it counts)."""
    out: set[str] = set()
    for rel in paths:
        if not is_template_candidate(rel):
            continue
        if PurePosixPath(rel).suffix.lower() in TAGLESS_TEMPLATE_SUFFIXES:
            out.add(rel)
            continue
        text = read(rel)
        if text is None or writes_html(rel, text):
            out.add(rel)
    return frozenset(out)
